
Get Started: PKI Core Utilities
===============================

>>> import os

>>> isWin = os.name == "nt"
>>> notWin = (not isWin)


Dieses Modul stellt die grundlegenden kryptografischen Werkzeuge bereit. 
Alle Beispiele laufen in einer isolierten Testumgebung.


2. RSA-Schlüssel (generate_rsa_key_pair & load_private_key_from_pem)
--------------------------------------------------------------------

Wir erzeugen ein Schlüsselpaar und laden es zur Verifizierung wieder ein.

>>> from ftwpki.baselibs.core import generate_rsa_key_pair
>>> passw = "CoreSecret2026"
>>> priv_pem, pub_pem = generate_rsa_key_pair(passw, key_size=2048)
>>> b"BEGIN ENCRYPTED PRIVATE KEY" in priv_pem
True

>>> b"BEGIN PUBLIC KEY" in pub_pem
True

Nun mit Eliptic Curve:

>>> from ftwpki.baselibs.core import generate_ec_key_pair
>>> priv_ec_pem, pub_ec_pem = generate_ec_key_pair(passw)
>>> priv_ec_pem.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----")
True


3. Identitäten (create_distinguished_name)
------------------------------------------

Erstellung von X.509 Namen mit Pflichtfeldern und optionalen Attributen.

>>> from ftwpki.baselibs.core import create_distinguished_name

Vollständiger Name

>>> dn_full = create_distinguished_name(
...     "My Node", "DE", "NRW", "RS", "Fritz", "Dev-Unit", "fritz@example.org"
... )
>>> str(dn_full) # doctest: +ELLIPSIS
'<Name(...)>'

>>> str(dn_full.rfc4514_string())
'CN=My Node,1.2.840.113549.1.9.1=fritz@example.org,OU=Dev-Unit,O=Fritz,L=RS,ST=NRW,C=DE'

Minimaler Name (Punkte unterdrücken optionale Felder)

>>> dn_min = create_distinguished_name("Small Node", "DE", "NRW", "RS", "Fritz", ".", ".")
>>> str(dn_min)# doctest: +ELLIPSIS
'<Name(...)>'

>>> str(dn_min.rfc4514_string())
'CN=Small Node,O=Fritz,L=RS,ST=NRW,C=DE'

5. Transformationen (get_pem_bytes & create_chain_bytes)
-----------------------------------------------------------

Handling von Zertifikatsobjekten und Ketten.

>>> from ftwpki.baselibs.core import get_pem_bytes, create_chain_bytes

Stub-Objekt für X.509 Schnittstelle

>>> class StubX509:
...     def public_bytes(self, encoding): return b"CERT_DATA"

>>> cert = StubX509()
>>> get_pem_bytes(cert)
b'CERT_DATA'

>>> create_chain_bytes([cert, cert])
b'CERT_DATACERT_DATA'


6. Fehlerbehandlung
-------------------

Fehlgeschlagene Entschlüsselung wirft einen sauberen ValueError.

>>> from ftwpki.baselibs.core import load_private_key_from_pem, private_key_to_pem
>>> load_private_key_from_pem(priv_pem, "falsches_passwort")
Traceback (most recent call last):
    ...
ftwpki.baselibs.exceptions.PKIEncryptionError: Could not decrypt or load the private key. Check your passphrase.


>>> private_key_obj= load_private_key_from_pem(priv_pem, passw)

>>> private_key_to_pem(private_key_obj) #doctest: +ELLIPSIS
b'-----BEGIN PRIVATE KEY-----...




>>> from pathlib import Path
>>> from fitzzftw.devtools.testinfra import TestHomeEnvironment
>>> env = TestHomeEnvironment(Path("doc/source/devel/testhome"))
>>> env.setup(True)

4. Sicher Speichern (save_pem)
------------------------------

Wir prüfen die automatische Ordnererstellung und die Dateiberechtigungen.

>>> from ftwpki.baselibs.core import save_pem
>>> cert_dir = Path("archive/2026")
>>> key_file = cert_dir / "root.key"

is_private=True sorgt für chmod 600 auf Linux/Unix

>>> save_pem(priv_pem, key_file, is_private=True)
>>> key_file.exists()
True

>>> key_stat= key_file.stat().st_mode

>>> import stat

>>> stat.filemode(key_stat) if notWin else print("'-rw-------'")
'-rw-------'

