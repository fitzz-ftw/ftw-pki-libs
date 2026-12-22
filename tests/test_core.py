import pytest

# from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import (
    # dh, cryptography deprecated and cancelled support
    # dsa, cryptography deprecated and cancelled support
    ec,
    ed448,
    ed25519,
    rsa,
    x448,
    x25519,
)
from cryptography.hazmat.primitives.asymmetric.ec import (
    EllipticCurvePrivateKey,
)
from cryptography.hazmat.primitives.asymmetric.rsa import (
    RSAPrivateKey,
)

from ftwpki.baselibs.core import load_private_key_from_pem  # Name anpassen


def _unsupported_private_keys():
    keys = [
        ed25519.Ed25519PrivateKey.generate(),
        ed448.Ed448PrivateKey.generate(),
        x25519.X25519PrivateKey.generate(),
        x448.X448PrivateKey.generate(),
        # dh.generate_parameters(generator=2, key_size=512).generate_private_key(),
    ]
    # try:
    #     keys.append(dsa.generate_private_key(key_size=512))
    # except (ValueError, UnsupportedAlgorithm):
    #     pass
    keys = [
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        for key in keys
    ]
    return keys

@pytest.mark.parametrize("bad_pem", _unsupported_private_keys())
def test_load_private_keys_wrong_types_raises_value_error(bad_pem):
    with pytest.raises(
        ValueError, 
        match="The provided key is not an RSA or EllipticCurve private key."
    ):
        load_private_key_from_pem(bad_pem, passphrase="")


# Deactivated because now both RSA- and EC-keys are allowed
def test_load_key_ec_type_():
    """
    Erzeugt einen EC-Key, um die RSA-Typ-Prüfung in Zeile 140 zu triggern.
    """
    # 1. Einen validen EC-Key generieren (nicht RSA!)
    ec_key = ec.generate_private_key(ec.SECP256R1())
    ec_pem = ec_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    ec_load = load_private_key_from_pem(ec_pem, passphrase="")
    assert isinstance(ec_load, EllipticCurvePrivateKey)

def test_load_key_rsa_type_():
    """
    Erzeugt einen EC-Key, um die RSA-Typ-Prüfung in Zeile 140 zu triggern.
    """
    rsa_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size= 1024,
    )
    rsa_pem = rsa_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    rsa_load = load_private_key_from_pem(rsa_pem, passphrase="")
    assert isinstance(rsa_load, RSAPrivateKey)

