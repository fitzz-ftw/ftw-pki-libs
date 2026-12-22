Getting Started with ``en_de_cryption``
========================================


.. code-block:: python

    >>> import base64
    >>> import json
    >>> import struct
    >>> from cryptography.hazmat.primitives import serialization
    >>> from cryptography.hazmat.primitives.asymmetric import ec, rsa
    >>> from ftwpki.baselibs.en_de_cryption import (
    ...     _sign_payload,
    ...     _verify_payload,
    ...     decrypt_bytes,
    ...     encrypt_bytes,
    ... )

Generate test keys (EC and RSA)
-------------------------------

.. code-block:: python

    >>> ec_sender_priv = ec.generate_private_key(ec.SECP384R1())
    >>> ec_sender_pub = ec_sender_priv.public_key()
    >>> ec_rcpt_priv = ec.generate_private_key(ec.SECP384R1())
    >>> ec_rcpt_pub = ec_rcpt_priv.public_key()

    >>> rsa_sender_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    >>> rsa_sender_pub = rsa_sender_priv.public_key()
    >>> rsa_rcpt_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    >>> rsa_rcpt_pub = rsa_rcpt_priv.public_key()

Mixed key combinations
----------------------

.. code-block:: python

    >>> payload_ec_rsa = encrypt_bytes(b"hello ec recipient", ec_rcpt_pub, rsa_sender_priv)
    >>> decrypt_bytes(payload_ec_rsa, ec_rcpt_priv, rsa_sender_pub)
    b'hello ec recipient'

    >>> payload_rsa_ec = encrypt_bytes(b"hello rsa recipient", rsa_rcpt_pub, ec_sender_priv)
    >>> decrypt_bytes(payload_rsa_ec, rsa_rcpt_priv, ec_sender_pub)
    b'hello rsa recipient'

Payload and header error cases
------------------------------

.. code-block:: python

    >>> decrypt_bytes(b"123", ec_rcpt_priv)
    Traceback (most recent call last):
        ...
    ValueError: Payload too short for header length

    >>> truncated_header = struct.pack(">I", 100) + b'{"v":2}'
    >>> decrypt_bytes(truncated_header, ec_rcpt_priv)
    Traceback (most recent call last):
        ...
    ValueError: Payload truncated inside header

    >>> bad_header = json.dumps({"v": 1, "cipher": "AES-256-GCM"}).encode("utf-8")
    >>> bad_payload = struct.pack(">I", len(bad_header)) + bad_header + b"cipher"
    >>> decrypt_bytes(bad_payload, ec_rcpt_priv)
    Traceback (most recent call last):
        ...
    ValueError: Unsupported container header: {'v': 1, 'cipher': 'AES-256-GCM'}

Recipient key mismatch and unknown mode
---------------------------------------

.. code-block:: python

    >>> decrypt_bytes(payload_ec_rsa, rsa_rcpt_priv)
    Traceback (most recent call last):
        ...
    TypeError: ECDH container requires an EllipticCurvePrivateKey

    >>> decrypt_bytes(payload_rsa_ec, ec_rcpt_priv)
    Traceback (most recent call last):
        ...
    TypeError: RSA-OAEP container requires an RSAPrivateKey

    >>> encrypt_bytes(b"data", object(), ec_sender_priv)  # type: ignore[arg-type]
    Traceback (most recent call last):
        ...
    TypeError: Unsupported recipient public key: object

    >>> hdr_len = struct.unpack(">I", payload_ec_rsa[:4])[0]
    >>> hdr = json.loads(payload_ec_rsa[4 : 4 + hdr_len].decode("utf-8"))
    >>> body = payload_ec_rsa[4 + hdr_len :]
    >>> hdr["key"]["mode"] = "UNKNOWN-MODE"
    >>> raw_hdr = json.dumps(hdr, separators=(",", ":")).encode("utf-8")
    >>> unknown_mode_payload = struct.pack(">I", len(raw_hdr)) + raw_hdr + body
    >>> decrypt_bytes(unknown_mode_payload, ec_rcpt_priv)
    Traceback (most recent call last):
        ...
    ValueError: Container signature verification failed

Signature and verification error cases
--------------------------------------

