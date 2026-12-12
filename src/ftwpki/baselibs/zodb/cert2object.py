# File: src/fitzzftw/zodblibstest/cert2object.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
cert2object
===============================

X.509 certificate parsing and object mapping utilities.

This module provides functions to parse cryptographic X.509 certificates and map them
into structured data entries and object representations for database storage.
"""

from pathlib import Path
from typing import cast

from cryptography import x509
from cryptography.x509.extensions import ExtensionNotFound
from cryptography.x509.oid import AuthorityInformationAccessOID as aia
from cryptography.x509.oid import ExtendedKeyUsageOID as eku

# from ftwpki.baselibs.core import get_subject_dict
from ftwpki.baselibs.core import get_subject_dict
from ftwpki.baselibs.zodb.certificates import (
    CertificateEntry,
    DistinguishedName,
    SanEntries,
)


def get_cert_type(
    basic: x509.BasicConstraints, usage: x509.KeyUsage, extusage: x509.ExtendedKeyUsage | None
) -> str:
    """
    Determines the certificate type based on its constraints, usage, and extended key usage.

    :param basic: The basic constraints extension of the certificate.
    :param usage: The key usage extension of the certificate.
    :param extusage: The extended key usage extension of the certificate, if present.
    :returns: The string classification of the certificate type.
    """
    ret = "Server"
    if (
        basic.ca
        and extusage is None
        and usage.crl_sign
        and usage.key_cert_sign
        and not usage.data_encipherment
    ):
        if basic.path_length is None:
            return "CAroot"
        else:
            return "Intermediate"
    ext: x509.ExtendedKeyUsage = cast(x509.ExtendedKeyUsage, extusage)
    if eku.CLIENT_AUTH in ext and eku.EMAIL_PROTECTION in ext and eku.CODE_SIGNING in ext:
        return "User"
    if eku.CLIENT_AUTH in ext and eku.SERVER_AUTH in ext and eku.CODE_SIGNING not in ext:
        return "ClientServer"

    if eku.CLIENT_AUTH in ext:
        return "Client"

    return ret


def map_x509_cert_to_certificate_entry(cert: x509.Certificate) -> CertificateEntry:
    """
    Maps an x509 certificate instance to a structured certificate entry container.

    :param cert: The cryptography x509 certificate to map.
    :returns: The populated certificate entry representation.
    """
    # Geting DN entries from cert
    # Mapping-Table from cryptography-OID-Namen to Dataclass-Attributes
    mapping = {
        "countryName": "country_name",
        "commonName": "common_name",
        "emailAddress": "email",
        "localityName": "locality_name",
        "organizationName": "organization_name",
        "organizationalUnitName": "organizational_unit_name",
        "stateOrProvinceName": "state_or_province_name",
    }

    extracted = {
        mapping[key]: value for key, value in get_subject_dict(cert).items() if key in mapping
    }
    dn = DistinguishedName(None, **extracted)

    # Geting SAN entries from cert
    san = SanEntries(None)
    try:  # SAN is optional; if missing, san remains empty.
        ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
        # print(f"{ext=}", file=sys.stderr)
        san_extension = ext.value
        # print(f"{san_extension=}", file=sys.stderr)
        san.dns_names.extend(san_extension.get_values_for_type(x509.DNSName))
        san.emails.extend(san_extension.get_values_for_type(x509.RFC822Name))
        san.ip_addresses.extend(
            [str(ip) for ip in san_extension.get_values_for_type(x509.IPAddress)]
        )
        san.uris.extend(
            [str(uri) for uri in san_extension.get_values_for_type(x509.UniformResourceIdentifier)]
        )
    except ExtensionNotFound:
        pass

    # print(f"{san=}", file=sys.stderr)
    try:  # extusage is not necessary but then it has to be 'None'.
        extusage: x509.ExtendedKeyUsage | None = cert.extensions.get_extension_for_class(
            x509.ExtendedKeyUsage
        ).value
    except ExtensionNotFound:
        extusage = None
    usage: x509.KeyUsage = cert.extensions.get_extension_for_class(x509.KeyUsage).value
    basic: x509.BasicConstraints = cert.extensions.get_extension_for_class(
        x509.BasicConstraints
    ).value  # noqa: E501

    cd_input = {
        "serial_number": cert.serial_number,
        "cert_type": get_cert_type(basic=basic, usage=usage, extusage=extusage),
        "status": "V",
        "not_before": cert.not_valid_before_utc,
        "not_after": cert.not_valid_after_utc,
        "subject": dn,
        "san": san,
        "parent": None,
    }
    # print(f"{cd_input['san']=}", file=sys.stderr)
    cd:CertificateEntry = CertificateEntry(**cd_input)
    cd.path_length = basic.path_length
    try:
        aia_ext = cert.extensions.get_extension_for_class(x509.AuthorityInformationAccess)
        for access_description in aia_ext.value:
            # AccessDescriptionOID.CA_ISSUERS oder OCSP prüfen
            if access_description.access_method == aia.OCSP:
                cd.ocsp_uris.append(access_description.access_location.value)
    except x509.ExtensionNotFound:
        pass

    try:
        crl_ext = cert.extensions.get_extension_for_class(x509.CRLDistributionPoints)
        for distribution_point in crl_ext.value:
            if distribution_point.full_name:
                for general_name in distribution_point.full_name:
                    # Meistens sind das URIs (UniformResourceIdentifier)
                    if isinstance(general_name, x509.UniformResourceIdentifier):
                        cd.crl_uris.append(general_name.value)
    except x509.ExtensionNotFound:
        pass
    # print(f"{cd.san=}", file=sys.stderr)
    return cd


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
        "get_started_cert2object.rst",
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
        print(f"\nDocTests passed without errors, {test_sum} tests.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
