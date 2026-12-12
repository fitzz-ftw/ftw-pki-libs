# File: src/ftwpki/baselibs/en_de_cryption.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
en_de_cryption
==============

Encrypt, sign, verify, and decrypt raw bytes using AES-256-GCM with
ECDH (HKDF-SHA512) or RSA-OAEP (SHA-512) key wrapping and ECDSA or
RSA-PSS (SHA-512) signatures.
"""

import base64
import json
import os
import struct
from pathlib import Path
from typing import Union

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

KeyTypePrivate = Union[ec.EllipticCurvePrivateKey, rsa.RSAPrivateKey]
KeyTypePublic = Union[ec.EllipticCurvePublicKey, rsa.RSAPublicKey]


def _public_key_to_der(public_key: KeyTypePublic) -> bytes:
    """
    Convert a public key object into DER SubjectPublicKeyInfo bytes.

    Calls `public_bytes` with DER encoding and SubjectPublicKeyInfo format
    so keys can be embedded into container headers or compared directly.

    :param public_key: EC or RSA public key object.
    :returns: DER-encoded public key bytes.
    """
    return public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )


def _sign_payload(
    signer_private_key: KeyTypePrivate,
    header_bytes: bytes,
    ciphertext: bytes,
) -> dict[str, str]:
    """
    Sign header bytes and ciphertext with an EC or RSA private key.

    Builds a message from the 4-byte big-endian length of `header_bytes`,
    `header_bytes` itself, and `ciphertext`. Signs that message with
    ECDSA-SHA512 for EC keys or RSA-PSS-SHA512 for RSA keys, and returns
    base64-encoded signature metadata along with the sender public key.

    :param signer_private_key: Private key used to sign the payload.
    :param header_bytes: Serialized header bytes.
    :param ciphertext: Encrypted payload bytes.
    :raises TypeError: If the private key type is not supported.
    :returns: Signature metadata dictionary with algorithm, signature, and public key.
    """
    message = struct.pack(">I", len(header_bytes)) + header_bytes + ciphertext
    spk_der = _public_key_to_der(signer_private_key.public_key())

    if isinstance(signer_private_key, ec.EllipticCurvePrivateKey):
        sig = signer_private_key.sign(message, ec.ECDSA(hashes.SHA512()))
        alg = "ECDSA-SHA512"
    elif isinstance(signer_private_key, rsa.RSAPrivateKey):
        sig = signer_private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA512()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA512(),
        )
        alg = "RSA-PSS-SHA512"
    else:
        raise TypeError(f"Unsupported signer private key: {type(signer_private_key).__name__}")

    return {
        "alg": alg,
        "value": base64.b64encode(sig).decode("ascii"),
        "signer_pub": base64.b64encode(spk_der).decode("ascii"),
    }


def _verify_payload(
    sig_meta: dict[str, str] | None,
    header_bytes: bytes,
    ciphertext: bytes,
    expected_signer_public_key: KeyTypePublic | None = None,
) -> None:
    """
    Verify the container signature over header bytes and ciphertext.

    Checks that signature metadata is present, loads the embedded DER
    signer public key, optionally checks it against
    `expected_signer_public_key`, and verifies the ECDSA-SHA512 or
    RSA-PSS-SHA512 signature over the length-prefixed header and
    ciphertext.

    :param sig_meta: Signature metadata dictionary from the container header.
    :param header_bytes: Canonical header bytes.
    :param ciphertext: Encrypted payload bytes.
    :param expected_signer_public_key: Optional public key that must match the signer.
    :raises ValueError: If the signature is missing, invalid, or mismatched.
    :raises TypeError: If a key type is not supported.
    """
    if not sig_meta:
        raise ValueError("Container signature is missing")

    alg = sig_meta.get("alg")
    signer_pub = serialization.load_der_public_key(base64.b64decode(sig_meta["signer_pub"]))
    if not isinstance(signer_pub, (ec.EllipticCurvePublicKey, rsa.RSAPublicKey)):
        raise TypeError("Signer public key is not a supported key type")

    if expected_signer_public_key is not None:
        if _public_key_to_der(expected_signer_public_key) != _public_key_to_der(signer_pub):
            raise ValueError("Signer public key does not match expected key")

    message = struct.pack(">I", len(header_bytes)) + header_bytes + ciphertext
    sig = base64.b64decode(sig_meta["value"])

    try:
        if alg == "ECDSA-SHA512":
            if not isinstance(signer_pub, ec.EllipticCurvePublicKey):
                raise TypeError("ECDSA-SHA512 requires an EllipticCurvePublicKey")
            signer_pub.verify(sig, message, ec.ECDSA(hashes.SHA512()))
        elif alg == "RSA-PSS-SHA512":
            if not isinstance(signer_pub, rsa.RSAPublicKey):
                raise TypeError("RSA-PSS-SHA512 requires an RSAPublicKey")
            signer_pub.verify(
                sig,
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA512()),
                    salt_length=padding.PSS.MAX_LENGTH,
                ),
                hashes.SHA512(),
            )
        else:
            raise ValueError(f"Unsupported signature algorithm: {alg}")
    except InvalidSignature as exc:
        raise ValueError("Container signature verification failed") from exc


def encrypt_bytes(
    data: bytes,
    recipient_public_key: KeyTypePublic,
    sender_private_key: KeyTypePrivate,
) -> bytes:
    """
    Encrypt raw bytes with AES-256-GCM and sign the container.

    Derives or wraps a 32-byte AES-256 key using ECDH with HKDF-SHA512
    (for EC recipient keys) or RSA-OAEP with SHA-512 (for RSA recipient
    keys), encrypts `data` with a 12-byte nonce and AES-GCM, signs the
    canonical header plus ciphertext via `_sign_payload`, and packs a
    4-byte big-endian header length, JSON envelope header, and
    ciphertext into a single byte payload.

    :param data: Plain bytes to encrypt.
    :param recipient_public_key: Recipient EC or RSA public key.
    :param sender_private_key: Sender EC or RSA private key for signing.
    :raises TypeError: If the recipient public key type is not supported.
    :returns: Binary container with length-prefixed JSON header and ciphertext.
    """
    nonce = os.urandom(12)
    aes_key = os.urandom(32)

    if isinstance(recipient_public_key, ec.EllipticCurvePublicKey):
        ephemeral_key = ec.generate_private_key(recipient_public_key.curve)
        shared_secret = ephemeral_key.exchange(ec.ECDH(), recipient_public_key)
        aes_key = HKDF(
            algorithm=hashes.SHA512(),
            length=32,
            salt=nonce,
            info=b"ftw-pki-container-ecdh-v1",
        ).derive(shared_secret)
        epk_der = _public_key_to_der(ephemeral_key.public_key())
        key_meta: dict[str, str] = {
            "mode": "ECDH-HKDF-SHA512",
            "epk": base64.b64encode(epk_der).decode("ascii"),
        }
    elif isinstance(recipient_public_key, rsa.RSAPublicKey):
        wrapped_key = recipient_public_key.encrypt(
            aes_key,
            padding.OAEP(
                mgf=padding.MGF1(hashes.SHA512()),
                algorithm=hashes.SHA512(),
                label=None,
            ),
        )
        key_meta = {
            "mode": "RSA-OAEP-SHA512",
            "wrapped_key": base64.b64encode(wrapped_key).decode("ascii"),
        }
    else:
        raise TypeError(f"Unsupported recipient public key: {type(recipient_public_key).__name__}")

    ciphertext = AESGCM(aes_key).encrypt(nonce, data, None)

    header_dict: dict[str, object] = {
        "v": 2,
        "cipher": "AES-256-GCM",
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "key": key_meta,
    }
    header_bytes = json.dumps(header_dict, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig_meta = _sign_payload(sender_private_key, header_bytes, ciphertext)

    envelope_header = json.dumps(
        {
            "v": 2,
            "cipher": "AES-256-GCM",
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "key": key_meta,
            "sig": sig_meta,
        },
        separators=(",", ":"),
    ).encode("utf-8")

    return struct.pack(">I", len(envelope_header)) + envelope_header + ciphertext


def decrypt_bytes(
    payload: bytes,
    recipient_private_key: KeyTypePrivate,
    expected_signer_public_key: KeyTypePublic | None = None,
) -> bytes:
    """
    Verify the signature and decrypt bytes from a container payload.

    Reads the 4-byte big-endian header length, parses and validates the
    v2 AES-256-GCM JSON header, verifies the container signature over the
    canonical header and ciphertext via `_verify_payload`, recovers the
    AES-256 key via ECDH-HKDF-SHA512 or RSA-OAEP-SHA512, and decrypts
    the ciphertext with AES-GCM.

    :param payload: Container bytes created by `encrypt_bytes`.
    :param recipient_private_key: Recipient EC or RSA private key.
    :param expected_signer_public_key: Optional public key to verify the sender.
    :raises ValueError: If the payload is invalid, malformed, or fails verification.
    :raises TypeError: If the recipient key does not match the container mode.
    :returns: Decrypted plain bytes.
    """
    if len(payload) < 4:
        raise ValueError("Payload too short for header length")

    (header_len,) = struct.unpack(">I", payload[:4])
    header_end = 4 + header_len
    if len(payload) < header_end:
        raise ValueError("Payload truncated inside header")

    raw_header = payload[4:header_end]
    header = json.loads(raw_header.decode("utf-8"))
    if header.get("v") != 2 or header.get("cipher") != "AES-256-GCM":
        raise ValueError(f"Unsupported container header: {header}")

    ciphertext = payload[header_end:]
    sig_meta = header.get("sig")

    canonical_header = json.dumps(
        {
            "v": header["v"],
            "cipher": header["cipher"],
            "nonce": header["nonce"],
            "key": header["key"],
        },
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    _verify_payload(sig_meta, canonical_header, ciphertext, expected_signer_public_key)

    nonce = base64.b64decode(header["nonce"])
    key_meta = header["key"]
    mode = key_meta["mode"]

    if mode == "ECDH-HKDF-SHA512":
        if not isinstance(recipient_private_key, ec.EllipticCurvePrivateKey):
            raise TypeError("ECDH container requires an EllipticCurvePrivateKey")
        epk_der = base64.b64decode(key_meta["epk"])
        epk = serialization.load_der_public_key(epk_der)
        if not isinstance(epk, ec.EllipticCurvePublicKey):
            raise TypeError("Invalid ephemeral EC public key in header") #<- Zeile 290
        shared_secret = recipient_private_key.exchange(ec.ECDH(), epk)
        aes_key = HKDF(
            algorithm=hashes.SHA512(),
            length=32,
            salt=nonce,
            info=b"ftw-pki-container-ecdh-v1",
        ).derive(shared_secret)
    elif mode == "RSA-OAEP-SHA512":
        if not isinstance(recipient_private_key, rsa.RSAPrivateKey):
            raise TypeError("RSA-OAEP container requires an RSAPrivateKey")
        wrapped_key = base64.b64decode(key_meta["wrapped_key"])
        aes_key = recipient_private_key.decrypt(
            wrapped_key,
            padding.OAEP(
                mgf=padding.MGF1(hashes.SHA512()),
                algorithm=hashes.SHA512(),
                label=None,
            ),
        )
    else:
        raise ValueError(f"Unknown key encapsulation mode: {mode}") #<- Zeile 311

    return AESGCM(aes_key).decrypt(nonce, ciphertext, None)


if __name__ == "__main__":  # pragma: no cover
    from doctest import FAIL_FAST, testfile

    be_verbose = True
    option_flags = FAIL_FAST
    test_sum = 0
    test_failed = 0
    passed_files = 0
    testfiles_dir = Path(__file__).parents[3] / "doc/source/devel"
    test_files = [
        "get_started_en_de_cryption.rst",
    ]
    for file in test_files:
        test_file = testfiles_dir / file
        if test_file.exists():
            print(f"--- Running Doctest for {test_file.name} ---")
            doctestresult = testfile(
                str(test_file),
                module_relative=False,
                verbose=be_verbose,
                optionflags=option_flags,
            )
            test_failed += doctestresult.failed
            test_sum += doctestresult.attempted
            if doctestresult.failed > 0 and option_flags & FAIL_FAST:
                print(f"Doctest result for {test_file.name}: {doctestresult}")
                print(
                    f"\nKeep going! You already passed {passed_files} files "
                    f"with {test_sum} tests before this hit."
                )
                break
            passed_files += 1
        else:
            print(f"⚠️ Warning: Test file {test_file.name} not found.")
    if test_failed == 0:
        print(f"\nDocTests passed without errors, {test_sum} tests.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
