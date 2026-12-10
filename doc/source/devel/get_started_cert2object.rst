>>> from fitzzftw.devtools.testinfra import TestHomeEnvironment
>>> from pathlib import Path
>>> env = TestHomeEnvironment(Path("doc/source/devel/testhome"))
>>> env.setup(True)
>>> cert_path = env.copy2cwd("test-data-zodb/test-user1.crt.pem","test-user1.crt.pem")

>>> from ftwpki.baselibs.core import load_certificate_from_pem

>>> from ftwpki.baselibs.zodb.cert2object import map_x509_cert_to_certificate_entry

>>> cert = load_certificate_from_pem(cert_path.read_bytes())

>>> cd = map_x509_cert_to_certificate_entry(cert)

>>> cd #doctest: +ELLIPSIS +NORMALIZE_WHITESPACE
CertificateEntry(serial_number=240099645581952524441855172645768420099723325200, 
    cert_type='User', 
    status='V', 
    not_before=datetime.datetime(2026, 6, 16, 16, 45, 56, tzinfo=datetime.timezone.utc), 
    not_after=datetime.datetime(2027, 6, 14, 16, 45, 56, tzinfo=datetime.timezone.utc), 
    subject=DistinguishedName(country_name='DE', 
        common_name='Max Mustermann', 
        email=None, 
        state_or_province_name='', 
        locality_name='Hamburg', 
        organization_name='Muster-Verband e.V.', 
        organizational_unit_name='Mitgliederverwaltung'), 
    san=SanEntries(dns_names=[], 
        ip_addresses=[], 
        emails=[], 
        uris=[]), 
    ocsp_uris=['http://ocsp.example.org/ham/members'], 
    crl_uris=['http://pki.example.org/ham/members/people.crl'], 
    path_length=None, 
    revocation_date=None, 
    revocation_reason=None)

>>> import ZODB
>>> db = ZODB.DB(None)
>>> from ftwpki.baselibs.zodb.certificates import CertificateCollection
>>> from BTrees._OOBTree import OOBTree as BTree

>>> collect = CertificateCollection(BTree())

>>> from ftwpki.baselibs.zodb.certificates import CertificateCatalogue

>>> idx_man = CertificateCatalogue(collect,"main")
>>> collect.add_catalogue(idx_man)

>>> from ftwpki.baselibs.zodb.certificates import CertificatePersistent

>>> item1 = CertificatePersistent(idx_man,cd,None)

>>> collect.add(item1)

>>> collect
<CertificateCollection type='OOBTree' items=1 catalogs=1>

>>> import transaction

>>> transaction.commit()

>>> new_item = collect.get(240099645581952524441855172645768420099723325200)

>>> new_item
CertificatePersistent(type: Certificate length: 1)

>>> from dataclasses import asdict

>>> pl =new_item._payload

>>> asdict(pl) # doctest: +NORMALIZE_WHITESPACE
{'serial_number': 240099645581952524441855172645768420099723325200, 
 'cert_type': 'User', 
 'status': 'V', 
 'not_before': datetime.datetime(2026, 6, 16, 16, 45, 56, tzinfo=datetime.timezone.utc), 
 'not_after': datetime.datetime(2027, 6, 14, 16, 45, 56, tzinfo=datetime.timezone.utc), 
 'subject': {'country_name': 'DE', 
    'common_name': 'Max Mustermann', 
    'email': None, 
    'state_or_province_name': '', 
    'locality_name': 'Hamburg', 
    'organization_name': 'Muster-Verband e.V.', 
    'organizational_unit_name': 'Mitgliederverwaltung'}, 
 'san': {'dns_names': [], 
    'ip_addresses': [], 
    'emails': [], 
    'uris': []}, 
 'ocsp_uris': [], 
 'crl_uris': [], 
 'path_length': None, 
 'revocation_date': None, 
 'revocation_reason': None}

>>> from ftwpki.baselibs.zodb.export2sqlite import export_collection_to_sqlite


>> for item in collect._tree.values(): print(item)


>>> export_collection_to_sqlite(collect, "test.sqlite")

>>> export_collection_to_sqlite(collect, "test.sqlite")


>>> from ftwpki.baselibs.zodb.certdb import ZODBManager

>>> zdbm = ZODBManager("first-test.fs")

>>> db = zdbm.open()

>>> db.add_certificate(cert, cert)

>>> db.commit()
>>> db.close()


>>> zdbm.close()

>>> db = zdbm.open()

>> db.certificates


>>> export_collection_to_sqlite(db.certificates, "first-test.sqlite")

>>> db.close()

>>> from datetime import datetime
>>> from ftwpki.baselibs.zodb.export2sqlite import FtwDataclassJSONEncoder
>>> from json import dumps 

>>> fixed_time = datetime(2026, 8, 4, 12, 0, 0)

>>> dumps(fixed_time, cls=FtwDataclassJSONEncoder)
'"2026-08-04T12:00:00"'

>>> test_l = ["a", "b"]

>>> dumps(test_l, cls=FtwDataclassJSONEncoder)
'["a", "b"]'

>>> class A: 
...    "testclass"

>>> a = A()

>>> dumps(a, cls=FtwDataclassJSONEncoder)
'null'

>>> env.teardown()
