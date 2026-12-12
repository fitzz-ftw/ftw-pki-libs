# File: src/ftwpki/baselibs/zodb/cert_crl.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
cert_crl
===============================

Certificate and CRL management utilities.

This module provides data structures, containers, and cryptographic builders
for managing certificates, revocation records, and Certificate Revocation Lists (CRLs).

"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Union

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.types import CertificateIssuerPrivateKeyTypes
from fitzzftw.zodblibs.observ_dict import ObserverableDict, field_factory_observ_dict

from ftwpki.baselibs.cert_data import CertificateRevocationListBase

 
SupportedHash = Union[
    # hashes.SHA224,
    # hashes.SHA256,
    hashes.SHA384,
    hashes.SHA512,
    # hashes.SHA3_224,
    # hashes.SHA3_256,
    hashes.SHA3_384,
    hashes.SHA3_512,
]


@dataclass
class ZODBCertificateRevocationList(CertificateRevocationListBase):
    """
    ZODB-integrated Certificate Revocation List using ObservableDict
    for automatic change-tracking and persistence dirty-flag propagation.
    """

    revoked_certificates: ObserverableDict = field(default_factory=field_factory_observ_dict)
    """Observable dictionary mapping certificate serial numbers to their revocation records."""

    def __post_init__(self):
        """
        Initializes the post-init behavior by setting the parent reference on the
        observable dictionary.

        """
        if isinstance(self.revoked_certificates, ObserverableDict):
            self.revoked_certificates.parent = self


 
def build_cryptography_crl(
    crl_container: CertificateRevocationListBase,
    private_key: CertificateIssuerPrivateKeyTypes,
    # algorithm: SupportedHash = hashes.SHA256(),  # noqa: B008
    algorithm: SupportedHash = hashes.SHA512(),  # noqa: B008
) -> x509.CertificateRevocationList:
    """
    Transforms the internal CertificateRevocationListBase into a signed
    cryptography x509.CertificateRevocationList object.

    :param crl_container: The certificate revocation list container holding the records.
    :param private_key: The private key used to sign the CRL.
    :param algorithm: The hash algorithm used for signing.
    :raises ValueError: If a serial number cannot be parsed as an integer.
    :returns: The signed x509 Certificate Revocation List object.
    """
    # 1. Prepare the issuer (depending on the field type)
    if isinstance(crl_container.issuer, str):
        issuer_name = x509.Name.from_rfc4514_string(crl_container.issuer)
    else:
        issuer_name = crl_container.issuer

    builder = x509.CertificateRevocationListBuilder()
    builder = builder.issuer_name(issuer_name)
    builder = builder.last_update(crl_container.this_update)
    builder = builder.next_update(crl_container.next_update)

    # Optional: If the CRL number should be set as an extension
    builder = builder.add_extension(x509.CRLNumber(crl_container.crl_number), critical=False)
    # 2. Add all revoked certificates
    for serial, record in crl_container.revoked_certificates.items():
        if record.status == "R" and record.revocation_date:
            rev_builder = x509.RevokedCertificateBuilder()

            # Convert serial number
            serial_int = (
                int(serial, 16)
                if isinstance(serial, str) and serial.startswith("0x")
                else int(serial)
            )
            rev_builder = rev_builder.serial_number(serial_int)
            rev_builder = rev_builder.revocation_date(record.revocation_date)

            # Add reason if present
            if record.reason and record.reason != "unspecified":
                # Example mapping of the reason to cryptography extensions
                reason_map = {
                    "keyCompromise": x509.ReasonFlags.key_compromise,
                    "CACompromise": x509.ReasonFlags.ca_compromise,
                    "affiliationChanged": x509.ReasonFlags.affiliation_changed,
                    "superseded": x509.ReasonFlags.superseded,
                    "cessationOfOperation": x509.ReasonFlags.cessation_of_operation,
                    "certificateHold": x509.ReasonFlags.certificate_hold,
                    "removeFromCRL": x509.ReasonFlags.remove_from_crl,
                    "privilegeWithdrawn": x509.ReasonFlags.privilege_withdrawn,
                    "aACompromise": x509.ReasonFlags.aa_compromise,
                }
                if record.reason in reason_map:
                    rev_builder = rev_builder.add_extension(
                        x509.CRLReason(reason_map[record.reason]), critical=False
                    )

            rev_cert = rev_builder.build()
            builder = builder.add_revoked_certificate(rev_cert)

    # 3. Sign and return the finished cryptography object
    return builder.sign(private_key=private_key, algorithm=algorithm)


if __name__ == "__main__":  # pragma: no cover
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
        "cert_crl.rst",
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
