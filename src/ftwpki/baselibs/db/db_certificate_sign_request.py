# File: src/ftwpki/baselibs/db/db_certificate_sign_request.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
db_certificate_sign_request
===============================

Data model and serialization helpers for X.509 Certificate Signing Requests.

Defines ``CsrEntry`` to hold CSR metadata, subject and SAN details, renewal
settings, and timestamps, along with dictionary and JSON conversion helpers.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Self

from ftwpki.baselibs.db.db_certificates import (
    DistinguishedName,
    SanEntries,
    _dt_from_iso,
    _dt_to_iso,
)


@dataclass(slots=True)
class CsrEntry:
    """
    Represent an X.509 Certificate Signing Request record and its metadata.

    Stores request identifiers, workflow status, creation and update timestamps,
    optional subject and SAN structures, target CA details, optional PEM data,
    and automatic renewal settings.
    """

    csr_id: str
    """
    Unique identifier of the CSR record.
    """

    status: str
    """
    Current processing status of the CSR.
    """

    created_at: datetime
    """
    Timestamp when the CSR record was created.
    """

    subject: Optional[DistinguishedName] = None
    """
    Requested subject distinguished name, if present.
    """

    san: Optional[SanEntries] = None
    """
    Requested subject alternative names, defaulting to an empty ``SanEntries`` instance.
    """

    ca: Optional[str] = None
    """
    Target certificate authority identifier or serial number, if specified.
    """

    csr_pem: Optional[str] = None
    """
    PEM-encoded CSR payload when stored with the record.
    """

    issued_serial_number: Optional[str] = None
    """
    Serial number of the certificate issued from this CSR, if issued.
    """

    auto_renew: bool = False
    """
    Whether automatic certificate renewal is enabled for this entry.
    """

    renew_before_days: Optional[int] = None
    """
    Number of days before expiration to trigger automatic renewal.
    """

    renewal_count: int = 0
    """
    Number of automatic renewals performed so far.
    """

    updated_at: Optional[datetime] = None
    """
    Timestamp of the last status or metadata update, if any.
    """

    def __post_init__(self) -> None:
        """
        Ensure a ``SanEntries`` instance is initialized when ``san`` is ``None``.
        """
        if self.san is None:
            self.san = SanEntries()

    def to_dict(self) -> dict[str, Any]:
        """
        Convert this CSR entry into a JSON-compatible dictionary.

        Timestamps are converted to ISO format strings, and nested ``subject``
        and ``san`` objects are serialized to dictionaries when present.

        :returns: Dictionary representation of the CSR entry.
        """
        return {
            "csr_id": self.csr_id,
            "status": self.status,
            "created_at": _dt_to_iso(self.created_at),
            "subject": self.subject.to_dict() if self.subject is not None else None,
            "san": self.san.to_dict() if self.san is not None else None,
            "ca": self.ca,
            "csr_pem": self.csr_pem,
            "issued_serial_number": self.issued_serial_number,
            "auto_renew": self.auto_renew,
            "renew_before_days": self.renew_before_days,
            "renewal_count": self.renewal_count,
            "updated_at": _dt_to_iso(self.updated_at) if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """
        Build a ``CsrEntry`` instance from a dictionary representation.

        Parses ``created_at`` and optional ``updated_at`` timestamps from ISO
        strings and reconstructs nested ``DistinguishedName`` and ``SanEntries``
        objects when provided.

        :param data: Dictionary containing CSR fields and serialized values.
        :raises ValueError: If ``created_at`` cannot be parsed into a valid ``datetime``.
        :raises KeyError: If required keys such as ``csr_id``, ``status``, or ``created_at`` 
                are missing.
        :returns: Reconstructed ``CsrEntry`` instance.
        """
        created_at = _dt_from_iso(data["created_at"]) if data.get("created_at") else None
        if created_at is None:
            raise ValueError("created_at must not be None")

        subject_data = data.get("subject")
        san_data = data.get("san")

        return cls(
            csr_id=str(data["csr_id"]),
            status=data["status"],
            created_at=created_at,
            subject=(
                DistinguishedName.from_dict(subject_data) if subject_data is not None else None
            ),
            san=SanEntries.from_dict(san_data) if san_data is not None else None,
            ca=data.get("ca"),
            csr_pem=data.get("csr_pem"),
            issued_serial_number=data.get("issued_serial_number"),
            auto_renew=bool(data.get("auto_renew", False)),
            renew_before_days=data.get("renew_before_days"),
            renewal_count=int(data.get("renewal_count", 0)),
            updated_at=_dt_from_iso(data["updated_at"]) if data.get("updated_at") else None,
        )

    def to_json(self, **kwargs: Any) -> str:
        """
        Serialize this CSR entry to a JSON-formatted string.

        Delegates dictionary conversion to :meth:`to_dict` and passes extra
        keyword arguments through to :func:`json.dumps`.

        :param kwargs: Additional keyword arguments forwarded to ``json.dumps``.
        :returns: JSON string representing this CSR entry.
        """
        return json.dumps(self.to_dict(), **kwargs)

    @classmethod
    def from_json(cls, raw: str) -> Self:
        """
        Deserialize a ``CsrEntry`` instance from a JSON string.

        Parses ``raw`` with :func:`json.loads` and delegates construction to
        :meth:`from_dict`.

        :param raw: JSON string containing serialized CSR data.
        :type raw: str
        :raises json.JSONDecodeError: If ``raw`` is not valid JSON.
        :returns: Reconstructed ``CsrEntry`` instance.
        """
        return cls.from_dict(json.loads(raw))


if __name__ == "__main__": # pragma: no cover
    from doctest import FAIL_FAST, testfile
    
    be_verbose = False
    be_verbose = True
    option_flags = 0
    option_flags = FAIL_FAST
    test_sum = 0
    test_failed = 0
    passed_files = 0
    # Pfad zu den dokumentierenden Tests
    testfiles_dir = Path(__file__).parents[4] / "doc/source/devel"
    test_files = [
        "get_started_db_certificate_sign_request.rst",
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
                print(f"\nKeep going! You already passed {passed_files} files "
                  f"with {test_sum} tests before this hit.")                
                break  # Stop on first failure if FAIL_FAST is set
            passed_files += 1
        else:
            print(f"⚠️ Warning: Test file {test_file.name} not found.")
    if test_failed == 0:
        print(f"\nDocTests passed without errors, {test_sum} tests.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
