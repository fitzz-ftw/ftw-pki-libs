# File: src/ftwpki/baselibs/db/revoke_crl.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
revoke_crl
===============================


Modul revoke_crl documentation
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Self

from ftwpki.baselibs.db.db_certificates import _dt_from_iso, _dt_to_iso


@dataclass(slots=True)
class RevokedEntry:
    """Data class for a single revoked certificate entry in a CRL."""

    serial_number: str
    """Serial number of the revoked certificate."""

    revocation_date: datetime
    """Timestamp when the certificate was revoked."""

    reason: Optional[str] = None
    """Optional revocation reason."""

    def to_dict(self) -> dict[str, Any]:
        """Convert this revoked entry to a plain dictionary."""
        return {
            "serial_number": str(self.serial_number),
            "revocation_date": _dt_to_iso(self.revocation_date),
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Create a RevokedEntry instance from a dictionary."""
        revocation_date = (_dt_from_iso(data["revocation_date"]) 
                           if data.get("revocation_date") else None)
        if revocation_date is None:
            raise ValueError("revocation_date must not be None")

        return cls(
            serial_number=str(data["serial_number"]),
            revocation_date=revocation_date,
            reason=data.get("reason"),
        )

    def to_json(self, **kwargs: Any) -> str:
        """Serialize this revoked entry to a JSON string."""
        return json.dumps(self.to_dict(), **kwargs)

    @classmethod
    def from_json(cls, raw: str) -> Self:
        """Deserialize a RevokedEntry instance from a JSON string."""
        return cls.from_dict(json.loads(raw))

@dataclass(slots=True)
class CrlEntry:
    """Data class for a generated X.509 Certificate Revocation List record."""

    crl_id: str
    """Unique identifier of the CRL record."""

    ca: str
    """Identifier or serial number of the issuing CA."""

    crl_number: int
    """Monotonically increasing CRL number."""

    this_update: datetime
    """Timestamp when this CRL was issued."""

    next_update: Optional[datetime] = None
    """Timestamp when the next CRL is expected."""

    crl_pem: Optional[str] = None
    """PEM-encoded CRL payload."""

    crl_der_b64: Optional[str] = None
    """Base64-encoded DER CRL payload if stored in binary form."""

    revoked_entries: list[RevokedEntry] = field(default_factory=list)
    """List of revoked certificates included in this CRL."""

    def to_dict(self) -> dict[str, Any]:
        """Convert this CRL entry to a plain dictionary."""
        return {
            "crl_id": self.crl_id,
            "ca": str(self.ca),
            "crl_number": int(self.crl_number),
            "this_update": _dt_to_iso(self.this_update) if self.this_update else None,
            "next_update": _dt_to_iso(self.next_update) if self.next_update else None,
            "crl_pem": self.crl_pem,
            "crl_der_b64": self.crl_der_b64,
            "revoked_entries": [entry.to_dict() for entry in self.revoked_entries],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Create a CrlEntry instance from a dictionary."""
        this_update = _dt_from_iso(data["this_update"]) if data.get("this_update") else None
        if this_update is None:
            raise ValueError("this_update must not be None")

        raw_entries = data.get("revoked_entries") or []

        return cls(
            crl_id=str(data["crl_id"]),
            ca=str(data["ca"]),
            crl_number=int(data["crl_number"]),
            this_update=this_update,
            next_update=_dt_from_iso(data["next_update"]) if data.get("next_update") else None,
            crl_pem=data.get("crl_pem"),
            crl_der_b64=data.get("crl_der_b64"),
            revoked_entries=[RevokedEntry.from_dict(item) for item in raw_entries],
        )

    def to_json(self, **kwargs: Any) -> str:
        """Serialize this CRL entry to a JSON string."""
        return json.dumps(self.to_dict(), **kwargs)

    @classmethod
    def from_json(cls, raw: str) -> Self:
        """Deserialize a CrlEntry instance from a JSON string."""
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
        "get_started_revoke_crl.rst",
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