>>> stat.filemode(key_stat) if isWin else print("'-rw-rw-rw-'")
'-rw-rw-rw-'

>>> key_file.unlink()
>>> save_pem(priv_pem, key_file, is_private=False)
>>> key_file.exists()
True

>>> key_stat= key_file.stat().st_mode

>>> stat.filemode(key_stat) if notWin else print("'-rw-r--r--'")
'-rw-r--r--'

>>> stat.filemode(key_stat) if isWin else print("'-rw-rw-rw-'")
'-rw-rw-rw-'


>>> csr_path = env.copy2cwd("cert_in/node-01.csr", "node-01.csr")
>>> cert_path = env.copy2cwd("tests_pki_root/ca.crt", "ca.crt")

Zertifikat laden

>>> from ftwpki.baselibs.core import load_certificate_from_pem

>>> cert_obj = load_certificate_from_pem(cert_path.read_bytes())
>>> cert_obj.subject.rfc4514_string()
'CN=FTW Dev Root CA,O=FTW Projekte,L=Frankfurt,ST=Hessen,C=DE'

>>> from ftwpki.baselibs.core import get_subject_dict

>>> get_subject_dict(cert_obj) #doctest: +NORMALIZE_WHITESPACE
{'countryName': 'DE', 
 'stateOrProvinceName': 'Hessen', 
 'localityName': 'Frankfurt', 
 'organizationName': 'FTW Projekte', 
 'commonName': 'FTW Dev Root CA'}

Certificate Signing Request (CSR) laden

>>> from ftwpki.baselibs.core import load_csr_from_pem

>>> csr_obj = load_csr_from_pem(csr_path.read_bytes())
>>> csr_obj.subject.rfc4514_string()
'CN=node-01.internal,OU=,O=Fitzz TeXnik Welt,L=,ST=,C=DE'

<Name(C=DE,ST=,L=,O=Fitzz TeXnik Welt,OU=,CN=node-01.internal)>



>>> from ftwpki.baselibs.core import create_csr_name
>>> stl = ["dies ist", "ein Test"]
>>> create_csr_name(*stl)
'dies-ist_ein-Test.csr'

>>> from ftwpki.baselibs.core import cert_to_record

>>> cert_record = cert_to_record(cert_obj)
>>> cert_record # doctest: +ELLIPSIS +NORMALIZE_WHITESPACE
CertificateRecord(status='V', 
    expiry=datetime.datetime(...), 
    revocation_date='', 
    serial='...', 
    subject='CN=FTW Dev Root CA,O=FTW Projekte,L=Frankfurt,ST=Hessen,C=DE', 
    filename='unknown')

>>> from ftwpki.baselibs.core import revoke_record

>>> rev_record = revoke_record(cert_record, "corrupted")
>>> rev_record2 = revoke_record(cert_record)
>>> rev_record3 = revoke_record(cert_record, "keyCompromise")
>>> rev_record # doctest: +ELLIPSIS +NORMALIZE_WHITESPACE
CertificateRecord(status='R', 
    expiry=datetime.datetime(2036, 4, 4, 14, 20, 39, tzinfo=datetime.timezone.utc), 
    revocation_date='...,corrupted', 
    serial='5CE58D3B36B3C88D9F15772D10CC51A54203FEF0', 
    subject='CN=FTW Dev Root CA,O=FTW Projekte,L=Frankfurt,ST=Hessen,C=DE', 
    filename='unknown')


>>> from ftwpki.baselibs.core import create_crl

>>> crl=create_crl(revoked_records=[rev_record, rev_record2, rev_record3, cert_record],
...     ca_cert=cert_obj,
...     ca_key=private_key_obj)

>>> crl # doctest: +ELLIPSIS
<cryptography.hazmat.bindings._rust.x509.CertificateRevocationList object at ...>

#SECTION - Convert PEM to DER

>>> from ftwpki.baselibs.core import convert_pem_to_der

>>> der_data = convert_pem_to_der(priv_pem, True, passw)

>>> der_data.startswith(b'\x30')
True

>>> der_cert = convert_pem_to_der(cert_path.read_bytes(),)

>>> der_cert.startswith(b'\x30')
True

#!SECTION - Convert PEM to DER


#SECTION - teardown

>>> env.teardown()

#!SECTION - teardown
