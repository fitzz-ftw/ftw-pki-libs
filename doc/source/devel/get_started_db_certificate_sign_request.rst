Getting Started: ``ftwpki.baselibs.db.db_certificate_sign_request``
=====================================================================

.. currentmodule:: ftwpki.baselibs.db.db_certificate_sign_request

Imports and fixtures
--------------------

>>> from datetime import datetime, timedelta, timezone
>>> from ftwpki.baselibs.db.db_certificate_sign_request import CsrEntry
>>> from ftwpki.baselibs.db.db_certificates import DistinguishedName, SanEntries

>>> created = datetime(2026, 6, 15, 8, 0, 0, tzinfo=timezone.utc)
>>> updated = created + timedelta(hours=2)
>>> dn = DistinguishedName(
...     country_name="DE",
...     common_name="client.example.org",
...     email="client@example.org",
... )
>>> san = SanEntries(dns_names=["client.example.org"])

``CsrEntry`` serialization and round-trip
------------------------------------------

>>> csr = CsrEntry(
...     csr_id="csr-001",
...     status="pending",
...     created_at=created,
...     subject=dn,
...     san=san,
...     ca="intermediate-ca-1",
...     csr_pem="-----BEGIN CERTIFICATE REQUEST-----\n...\n-----END CERTIFICATE REQUEST-----",
...     issued_serial_number=None,
...     auto_renew=True,
...     renew_before_days=30,
...     renewal_count=1,
...     updated_at=updated,
... )
>>> csr_json = csr.to_json()
>>> restored = CsrEntry.from_json(csr_json)
>>> restored == csr
True
>>> restored.auto_renew
True
>>> restored.renewal_count
1

Optional nested objects and default ``san`` handling
----------------------------------------------------

When ``san`` is omitted or ``None``, ``__post_init__`` initializes an empty
``SanEntries`` instance:

>>> default_csr = CsrEntry(
...     csr_id="csr-002",
...     status="approved",
...     created_at=created,
... )
>>> default_csr.san == SanEntries()
True

Serializing and restoring with ``subject=None`` and ``san=None`` preserves
``subject=None`` and normalizes ``san`` to ``SanEntries()``:

>>> raw_data = default_csr.to_dict()
>>> raw_data["subject"] = None
>>> raw_data["san"] = None
>>> rebuilt = CsrEntry.from_dict(raw_data)
>>> rebuilt.subject is None
True
>>> rebuilt.san == SanEntries()
True

Validation errors
-----------------

``created_at`` must not be ``None`` when building from a dictionary:

>>> invalid_data = dict(raw_data, created_at=None)
>>> CsrEntry.from_dict(invalid_data)
Traceback (most recent call last):
    ...
ValueError: created_at must not be None
