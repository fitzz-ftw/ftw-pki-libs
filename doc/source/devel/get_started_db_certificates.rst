Getting Started: ``ftwpki.baselibs.db.db_certificates``
========================================================

.. currentmodule:: ftwpki.baselibs.db.db_certificates

Imports and test fixtures
-------------------------

>>> from datetime import datetime, timedelta, timezone
>>> import ipaddress
>>> from cryptography import x509
>>> from cryptography.hazmat.primitives import hashes
>>> from cryptography.hazmat.primitives.asymmetric import rsa
>>> from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
>>> from ftwpki.baselibs.db.db_certificates import (
...     CertificateEntry,
...     DistinguishedName,
...     SanEntries,
...     _dt_from_iso,
...     _dt_to_iso,
... )

>>> now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
>>> later = now + timedelta(days=365)

Date-time ISO helpers
---------------------

>>> _dt_to_iso(None)
Traceback (most recent call last):
...
TypeError: Argument must be a datetime, got <class 'NoneType'>.

>>> iso_str = _dt_to_iso(now)
>>> _dt_from_iso(None) #doctest: +ELLIPSIS
Traceback (most recent call last):
...
TypeError: fromisoformat...argument must be str...

Until Python 3.14:
TypeError: fromisoformat: argument must be str

Since Python 3.15:
TypeError: fromisoformat() argument must be str, not None


>>> _dt_from_iso(iso_str) == now
True

``DistinguishedName`` serialization and X.509 conversion
--------------------------------------------------------

>>> dn = DistinguishedName(
...     country_name="DE",
...     common_name="example.org",
...     email="admin@example.org",
...     state_or_province_name="North Rhine-Westphalia",
...     locality_name="Remscheid",
...     organization_name="Fitzz TeXnik Welt",
...     organizational_unit_name="PKI",
... )
>>> dn_dict = dn.to_dict()
>>> dn_dict["common_name"]
'example.org'
>>> dn_json = dn.to_json()
>>> dn_from_json = DistinguishedName.from_json(dn_json)
>>> dn_from_json == dn
True

Building a ``DistinguishedName`` from a cryptography ``x509.Name``:

>>> x509_name = x509.Name(
...     [
...         x509.NameAttribute(NameOID.COUNTRY_NAME, "DE"),
...         x509.NameAttribute(NameOID.COMMON_NAME, "ca.example.org"),
...         x509.NameAttribute(NameOID.EMAIL_ADDRESS, "ca@example.org"),
...         x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "NRW"),
...         x509.NameAttribute(NameOID.LOCALITY_NAME, "Remscheid"),
...         x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Example Org"),
...         x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Root CA"),
...     ]
... )
>>> dn_from_x509 = DistinguishedName.from_x509(x509_name)
>>> dn_from_x509.common_name
'ca.example.org'

Missing ``COUNTRY_NAME`` or ``COMMON_NAME`` raises ``ValueError``:

>>> incomplete_name = x509.Name([x509.NameAttribute(NameOID.COUNTRY_NAME, "US")])
>>> DistinguishedName.from_x509(incomplete_name)
Traceback (most recent call last):
    ...
ValueError: x509.Name must contain COMMON_NAME.

``SanEntries`` serialization and X.509 extension parsing
---------------------------------------------------------

>>> san = SanEntries(
...     dns_names=["example.org", "www.example.org"],
...     ip_addresses=["127.0.0.1", "::1"],
...     emails=["ops@example.org"],
...     uris=["https://example.org/"],
... )
>>> san_roundtrip = SanEntries.from_json(san.to_json())
>>> san_roundtrip == san
True

Explicit ``None`` fields in ``SanEntries`` normalize to empty lists in
``to_dict()``:

>>> san_none = SanEntries(
...     dns_names=None,
...     ip_addresses=None,
...     emails=None,
...     uris=None,
... )
>>> san_none.to_dict()
{'dns_names': [], 'ip_addresses': [], 'emails': [], 'uris': []}

Parsing ``x509.Extensions`` with a ``SubjectAlternativeName`` extension:

>>> key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
>>> san_ext = x509.SubjectAlternativeName(
...     [
...         x509.DNSName("service.example.org"),
...         x509.IPAddress(ipaddress.IPv4Address("192.0.2.10")),
...         x509.RFC822Name("sec@example.org"),
...         x509.UniformResourceIdentifier("https://service.example.org"),
...     ]
... )
>>> cert = (
...     x509.CertificateBuilder()
...     .subject_name(x509_name)
...     .issuer_name(x509_name)
...     .public_key(key.public_key())
...     .serial_number(x509.random_serial_number())
...     .not_valid_before(now)
...     .not_valid_after(later)
...     .add_extension(san_ext, critical=False)
...     .sign(key, hashes.SHA256())
... )
>>> parsed_san = SanEntries.from_x509(cert.extensions)
>>> parsed_san.dns_names
['service.example.org']
>>> parsed_san.ip_addresses
['192.0.2.10']

Parsing ``x509.Extensions`` without a ``SubjectAlternativeName`` extension
returns an empty ``SanEntries`` instance:

>>> cert_no_san = (
...     x509.CertificateBuilder()
...     .subject_name(x509_name)
...     .issuer_name(x509_name)
...     .public_key(key.public_key())
...     .serial_number(x509.random_serial_number())
...     .not_valid_before(now)
...     .not_valid_after(later)
...     .sign(key, hashes.SHA256())
... )
>>> SanEntries.from_x509(cert_no_san.extensions) == SanEntries()
True

