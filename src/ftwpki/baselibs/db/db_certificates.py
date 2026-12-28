# File: src/ftwpki/baselibs/db/db_certificates.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
db_certificates
===============================


Modul db_certificates documentation
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Optional, Self

from cryptography import x509

from ftwpki.baselibs.core import clean_distinguished_name
from ftwpki.baselibs.db.types_protocols import (
    CERT_STATUS_EXPIRED,
    CERT_STATUS_VALID,
    VALID_CERT_STATUSES,
)


def _dt_to_iso(value: datetime) -> str:
    """
    Convert a ``datetime.datetime`` value to an ISO 8601 string.

    :param value: Datetime value to convert.
    :raises TypeError: If ``value`` is not a ``datetime.datetime`` instance.
    :returns: ISO 8601 formatted string.
    """
    if not isinstance(value, datetime):
        raise TypeError(f"Argument must be a datetime, got {type(value)}.")
    return value.isoformat()

def _dt_from_iso(value: str) -> datetime:
    """
    Parse an ISO 8601 string into a ``datetime.datetime`` value.

    :param value: ISO 8601 string to parse.
    :raises TypeError: If ``value`` is not a string.
    :raises ValueError: If ``value`` is not a valid ISO 8601 string.
    :returns: Parsed ``datetime.datetime`` value.
    """
    return datetime.fromisoformat(value)


