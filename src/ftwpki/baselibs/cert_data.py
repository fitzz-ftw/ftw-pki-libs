# File: src/ftwpki/baselibs/cert_data.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
cert_data
===============================

Base data structures for Certificate Revocation Lists (CRLs).

This module provides dataclasses for representing revoked certificate records
and base containers for Certificate Revocation Lists.

"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Self


@dataclass
class RevokedCertificateRecordBase:
    """Represents a revoked certificate for CRL generation."""

    serial: str
    """The serial number of the revoked certificate."""
    revocation_date: datetime
    """The timestamp when the certificate was revoked."""
    reason: Optional[str] = None
    """The reason for certificate revocation."""

    def revoke(self, revocation_time: datetime | None = None, reason: str = "unspecified") -> Self:
        """
        Marks this record as revoked, defaulting to the current UTC time.

        :param revocation_time: The specific time of revocation, defaults to current UTC time.
        :param reason: The reason for certificate revocation.
        :returns: The updated revoked certificate record instance.
        """
        if revocation_time is None:
            revocation_time = datetime.now(timezone.utc)

        self.status = "R"
        self.revocation_date = revocation_time
        self.reason = reason
        return self


@dataclass
class CertificateRevocationListBase:
    """Base container representing a Certificate Revocation List (CRL)."""

    issuer: str
    """The distinguished name or path of the certificate issuer."""

    this_update: datetime
    """The timestamp when this CRL was issued."""

    next_update: datetime
    """The timestamp when the next CRL will be issued."""

    crl_number: int
    """The sequential number of this CRL."""

    revoked_certificates: dict[str, RevokedCertificateRecordBase] = field(default_factory=dict)
    """Dictionary mapping certificate serial numbers to their revocation records."""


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
        "get_started_cert_data.rst",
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
