# File: src/ftwpki/baselibs/transport.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
Transport module for secure package handling.
==============================================

This module builds ZIP transport packages with certificates and keys, and
encrypts or decrypts them using the encryption helpers.
"""

import io
import zipfile
from pathlib import Path
from typing import Union, cast

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ec import (
    EllipticCurvePrivateKey,
    EllipticCurvePublicKey,
)
from cryptography.hazmat.primitives.asymmetric.rsa import (
    RSAPrivateKey,
    RSAPublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding

from ftwpki.baselibs.en_de_cryption import (
    KeyTypePrivate,
    KeyTypePublic,
    decrypt_bytes,
    encrypt_bytes,
)
from ftwpki.baselibs.utils import assert_is_pem_cert  # get_cert_text_from_cert

RecipientPrivateKey = Union[EllipticCurvePrivateKey, RSAPrivateKey]
RecipientPublicKey = Union[EllipticCurvePublicKey, RSAPublicKey]


# FUNCTION - Decrypt Bytedata
def decrypt_bytedata(
    encrypted_data: bytes,
    recipient_key: KeyTypePrivate,
    recipient_cert: x509.Certificate,
    expected_signer_public_key: KeyTypePublic | None = None,
) -> bytes:
    """
    Decrypt and verify container bytes for the recipient key.

    :param encrypted_data: Encrypted container bytes.
    :param recipient_key: Recipient private key (EC or RSA).
    :param recipient_cert: Recipient X.509 certificate.
    :param expected_signer_public_key: Optional public key to verify the sender signature.
    :raises ValueError: If decryption or verification fails.
    :returns: Decrypted raw bytes.
    """
    try:
        return decrypt_bytes(
            payload=encrypted_data,
            recipient_private_key=recipient_key,
            expected_signer_public_key=expected_signer_public_key,
        )
    except Exception as exc:
        raise ValueError(f"{exc}") from exc


# !FUNCTION - Decrypt Bytedata

# FUNCTION - Decrypt Transport Package
def decrypt_transport_package(
    encrypted_data: bytes,
    private_key: KeyTypePrivate,
    expected_signer_public_key: KeyTypePublic | None = None,
) -> bytes:
    """
    Decrypt an encrypted transport package.

    :param encrypted_data: Encrypted package bytes.
    :param private_key: Recipient private key (EC or RSA).
    :param expected_signer_public_key: Optional public key to verify the sender signature.
    :returns: Decrypted raw package bytes.
    """
    return decrypt_bytes(
        payload=encrypted_data,
        recipient_private_key=private_key,
        expected_signer_public_key=expected_signer_public_key,
    )


# !FUNCTION - Decrypt Transport Package

# FUNCTION - Encrypt Bytedata
def encrypt_bytedata(
    unencrypted_data: bytes,
    recipient_cert: x509.Certificate,
    ca_key: KeyTypePrivate,
) -> bytes:
    """
    Encrypt and sign raw bytes for the recipient certificate.

    :param unencrypted_data: Plain bytes to encrypt.
    :param recipient_cert: Recipient X.509 certificate.
    :param ca_key: Sender private key used to sign the payload.
    :returns: Encrypted container bytes.
    """
    recipient_pubkey: KeyTypePublic = cast(KeyTypePublic, recipient_cert.public_key())
    return encrypt_bytes(
        data=unencrypted_data,
        recipient_public_key=recipient_pubkey,
        sender_private_key=ca_key,
    )


# !FUNCTION - Encrypt Bytedata

# FUNCTION - Encrypt Transport Package
def encrypt_transport_package(
    user_cert: x509.Certificate,
    root_ca_cert: x509.Certificate,
    # private_key: RSAPrivateKey,
    private_key: EllipticCurvePrivateKey,
    recipient_cert: x509.Certificate,
    *intermediate_certs: x509.Certificate,
    **kwargs,
) -> bytes:
    """
    Build a ZIP archive with certificates and encrypt it for a recipient.

    Bundles the user certificate, certificate chain, and root CA into a
    compressed ZIP archive, optionally adds a message or extra files, and
    encrypts the result.

    :param user_cert: The primary identity certificate to include.
    :param root_ca_cert: The root CA certificate for the trust anchor.
    :param private_key: The private key used for the encryption process.
    :param recipient_cert: The certificate used to encrypt the final package.
    :param intermediate_certs: Variable number of optional intermediate CA certificates.
    :param kwargs: Optional settings:
                   - name_user (str): Filename for the user certificate.
                   - name_chain (str): Filename for the certificate chain.
                   - name_ca (str): Filename for the root CA file.
                   - additional_files (dict): Map of {filename: bytes}.
                   - message (str/bytes): Optional text file content.
    :raises TypeError: If provided certificate objects are invalid.
    :returns: The encrypted PEM-encoded transport package data as bytes.
    """
    name_user = kwargs.get("name_user", "user.crt.pem")
    name_chain = kwargs.get("name_chain", "all.chain.pem")
    name_ca = kwargs.get("name_ca", "ca.crt.pem")

    user_pem = user_cert.public_bytes(Encoding.PEM)
    root_pem = root_ca_cert.public_bytes(Encoding.PEM)

    intermediate_pems = [c.public_bytes(Encoding.PEM) for c in intermediate_certs]

    full_chain = validate_and_format_chain(*intermediate_pems, root_pem)

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(name_user, user_pem)
        zf.writestr(name_chain, full_chain)
        zf.writestr(name_ca, root_pem)

        if "message" in kwargs:
            zf.writestr("message.txt", kwargs["message"])

        extra_files = kwargs.get("additional_files", {})
        for fname, content in extra_files.items():
            zf.writestr(fname, content)

    zip_bytes = zip_buffer.getvalue()

    return encrypt_bytedata(zip_bytes, recipient_cert, private_key)


# !FUNCTION - Encrypt Transport Package


# FUNCTION - Validate and Format Chain
def validate_and_format_chain(*chain_parts: bytes) -> bytes:
    """
    Validate multiple certificate parts and join them into a single chain. 

    This function processes several byte-encoded certificate parts. It
    ensures each part is a valid PEM certificate, removes extra
    whitespace, and combines them into a single formatted block.

    :param chain_parts: Variable number of certificate parts as bytes.
    :raises AssertionError: If any part is not a valid PEM certificate.
    :returns: A single bytes object containing the formatted certificate chain.
    """
    validated: list[bytes] = []
    for i, part in enumerate(chain_parts, 1):
        assert_is_pem_cert(part.strip(), f"Chainpart {i}")
        validated.append(part.strip())
    return b"\n".join(validated)

# !FUNCTION - Validate and Format Chain


if __name__ == "__main__":  # pragma: no cover
    # import cryptography
    # from cryptography.hazmat.primitives.serialization import pkcs7
    # print(f"PATH: {cryptography.__file__}")
    # print(f"VERSION: {cryptography.__version__}")
    # print(f"OPTIONS: {dir(pkcs7.PKCS7Options)}")
    from doctest import FAIL_FAST, testfile

    be_verbose = False
    be_verbose = True
    option_flags = 0
    option_flags = FAIL_FAST
    test_sum = 0
    test_failed = 0
    passed_files = 0

    # Pfad zu den dokumentierenden Tests
    testfiles_dir = Path(__file__).parents[3] / "doc/source/devel"
    test_files = [
        "get_started_transport_ec.rst",
        "get_started_transport_mix.rst",
        "get_started_transport.rst",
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
                break  # Stop on first failure if FAIL_FAST is set
            passed_files += 1
        else:
            print(f"⚠️ Warning: Test file {test_file.name} not found.")
    if test_failed == 0:
        print(f"\nDocTests passed without errors, {test_sum} tests.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")