@dataclass(slots=True)
class DistinguishedName:
    """
    A pure data class for x509 distinguished name attributes.
    """

    common_name: str
    """
    The common name (CN) component of the distinguished name.
    """

    country_name: Optional[str] =None
    """
    The country name (C) component of the distinguished name.
    """


    email: Optional[str] = None
    """The email address component of the distinguished name."""

    state_or_province_name: Optional[str] = None
    """
    The state or province name (ST) component of the distinguished name.
    """

    locality_name: Optional[str] = None
    """
    The locality name (L) component of the distinguished name.
    """

    organization_name: Optional[str] = None
    """
    The organization name (O) component of the distinguished name.
    """

    organizational_unit_name: Optional[str] = None
    """
    The organizational unit name (OU) component of the distinguished name.
    """

    def to_dict(self) -> dict[str, Any]:
        """
        Convert the distinguished name into a dictionary.

        :returns: Dictionary with all distinguished name fields.
        """
        ret = {
            "common_name": self.common_name,
            "country_name": self.country_name,
            "email": self.email,
            "state_or_province_name": self.state_or_province_name,
            "locality_name": self.locality_name,
            "organization_name": self.organization_name,
            "organizational_unit_name": self.organizational_unit_name,
        }
        
        return clean_distinguished_name(ret)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """
        Create a DistinguishedName instance from a dictionary.

        :param data: Dictionary with distinguished name fields.
        :returns: New DistinguishedName instance.
        """
        return cls(
            country_name=data.get("country_name"),
            common_name=data["common_name"],
            email=data.get("email"),
            state_or_province_name=data.get("state_or_province_name"),
            locality_name=data.get("locality_name"),
            organization_name=data.get("organization_name"),
            organizational_unit_name=data.get("organizational_unit_name"),
        )

    def to_json(self, **kwargs: Any) -> str:
        """
        Serialize the distinguished name to a JSON string.

        :param kwargs: Extra keyword arguments passed to json.dumps.
        :returns: JSON string representation of the distinguished name.
        """
        return json.dumps(self.to_dict(), **kwargs)

    def as_hash20(self)->str:
        """
        Build a 20-character SHA-256 hex digest for this distinguished name.

        :returns: First 20 hex characters of the UTF-8 JSON SHA-256 digest.
        """
        content = {
                        "country_name": self.country_name,
                        "common_name": self.common_name,
                        "email": self.email,
                        "locality_name": self.locality_name,
                        "organization_name": self.organization_name,
                        "organizational_unit_name": self.organizational_unit_name,
                        "state_or_province_name": self.state_or_province_name,
                    }
        content = json.dumps(
            clean_distinguished_name(content),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")

        return sha256(content).hexdigest()[:20]


    @classmethod
    def from_json(cls, raw: str) -> Self:
        """
        Create a DistinguishedName instance from a JSON string.

        :param raw: JSON string with distinguished name fields.
        :returns: New DistinguishedName instance.
        """
        return cls.from_dict(json.loads(raw))

    @classmethod
    def from_x509(cls, name: x509.Name) -> Self:
        """
        Create a DistinguishedName instance from an x509.Name object.

        :param name: X.509 name object from cryptography.
        :raises ValueError: If COMMON_NAME is missing.
        :returns: New DistinguishedName instance.
        """
        # Map X.509 NameOID attributes to dataclass fields.
        oid_map: dict[x509.ObjectIdentifier, str] = {
            x509.NameOID.COUNTRY_NAME: "country_name",
            x509.NameOID.COMMON_NAME: "common_name",
            x509.NameOID.EMAIL_ADDRESS: "email",
            x509.NameOID.STATE_OR_PROVINCE_NAME: "state_or_province_name",
            x509.NameOID.LOCALITY_NAME: "locality_name",
            x509.NameOID.ORGANIZATION_NAME: "organization_name",
            x509.NameOID.ORGANIZATIONAL_UNIT_NAME: "organizational_unit_name",
        }

        values: dict[str, Any] = {}
        for oid, attr_name in oid_map.items():
            attrs = name.get_attributes_for_oid(oid)

            if attrs:
                values[attr_name] = attrs[0].value

        if "common_name" not in values:
            raise ValueError("x509.Name must contain COMMON_NAME.")

        return cls.from_dict(values)



@dataclass(slots=True)
class SanEntries:
    """
    A pure data class for x509 SAN attributes.
    """

    dns_names: Optional[list] = field(default_factory=list)
    """
    List of DNS names in the subject alternative name extension.
    """

    ip_addresses: Optional[list] = field(default_factory=list)
    """
    List of IP addresses in the subject alternative name extension.
    """

    emails: Optional[list] = field(default_factory=list)
    """
    List of email addresses in the subject alternative name extension.
    """

    uris: Optional[list] = field(default_factory=list)
    """
    List of URIs in the subject alternative name extension.
    """

    def to_dict(self) -> dict[str, list[str]]:
        """
        Convert SAN entries into a dictionary of string lists.

        :returns: Dictionary with normalized SAN lists.
        """
        return {
            "dns_names": list(self.dns_names if self.dns_names else []),
            "ip_addresses": list(self.ip_addresses if self.ip_addresses else []),
            "emails": list(self.emails if self.emails else []),
            "uris": list(self.uris if self.uris else []),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """
        Create a SanEntries instance from a dictionary.

        :param data: Dictionary with SAN fields.
        :returns: New SanEntries instance.
        """
        return cls(
            dns_names=list(data.get("dns_names") or []),
            ip_addresses=list(data.get("ip_addresses") or []),
            emails=list(data.get("emails") or []),
            uris=list(data.get("uris") or []),
        )

    def to_json(self, **kwargs: Any) -> str:
        """
        Serialize SAN entries to a JSON string.

        :param kwargs: Extra keyword arguments passed to json.dumps.
        :returns: JSON string representation of the SAN entries.
        """
        return json.dumps(self.to_dict(), **kwargs)

    @classmethod
    def from_json(cls, raw: str) -> Self:
        """
        Create a SanEntries instance from a JSON string.

        :param raw: JSON string with SAN fields.
        :returns: New SanEntries instance.
        """
        return cls.from_dict(json.loads(raw))

    @classmethod
    def from_x509(cls, extensions: x509.Extensions) -> Self:
        """
        Extract SAN entries from an x509.Extensions collection.

        :param extensions: X.509 extensions collection from a certificate.
        :returns: New SanEntries instance, or an empty one if SAN is absent.
        """
        # Return empty SAN lists when the extension is not present.
        try:
            san_ext = extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        except x509.ExtensionNotFound:
            return cls()

        data ={
            "dns_names":list(san_ext.get_values_for_type(x509.DNSName)),
            "ip_addresses":[str(addr) for addr in san_ext.get_values_for_type(x509.IPAddress)],
            "emails":list(san_ext.get_values_for_type(x509.RFC822Name)),
            "uris":list(san_ext.get_values_for_type(x509.UniformResourceIdentifier)),
        }
        return cls.from_dict(data)

@dataclass(slots=True)
class CertificateEntry:
    # SECTION - Fields
    """
    A pure data for x509 certificate attributes.
    """

    serial_number: str
    """
    The serial number of the certificate.
    """
    cert_type: str
    """
    The type classification of the certificate.
    """
    status: str
    """
    The current status flag of the certificate.
    """
    not_before: datetime
    """
    The start timestamp of the certificate validity period.
    """
    not_after: datetime
    """
    The end timestamp of the certificate validity period.
    """

    # Database only entries
    _id: Optional[str] = None
    """
    Document identifier set internally by the class.
    """
    _rev: Optional[str] = None 
    """
    Document revision managed only by CouchDB.
    """

    # Ausgelagerte DN-Klasse
    subject: Optional[DistinguishedName] = None
    """
    The distinguished name subject of the certificate.
    """
    issuer: Optional[DistinguishedName] = None
    """
    The distinguished name issuer of the certificate.
    """

    # SANs
    san: Optional[SanEntries] = None
    """
    The subject alternative names associated with the certificate.
    """

    ocsp_uris: list = field(default_factory=list)
    """
    List of OCSP responder URIs.
    """
    crl_uris: list = field(default_factory=list)
    """
    List of CRL distribution point URIs.
    """

    path_length: Optional[int] = None
    """
    The maximum path length constraint for CA certificates.
    """

    revocation_date: Optional[datetime] = None
    """
    The timestamp when the certificate was revoked.
    """

    revocation_reason: Optional[str] = None
    """
    The reason for certificate revocation.
    """
    # !SECTION - Fields

    def __post_init__(self) -> None:
        """
        Initialize the document ID when issuer and serial are set, and default SAN.

        """
        if not self._id and (self.issuer and self.serial_number):
            self. _id = self.create_id(str(self.serial_number), str(self.issuer.as_hash20()))
        if self.san is None:
            self.san = SanEntries()

    @staticmethod
    def create_id(serial_number:str, issuer_hash:str)->str:
        """
        Build a document ID from serial number, issuer hash, and current UTC timestamp.

        :param serial_number: Certificate serial number.
        :param issuer_hash: Issuer distinguished name hash string.
        :returns: Generated document identifier string.
        """
        id = "".join(
            [
                str(serial_number),
                str(issuer_hash),
                f"{datetime.now(timezone.utc).timestamp()}",
            ]
        )
        return id

    @staticmethod
    def validate_status_entry(status: str, not_after: str) -> str:
        """
        Validate a certificate status code, falling back to expired by date.

        :param status: Status code string to validate.
        :param not_after: ISO-8601 UTC date or timestamp string for expiry.
        :raises TypeError: If ``status`` is not a string.
        :raises ValueError: If ``status`` is invalid and not expired, or if
            ``not_after`` cannot be parsed.
        :returns: Normalized status code or the expired status code.
        """
        if not isinstance(status, str):
            raise TypeError(f"Expected str, got {type(status).__name__}.")
        normalized = status.upper()
        if len(normalized) == 1 and normalized in VALID_CERT_STATUSES:
            return normalized
        expiry_date = datetime.fromisoformat(not_after).date()
        if datetime.now(timezone.utc).date() > expiry_date:
            return CERT_STATUS_EXPIRED
        raise ValueError(f"Wrong value for {status=}.")

    def to_dict(self) -> dict[str, Any]:
        """
        Convert the certificate entry into a dictionary.

        :returns: Dictionary representation with _id and optional _rev.
        """
        issuer_hash20 = str(self.issuer.as_hash20() if self.issuer is not None else "")
        if not self._id:
            self._id = self.create_id(
                str(self.serial_number), issuer_hash20
            )
        ret= {
            "_id": self._id,
            "serial_number": str(self.serial_number),
            "cert_type": self.cert_type,
            "issuer_hash20": issuer_hash20,
            "status": self.validate_status_entry(self.status, _dt_to_iso(self.not_after)),
            "not_before": _dt_to_iso(self.not_before),
            "not_after": _dt_to_iso(self.not_after),
            "subject": self.subject.to_dict() if self.subject is not None else None,
            "issuer": self.issuer.to_dict() if self.issuer is not None else None,
            "san": self.san.to_dict() if self.san is not None else None,
            "ocsp_uris": list(self.ocsp_uris),
            "crl_uris": list(self.crl_uris),
            "path_length": self.path_length,
            "revocation_date": _dt_to_iso(self.revocation_date) if self.revocation_date else None,
            "revocation_reason": self.revocation_reason,
        }
        if self._rev:
            ret["_rev"] = self._rev # Zeile 417
        return ret

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """
        Create a CertificateEntry instance from a dictionary.

        :param data: Dictionary with certificate entry fields.
        :raises ValueError: If not_before or not_after resolves to None.
        :returns: New CertificateEntry instance.
        """
        not_before = _dt_from_iso(data["not_before"]) if data["not_before"] else None
        not_after = _dt_from_iso(data["not_after"]) if data["not_after"] else None
        if not_before is None or not_after is None:
            raise ValueError("not_before and not_after must not be None")

        subject_data = data.get("subject")
        san_data = data.get("san")
        issuer_data = data.get("issuer")
        rev = data.get("_rev")
        subject= \
            DistinguishedName.from_dict(subject_data) if subject_data is not None else None

        issuer = DistinguishedName.from_dict(issuer_data) if issuer_data is not None else None
        id = data.get("_id")
        if not id and issuer:
            id = cls.create_id(str(data["serial_number"]), str(issuer.as_hash20() 
                                                               if issuer is not None else ""))
        state = (cls.validate_status_entry(data["status"], data["not_after"]) 
                 if "status" in data else CERT_STATUS_VALID)
        return cls(
            _id = id,
            _rev = rev if rev else None,
            serial_number=str(data["serial_number"]),
            cert_type=data["cert_type"],
            status= state,
            not_before=not_before,
            not_after=not_after,
            subject=subject,
            issuer=issuer,
            san=SanEntries.from_dict(san_data) if san_data is not None else None,
            ocsp_uris=list(data.get("ocsp_uris") or []),
            crl_uris=list(data.get("crl_uris") or []),
            path_length=data.get("path_length"),
            revocation_date=(_dt_from_iso(data["revocation_date"]) 
                             if "revocation_date" in data and data["revocation_date"] is not None 
                             else None),
            revocation_reason=data.get("revocation_reason"),
        )

    def to_json(self, **kwargs: Any) -> str:
        """
        Serialize the certificate entry to a JSON string.

        :param kwargs: Extra keyword arguments passed to json.dumps.
        :returns: JSON string representation of the certificate entry.
        """
        return json.dumps(self.to_dict(), **kwargs)

    @classmethod
    def from_json(cls, raw: str) -> Self:
        """
        Create a CertificateEntry instance from a JSON string.

        :param raw: JSON string with certificate entry fields.
        :returns: New CertificateEntry instance.
        """
        return cls.from_dict(json.loads(raw))

    @classmethod
    def from_x509(cls, certificate: x509.Certificate) -> Self:
        """
        Create a CertificateEntry instance from an x509.Certificate object.

        :param certificate: X.509 certificate object from cryptography.
        :returns: New CertificateEntry instance.
        """
        # Extract validity dates and optional CA path length constraint.
        not_before = (getattr(certificate, "not_valid_before_utc", None) 
                      or certificate.not_valid_before)
        not_after = getattr(certificate, "not_valid_after_utc", None) or certificate.not_valid_after

        path_length: int | None = None
        try:
            basic_constraints = certificate.extensions.get_extension_for_class(
                x509.BasicConstraints
            ).value
            path_length = basic_constraints.path_length
        except x509.ExtensionNotFound:  # Zeile 502-503
            path_length = None

        data: dict[str, Any] = {
            "serial_number": str(certificate.serial_number),
            "cert_type": "",
            "status": CERT_STATUS_VALID,
            "not_before": _dt_to_iso(not_before),
            "not_after": _dt_to_iso(not_after),
            "subject": DistinguishedName.from_x509(certificate.subject).to_dict(),
            "issuer": DistinguishedName.from_x509(certificate.issuer).to_dict(),
            "san": SanEntries.from_x509(certificate.extensions).to_dict(),
            "ocsp_uris": [],
            "crl_uris": [],
            "path_length": path_length,
            "revocation_date": None,
            "revocation_reason": None,
        }
        return cls.from_dict(data)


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
        "get_started_db_certificates.rst",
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
