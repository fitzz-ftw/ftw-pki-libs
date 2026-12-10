# certdb.py
## Testfile: get_started_certificates_zodb.rst

  <!-- - 76 Init mit storage=None
  - 78->80 init mit storage= Path()
  - 80->83 init Datei existiert schon
  - 93->98 init Root hat schon certificates -->
<!-- - 110->114 open: es existiert schon eine connection -->
  <!-- - 157-184 zodb-Datei wird von Intermed erstellt -->
- 170 serial_str in self.root.certificates
<!-- - 219 Transaction wird angebrochen -->
<!-- - 228 contexmanager wird benutzt -->
<!-- - 238-243 siehe 228 -->
<!-- - 238-239 Fehler in contextmanager. -->

# cert2object.py
## Testfile: get_started_cert2object.rst

<!-- - 50-53 Type CARoot und Intermediate -->
<!-- - 57-63 Type ClientServer und Client -->
<!-- - 58 Type ClientServer -->
<!-- - 95-102 SAN-Entries -->
<!-- - 113-114 Keine ExtendedKeyUsage  -->
<!-- - 139-140 Kein AuthorityInformationAccess -->
- 145->144 Distribution_point.full_name falsy 
- 148->146 general_name nicht Type UniformResourceIdentifier
<!-- - 150-151 Kein CRLDistributionPoints -->


# certificates.py
## Testfile: 
- get_started_certificates_dn.rst
- get_started_certificates_san.rst
- get_started_certificates_cert.rst
- get_started_certificates_zodb.rst


### CertificatePersistent
- 208 init: CA ist Certificate
- 264 CA setzen Certificate
- 390-402 find_by_index benutzen
- 415-426 find_in_range benutzen

# zodb.crl.py
## Testfile: 

- 16-122 Ungetestetes Modul

# zodb.cert_crl.py
## Testfile:

- 16-124 Ungetestetes Modul