``CertificateEntry`` serialization and error handling
-------------------------------------------------------

>>> entry = CertificateEntry(
...     serial_number="1001",
...     cert_type="server",
...     status="V",
...     not_before=now,
...     not_after=later,
...     subject=dn,
...     san=san,
...     ocsp_uris=["http://ocsp.example.org"],
...     crl_uris=["http://crl.example.org/ca.crl"],
...     path_length=0,
...     revocation_date=None,
...     revocation_reason=None,
... )


``entry`` has no ``issuer`` when constructed, so ``entry._id`` stays ``None``
after ``__post_init__()``.

>>> entry._id is None
True

>>> entry.issuer is None
True

Calling ``entry.to_json()`` invokes ``to_dict()``,
which generates and stores ``entry._id`` for persistence (without an issuer
hash because ``issuer`` is ``None``).

>>> _ = entry.to_dict()

>>> entry._id is None
False

>>> entry.issuer is None
True

Rebuilding ``entry_roundtrip`` from that
JSON preserves that ``_id``, which is why ``entry_roundtrip == entry`` is
``True`` once ``entry`` has been serialized.

>>> entry_roundtrip = CertificateEntry.from_json(entry.to_json())

>>> entry_roundtrip == entry
True



When an ``issuer`` is provided on construction, ``_id`` is generated
immediately and contains the 20-character issuer hash:

>>> entry_with_issuer = CertificateEntry(
...     serial_number="1003",
...     cert_type="server",
...     status="valid",
...     not_before=now,
...     not_after=later,
...     subject=dn,
...     issuer=dn_from_x509,
... )
>>> entry_with_issuer._id is not None
True

>>> dn_from_x509.as_hash20() in entry_with_issuer._id
True



Optional ``subject`` and ``san`` can also be ``None`` in serialized data:

>>> minimal_entry = CertificateEntry(
...     serial_number="1002",
...     cert_type="client",
...     status="r",
...     not_before=now,
...     not_after=later,
...     revocation_date=now,
...     revocation_reason="keyCompromise",
... )
>>> raw_dict = minimal_entry.to_dict()
>>> raw_dict["subject"] = None
>>> raw_dict["san"] = None
>>> raw_dict["ocsp_uris"] = None
>>> raw_dict["crl_uris"] = None
>>> rebuilt = CertificateEntry.from_dict(raw_dict)
>>> rebuilt.subject is None
True
>>> rebuilt.san == SanEntries()
True

Missing ``not_before`` or ``not_after`` raises ``ValueError``:

>>> bad_dict = dict(raw_dict, not_before=None)
>>> CertificateEntry.from_dict(bad_dict)
Traceback (most recent call last):
    ...
ValueError: not_before and not_after must not be None

When ``_rev`` is set on an entry, ``to_dict()`` includes ``"_rev"`` in the
serialized output:

Loading a document dictionary from CouchDB that contains ``"_rev"``
preserves the revision on the ``CertificateEntry`` instance and keeps it in
``to_dict()`` output:

>>> entry_from_couchdb = {
...     "serial_number":"1004",
...     "cert_type":"server",
...     "status":"v",
...     "not_before":_dt_to_iso(now),
...     "not_after":_dt_to_iso(later),
...     "_rev":"1-abcdef123456",
... }

>>> entry_with_rev=CertificateEntry.from_dict(entry_from_couchdb)

>>> entry_with_rev._rev
'1-abcdef123456'

>>> entry_with_rev.to_dict()["_rev"]
'1-abcdef123456'

Building a ``CertificateEntry`` from a certificate without a
``BasicConstraints`` extension sets ``path_length`` to ``None``:

>>> entry_from_x509 = CertificateEntry.from_x509(cert_no_san)
>>> entry_from_x509.path_length is None
True

Certificate Status Validation
==============================

``CertificateEntry.validate_status_entry`` validates the stored status code before
falling back to a date-based expiration check against ``not_after``.

>>> CertificateEntry.validate_status_entry("V", "2047-12-31T23:59:59+00:00")
'V'

>>> CertificateEntry.validate_status_entry("r", "2047-12-31")
'R'

>>> CertificateEntry.validate_status_entry("", "2020-01-01T00:00:00+00:00")
'E'

>>> CertificateEntry.validate_status_entry(1, "2047-12-31")  # doctest: +ELLIPSIS
Traceback (most recent call last):
    ...
TypeError: Expected str, got int.

>>> CertificateEntry.validate_status_entry("Va", "2047-12-31")  # doctest: +ELLIPSIS
Traceback (most recent call last):
    ...
ValueError: Wrong value for status='Va'.

.. DOC - Context erstellen

Handle minimal Distinguish Name
--------------------------------

>>> dn_min = DistinguishedName(common_name="test")

>>> dn_min.to_dict() #doctest: +NORMALIZE_WHITESPACE
{'common_name': 'test'} 

>>> dn_min.as_hash20()
'd48619cb41cffde30a04'

>>> dn_min.to_json()
'{"common_name": "test"}'


>>> dn_min2 = DistinguishedName.from_dict({"common_name": "test2"})


>>> dn_min2.as_hash20()
'00a595fde6b441ed8aea'


>>> dn_min3 = DistinguishedName.from_json('{"common_name": "test3"}')

>>> dn_min3.as_hash20()
'c2ac68ecbc0b19ad5d4c'
