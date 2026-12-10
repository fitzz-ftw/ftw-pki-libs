>>> class A: pass

>>> a=A()

>>> from ftwpki.baselibs.zodb.certificates import SanEntries

>>> from ftwpki.baselibs.zodb.certificates import DistinguishedName

>>> from ftwpki.baselibs.zodb.certificates import CertificateEntry

>>> cert = CertificateEntry(parent=a, 
...                        serial_number="hx428203748519",
...                        cert_type="server",
...                        status="v",
...                        not_before="12.07.26",
...                        not_after = "12.08.26",
...                        subject=DistinguishedName(country_name="DE", common_name="Test object")
...                        )

>>> hasattr(a, "_p_changed")
True

>>> cert.subject._parent() == cert
True

>>> cert.san._parent() == cert
True

>>> cert #doctest: +NORMALIZE_WHITESPACE
CertificateEntry(serial_number='hx428203748519', 
    cert_type='server', 
    status='v', 
    not_before='12.07.26', 
    not_after='12.08.26', 
    subject=DistinguishedName(country_name='DE', 
        common_name='Test object', 
        email=None,
        state_or_province_name=None,
        locality_name=None, 
        organization_name=None, 
        organizational_unit_name=None), 
    san=SanEntries(dns_names=[], 
        ip_addresses=[], 
        emails=[], 
        uris=[]), 
    ocsp_uris=[], 
    crl_uris=[], 
    path_length=None, 
    revocation_date=None, 
    revocation_reason=None)
