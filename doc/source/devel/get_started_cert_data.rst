Get started with CertificateData
=================================

>>> from datetime import datetime, timezone

>>> from ftwpki.baselibs.cert_data import RevokedCertificateRecordBase

>>> rcrb = RevokedCertificateRecordBase(serial="123", 
...         revocation_date=datetime.now())

>>> rcrb_revoked= rcrb.revoke()

>>> rcrb_revoked2= rcrb.revoke(revocation_time=datetime.now(timezone.utc))
