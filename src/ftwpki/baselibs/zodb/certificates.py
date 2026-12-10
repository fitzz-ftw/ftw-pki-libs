# File: src/fitzzftw/zodblibstest/certificates.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
certificates
===============================

X.509 certificate data structures, persistence, and collections.

This module provides data classes, persistent items, collections, and catalogues
for managing X.509 certificates, distinguished names, and subject alternative names.

"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fitzzftw.zodblibs.abc.item import AbstractItemPersistent
from fitzzftw.zodblibs.base import idx
from fitzzftw.zodblibs.catalogues import Catalogue
from fitzzftw.zodblibs.collections import CollectionBase
from fitzzftw.zodblibs.events import FtwEventMixin
from fitzzftw.zodblibs.observ_list import ObserverableList, field_factory_observ_list


@dataclass(slots=True, order=True, weakref_slot=True)
class DistinguishedData:
    """A pure data class for x509 distinguished name attributes."""

    country_name: str
    """The country name (C) component of the distinguished name."""

    common_name: str
    """The common name (CN) component of the distinguished name."""

    email: Optional[str] = None
    """The email address component of the distinguished name."""

    state_or_province_name: Optional[str] = None
    """The state or province name (ST) component of the distinguished name."""

    locality_name: Optional[str] = None
    """The locality name (L) component of the distinguished name."""

    organization_name: Optional[str] = None
    """The organization name (O) component of the distinguished name."""

    organizational_unit_name: Optional[str] = None
    """The organizational unit name (OU) component of the distinguished name."""


class DistinguishedName(
    FtwEventMixin,
    DistinguishedData,
):
    """Event-mixin enabled distinguished name holding X.509 attributes."""

    __slots__ = ("_p_changed",)

    def __init__(self, parent=None, **kwds: Any) -> None:
        """
        Initializes the distinguished name instance.

        :param parent: The parent object containing this distinguished name.
        :param kwds: Additional keyword arguments for distinguished name attributes.
        """
        super().__init__(parent=parent, **kwds)


@dataclass(slots=True, order=True, weakref_slot=True)
class SanEntriesData:
    """A pure data class for x509 SAN attributes."""

    dns_names: ObserverableList = field(default_factory=field_factory_observ_list)
    """Observable list of DNS names in the subject alternative name extension."""

    ip_addresses: ObserverableList = field(default_factory=field_factory_observ_list)
    """Observable list of IP addresses in the subject alternative name extension."""

    emails: ObserverableList = field(default_factory=field_factory_observ_list)
    """Observable list of email addresses in the subject alternative name extension."""

    uris: ObserverableList = field(default_factory=field_factory_observ_list)
    """Observable list of URIs in the subject alternative name extension."""

    def __post_init__(self):
        """Sets the parent reference on all observable SAN lists."""
        self.dns_names._set_parent(self)
        self.ip_addresses._set_parent(self)
        self.emails._set_parent(self)
        self.uris._set_parent(self)


class SanEntries(FtwEventMixin, SanEntriesData):
    """Event-mixin enabled subject alternative name entries container."""

    __slots__ = ("_p_changed",)

    def __init__(self, parent, **kwds: Any) -> None:
        """
        Initializes the SAN entries container.

        :param parent: The parent object containing these SAN entries.
        :param kwds: Additional keyword arguments for SAN entries.
        """
        super().__init__(parent=parent, **kwds)


@dataclass(slots=True, order=True, weakref_slot=True)
class CertificateEntryData:
    """A pure data for x509 certificate attributes."""

    serial_number: str
    """The serial number of the certificate."""
    cert_type: str
    """The type classification of the certificate."""
    status: str
    """The current status flag of the certificate."""
    not_before: datetime
    """The start timestamp of the certificate validity period."""
    not_after: datetime
    """The end timestamp of the certificate validity period."""

    # Ausgelagerte DN-Klasse
    subject: Optional[DistinguishedName] = None
    """The distinguished name subject of the certificate."""

    # SANs
    san: Optional[SanEntries] = None
    """The subject alternative names associated with the certificate."""

    ocsp_uris: ObserverableList = field(default_factory=field_factory_observ_list)
    """Observable list of OCSP responder URIs."""
    crl_uris: ObserverableList = field(default_factory=field_factory_observ_list)
    """Observable list of CRL distribution point URIs."""

    path_length: Optional[int] = None
    """The maximum path length constraint for CA certificates."""

    revocation_date: Optional[datetime] = None
    """The timestamp when the certificate was revoked."""

    revocation_reason: Optional[str] = None
    """The reason for certificate revocation."""

    def __post_init__(self) -> None:
        """Initializes default SAN entries and sets parent references."""
        if self.san is None:
            self.san = SanEntries(parent=self)
        else:
            self.san._set_parent(self)
        if self.subject is not None and self.subject._parent is None:
            self.subject._set_parent(self)

        self.ocsp_uris.parent = self
        self.crl_uris.parent = self