.. code-block:: python

    >>> _sign_payload(object(), b"hdr", b"ct")  # type: ignore[arg-type]
    Traceback (most recent call last):
        ...
    AttributeError: 'object' object has no attribute 'public_key'

    >>> _verify_payload(None, b"hdr", b"ct")
    Traceback (most recent call last):
        ...
    ValueError: Container signature is missing

    >>> decrypt_bytes(payload_ec_rsa, ec_rcpt_priv, ec_sender_pub)
    Traceback (most recent call last):
        ...
    ValueError: Signer public key does not match expected key

    >>> tampered_sig_hdr = json.loads(payload_ec_rsa[4 : 4 + hdr_len].decode("utf-8"))
    >>> sig_bytes = bytearray(base64.b64decode(tampered_sig_hdr["sig"]["value"]))
    >>> sig_bytes[-1] ^= 0xFF
    >>> tampered_sig_hdr["sig"]["value"] = base64.b64encode(bytes(sig_bytes)).decode("ascii")
    >>> raw_tampered = json.dumps(tampered_sig_hdr, separators=(",", ":")).encode("utf-8")
    >>> tampered_payload = struct.pack(">I", len(raw_tampered)) + raw_tampered + body
    >>> decrypt_bytes(tampered_payload, ec_rcpt_priv)
    Traceback (most recent call last):
        ...
    ValueError: Container signature verification failed

Next test block is obsolated because `cryptography` did not support `DSA` keys anymore and there for skipped.

.. code-block:: python

    >>> from cryptography.hazmat.primitives.asymmetric import dsa #doctest: +SKIP
    >>> dsa_key = dsa.generate_private_key(key_size=2048) #doctest: +SKIP
    >>> _sign_payload(dsa_key, b"hdr", b"ct")  #doctest: +SKIP 
    Traceback (most recent call last):
        ...
    TypeError: Unsupported signer private key: DSAPrivateKey

The next block checks that `_sign_payload` rejects non-signing key types such as X25519.

.. code-block:: python

    >>> from cryptography.hazmat.primitives.asymmetric import x25519
    >>> x25519_key = x25519.X25519PrivateKey.generate()
    >>> _sign_payload(x25519_key, b"hdr", b"ct")
    Traceback (most recent call last):
        ...
    TypeError: Unsupported signer private key: X25519PrivateKey


.. code-block:: python

    >>> import base64
    >>> from cryptography.hazmat.primitives import serialization
    >>> from cryptography.hazmat.primitives.asymmetric import ed25519
    >>> from ftwpki.baselibs.en_de_cryption import _verify_payload
    >>> pub_der = ed25519.Ed25519PrivateKey.generate().public_key().public_bytes(
    ...     encoding=serialization.Encoding.DER,
    ...     format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ... )
    >>> sig_meta = {
    ...     "alg": "ED25519",
    ...     "signer_pub": base64.b64encode(pub_der).decode("ascii"),
    ...     "value": base64.b64encode(b"sig").decode("ascii"),
    ... }
    >>> _verify_payload(sig_meta, b"hdr", b"ct")
    Traceback (most recent call last):
        ...
    TypeError: Signer public key is not a supported key type

.. code-block:: python

    >>> import base64
    >>> from cryptography.hazmat.primitives import serialization
    >>> from cryptography.hazmat.primitives.asymmetric import rsa
    >>> from ftwpki.baselibs.en_de_cryption import _verify_payload
    >>> rsa_pub_der = rsa.generate_private_key(
    ...     public_exponent=65537,
    ...     key_size=2048,
    ... ).public_key().public_bytes(
    ...     encoding=serialization.Encoding.DER,
    ...     format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ... )
    >>> sig_meta = {
    ...     "alg": "ECDSA-SHA512",
    ...     "signer_pub": base64.b64encode(rsa_pub_der).decode("ascii"),
    ...     "value": base64.b64encode(b"sig").decode("ascii"),
    ... }
    >>> _verify_payload(sig_meta, b"hdr", b"ct")
    Traceback (most recent call last):
        ...
    TypeError: ECDSA-SHA512 requires an EllipticCurvePublicKey

.. code-block:: python

    >>> import base64
    >>> from cryptography.hazmat.primitives import serialization
    >>> from cryptography.hazmat.primitives.asymmetric import ec
    >>> from ftwpki.baselibs.en_de_cryption import _verify_payload
    >>> ec_pub_der = ec.generate_private_key(ec.SECP384R1()).public_key().public_bytes(
    ...     encoding=serialization.Encoding.DER,
    ...     format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ... )
    >>> sig_meta = {
    ...     "alg": "RSA-PSS-SHA512",
    ...     "signer_pub": base64.b64encode(ec_pub_der).decode("ascii"),
    ...     "value": base64.b64encode(b"sig").decode("ascii"),
    ... }
    >>> _verify_payload(sig_meta, b"hdr", b"ct")
    Traceback (most recent call last):
        ...
    TypeError: RSA-PSS-SHA512 requires an RSAPublicKey

