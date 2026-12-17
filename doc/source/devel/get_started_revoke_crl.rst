Getting Started: ``ftwpki.baselibs.db.revoke_crl``
===================================================

.. currentmodule:: ftwpki.baselibs.db.revoke_crl

Imports and fixtures
--------------------

>>> from datetime import datetime, timedelta, timezone
>>> from ftwpki.baselibs.db.revoke_crl import CrlEntry, RevokedEntry

>>> revoked_at = datetime(2026, 6, 10, 9, 30, 0, tzinfo=timezone.utc)
>>> next_crl_at = revoked_at + timedelta(days=7)

``RevokedEntry`` serialization and validation
----------------------------------------------

>>> revoked = RevokedEntry(
...     serial_number=1042,
...     revocation_date=revoked_at,
...     reason="keyCompromise",
... )
>>> revoked.serial_number
1042
>>> revoked_json = revoked.to_json()
>>> restored_revoked = RevokedEntry.from_json(revoked_json)
>>> restored_revoked == RevokedEntry(
...     serial_number="1042",
...     revocation_date=revoked_at,
...     reason="keyCompromise",
... )
True

``revocation_date`` cannot be ``None`` when deserializing from a dictionary:

>>> invalid_revoked = revoked.to_dict()
>>> invalid_revoked["revocation_date"] = None
>>> RevokedEntry.from_dict(invalid_revoked)
Traceback (most recent call last):
    ...
ValueError: revocation_date must not be None

``CrlEntry`` serialization and validation
------------------------------------------

>>> crl = CrlEntry(
...     crl_id="crl-2026-001",
...     ca=7,
...     crl_number="1",
...     this_update=revoked_at,
...     next_update=next_crl_at,
...     crl_pem="-----BEGIN X509 CRL-----\n...\n-----END X509 CRL-----",
...     crl_der_b64="MII...",
...     revoked_entries=[restored_revoked],
... )
>>> crl_json = crl.to_json()
>>> restored_crl = CrlEntry.from_json(crl_json)
>>> restored_crl.ca
'7'
>>> restored_crl.crl_number
1
>>> len(restored_crl.revoked_entries)
1
>>> restored_crl.revoked_entries[0] == restored_revoked
True

Empty or ``None`` ``revoked_entries`` normalizes to an empty list:

>>> crl_dict = crl.to_dict()
>>> crl_dict["revoked_entries"] = None
>>> empty_crl = CrlEntry.from_dict(crl_dict)
>>> empty_crl.revoked_entries
[]

``this_update`` cannot be ``None`` when deserializing from a dictionary:

>>> bad_crl = crl.to_dict()
>>> bad_crl["this_update"] = None
>>> CrlEntry.from_dict(bad_crl)
Traceback (most recent call last):
    ...
ValueError: this_update must not be None