class CertificateEntry(FtwEventMixin, CertificateEntryData):
    """Event-mixin enabled certificate entry container."""

    __slots__ = ("_p_changed",)

    def __init__(self, *args, parent, **kwargs: Any) -> None:
        """
        Initializes the certificate entry and sets the subject parent reference if present.

        :param args: Positional arguments passed to the underlying entry data.
        :param parent: The parent object containing this certificate entry.
        :param kwargs: Keyword arguments passed to the underlying entry data.
        """
        super().__init__(parent=parent, **kwargs)
        self.subject._set_parent(self) if self.subject is not None else ...


class CertificatePersistent(AbstractItemPersistent[CertificateEntry]):
    """
    Represents X509 certificate data.

    :meta indices_summary:

    :ivar str _ca: The serial number or identifier of the certificate authority.
    """

    _TYPE = "Certificate"

    # __slots__={"_ca",}
    def __init__(
        self,
        index_manager: Catalogue,
        load: CertificateEntry,
        CA: "CertificatePersistent| str",
        **kwargs,
    ) -> None:
        """
        Initializes the persistent certificate item and registers its CA authority link.

        :param index_manager: The catalogue manager handling indexes.
        :param load: The underlying certificate entry payload.
        :param CA: The certificate authority instance or its serial number string.
        :param kwargs: Additional keyword arguments for persistence initialization.
        """
        super().__init__(index_manager, load, **kwargs)
        if isinstance(CA, CertificatePersistent):
            self._ca: str = CA.serial_number
        else:
            self._ca: str = str(CA)
        self._payload._set_parent(self)

    @idx("cert_type")
    @property
    def cert_type(self) -> str:
        """
        The type classification of the certificate **(rw)**.

        :param value: The new certificate type to assign.
        :returns: The type classification of the certificate.
        """
        return self._payload.cert_type

    @cert_type.setter
    def cert_type(self, value: str) -> None:
        """
        The type classification of the certificate **(rw)**.

        :param value: The new certificate type to assign.
        :returns: The type classification of the certificate.
        """
        self._payload.cert_type = value
        self._update_idx("cert_type")

    @property
    def serial_number(self) -> str:
        """
        The serial number of the certificate **(ro)**.

        :returns: The serial number of the certificate.
        """
        return self._payload.serial_number

    @idx("ca")
    @property
    def ca(self) -> str:
        """
        The serial number or identifier of the certificate authority **(rw)**.

        :param value: The new certificate authority instance or identifier string.
        :returns: The serial number or identifier of the certificate authority.
        """
        return self._ca

    @ca.setter
    def ca(self, value: "CertificatePersistent|str") -> None:
        """
        The serial number or identifier of the certificate authority **(rw)**.

        :param value: The new certificate authority instance or identifier string.
        :returns: The serial number or identifier of the certificate authority.
        """
        if isinstance(value, CertificatePersistent):
            self._ca: str = value.serial_number
        else:
            self._ca: str = str(value)
        self._update_idx("ca")

    @idx("status")
    @property
    def status(self) -> str:
        """
        The current status flag of the certificate **(ro)**.

        :returns: The current status flag of the certificate.
        """
        return self._payload.status

    @idx("not_after")
    @property
    def not_after(self) -> datetime:
        """
        The end timestamp of the certificate validity period **(ro)**.

        :returns: The end timestamp of the certificate validity period.
        """
        return self._payload.not_after

    @idx("not_before")
    @property
    def not_before(self) -> datetime:
        """
        The start timestamp of the certificate validity period **(ro)**.

        :returns: The start timestamp of the certificate validity period.
        """
        return self._payload.not_before

    @idx("common_name")
    @property
    def common_name(self) -> str:
        """
        The common name (CN) component of the distinguished name **(ro)**.

        :returns: The common name (CN) component of the distinguished name.
        """
        return self._payload.subject.common_name if self._payload.subject is not None else ""

    @idx("country_name")
    @property
    def country_name(self) -> str:
        """
        The country name (C) component of the distinguished name **(ro)**.

        :returns: The country name (C) component of the distinguished name.
        """
        return self._payload.subject.country_name if self._payload.subject is not None else ""

    @idx("email")
    @property
    def email(self) -> Optional[str]:
        """
        The email address component of the distinguished name **(ro)**.

        :returns: The email address component of the distinguished name, if available.
        """
        return self._payload.subject.email if self._payload.subject is not None else None

    @idx("state_or_province_name")
    @property
    def state_or_province_name(self) -> Optional[str]:
        """
        The state or province name (ST) component of the distinguished name **(ro)**.

        :returns: The state or province name (ST) component of the distinguished name, if available.
        """
        return (
            self._payload.subject.state_or_province_name
            if self._payload.subject is not None
            else None
        )

    @idx("locality_name")
    @property
    def locality_name(self) -> Optional[str]:
        """
        The locality name (L) component of the distinguished name **(ro)**.

        :returns: The locality name (L) component of the distinguished name, if available.
        """
        return self._payload.subject.locality_name if self._payload.subject is not None else None

    @idx("organization_name")
    @property
    def organization_name(self) -> Optional[str]:
        """
        The organization name (O) component of the distinguished name **(ro)**.

        :returns: The organization name (O) component of the distinguished name, if available.
        """
        return (
            self._payload.subject.organization_name if self._payload.subject is not None else None
        )

    @idx("organizational_unit_name")
    @property
    def organizational_unit_name(self) -> Optional[str]:
        """
        The organizational unit name (OU) component of the distinguished name **(ro)**.

        :returns: The organizational unit name (OU) component of the distinguished name,
            if available.
        """
        return (
            self._payload.subject.organizational_unit_name
            if self._payload.subject is not None
            else None
        )

    def find_by_index(self, catalogue_name: str, index_name: str, value) -> list:
        """
        Finds all primary keys matching an exact index value in a catalogue.

        :param catalogue_name: The name of the target catalogue.
        :param index_name: The name of the target index.
        :param value: The exact value to search for.
        :returns: A list of matching primary keys.
        :raises KeyError: If the catalogue or index does not exist.
        """
        catalogue = self._catalogues.get(catalogue_name)
        if catalogue is None:
            raise KeyError(f"Catalogue '{catalogue_name}' not found.")

        index = catalogue.indices.get(index_name)
        if index is None:
            raise KeyError(f"Index '{index_name}' not found in catalogue '{catalogue_name}'.")

        result_set = index.get(value)
        if result_set is None:
            return []

        return list(result_set)

    def find_in_range(self, catalogue_name: str, index_name: str, min_val, max_val) -> list:
        """
        Finds all primary keys whose index value lies within a given range.

        :param catalogue_name: The name of the target catalogue.
        :param index_name: The name of the target index.
        :param min_val: The lower bound of the range.
        :param max_val: The upper bound of the range.
        :returns: A list of matching primary keys.
        :raises KeyError: If the catalogue or index does not exist.
        """
        catalogue = self._catalogues.get(catalogue_name)
        if catalogue is None:
            raise KeyError(f"Catalogue '{catalogue_name}' not found.")

        index = catalogue.indices.get(index_name)
        if index is None:
            raise KeyError(f"Index '{index_name}' not found.")

        pks = []
        for _key, pk_set in index.items(min=min_val, max=max_val):
            pks.extend(list(pk_set))
        return pks

    def __len__(self) -> int:
        """Returns the length of the persistent certificate item."""
        return 1 if self._payload is not None else 0

    def _set_parent(self, parent) -> None:
        """
        Sets the parent reference on the internal payload.

        :param parent: The parent object to assign to the payload.
        """
        self._payload._set_parent(parent)


class CertificateCollection(CollectionBase):
    """Collection container for managing persistent certificate items."""

    def generate_pk(self, item: CertificatePersistent) -> int | object:
        """
        Generates a primary key for a certificate item based on its serial number.

        :param item: The persistent certificate item.
        :returns: The generated primary key as an integer.
        """
        return int(item.serial_number)


class CertificateCatalogue(Catalogue):
    """Catalogue index manager for certificates."""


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
    testfiles_dir = Path(__file__).parents[4] / "doc/source/devel"
    test_files = [
        "get_started_certificates_dn.rst",
        "get_started_certificates_san.rst",
        "get_started_certificates_cert.rst",
        "get_started_certificates_zodb.rst",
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
        print(f"\nDocTests passed without errors, {test_sum} tests, in {passed_files} files.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