.. code-block:: python

    >>> import base64
    >>> from cryptography.hazmat.primitives import serialization
    >>> from cryptography.hazmat.primitives.asymmetric import ec
    >>> from ftwpki.baselibs.en_de_cryption import _verify_payload
    >>> ec_pub_der = ec.generate_private_key(ec.SECP384R1()).public_key().public_bytes(
    ...     encoding=serialization.Encoding.DER,
    ...     format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ... )
    >>> sig_meta = {
    ...     "alg": "UNKNOWN-ALG",
    ...     "signer_pub": base64.b64encode(ec_pub_der).decode("ascii"),
    ...     "value": base64.b64encode(b"sig").decode("ascii"),
    ... }
    >>> _verify_payload(sig_meta, b"hdr", b"ct")
    Traceback (most recent call last):
        ...
    ValueError: Unsupported signature algorithm: UNKNOWN-ALG

.. code-block:: python

    >>> import base64
    >>> import json
    >>> import struct
    >>> from cryptography.hazmat.primitives import serialization
    >>> from cryptography.hazmat.primitives.asymmetric import ec, rsa
    >>> from ftwpki.baselibs.en_de_cryption import _sign_payload, decrypt_bytes, encrypt_bytes
    >>> signer = ec.generate_private_key(ec.SECP384R1())
    >>> recipient = ec.generate_private_key(ec.SECP384R1())
    >>> rsa_pub_der = rsa.generate_private_key(
    ...     public_exponent=65537,
    ...     key_size=2048,
    ... ).public_key().public_bytes(
    ...     encoding=serialization.Encoding.DER,
    ...     format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ... )
    >>> raw = encrypt_bytes(b"epk-check", recipient.public_key(), signer)
    >>> (hlen,) = struct.unpack(">I", raw[:4])
    >>> hdr = json.loads(raw[4 : 4 + hlen].decode("utf-8"))
    >>> ct = raw[4 + hlen :]
    >>> hdr["key"] = {
    ...     "mode": "ECDH-HKDF-SHA512",
    ...     "epk": base64.b64encode(rsa_pub_der).decode("ascii"),
    ... }
    >>> canonical_header = json.dumps(
    ...     {
    ...         "v": hdr["v"],
    ...         "cipher": hdr["cipher"],
    ...         "nonce": hdr["nonce"],
    ...         "key": hdr["key"],
    ...     },
    ...     separators=(",", ":"),
    ...     sort_keys=True,
    ... ).encode("utf-8")
    >>> hdr["sig"] = _sign_payload(signer, canonical_header, ct)
    >>> new_hdr = json.dumps(hdr, separators=(",", ":")).encode("utf-8")
    >>> tampered = struct.pack(">I", len(new_hdr)) + new_hdr + ct
    >>> decrypt_bytes(tampered, recipient, signer.public_key())
    Traceback (most recent call last):
        ...
    TypeError: Invalid ephemeral EC public key in header

.. code-block:: python

    >>> import json
    >>> import struct
    >>> from cryptography.hazmat.primitives.asymmetric import ec
    >>> from ftwpki.baselibs.en_de_cryption import _sign_payload, decrypt_bytes, encrypt_bytes
    >>> signer = ec.generate_private_key(ec.SECP384R1())
    >>> recipient = ec.generate_private_key(ec.SECP384R1())
    >>> raw = encrypt_bytes(b"mode-check", recipient.public_key(), signer)
    >>> (hlen,) = struct.unpack(">I", raw[:4])
    >>> hdr = json.loads(raw[4 : 4 + hlen].decode("utf-8"))
    >>> ct = raw[4 + hlen :]
    >>> hdr["key"] = {"mode": "UNKNOWN-MODE"}
    >>> canonical_header = json.dumps(
    ...     {
    ...         "v": hdr["v"],
    ...         "cipher": hdr["cipher"],
    ...         "nonce": hdr["nonce"],
    ...         "key": hdr["key"],
    ...     },
    ...     separators=(",", ":"),
    ...     sort_keys=True,
    ... ).encode("utf-8")
    >>> hdr["sig"] = _sign_payload(signer, canonical_header, ct)
    >>> new_hdr = json.dumps(hdr, separators=(",", ":")).encode("utf-8")
    >>> tampered = struct.pack(">I", len(new_hdr)) + new_hdr + ct
    >>> decrypt_bytes(tampered, recipient, signer.public_key())
    Traceback (most recent call last):
        ...
    ValueError: Unknown key encapsulation mode: UNKNOWN-MODE
