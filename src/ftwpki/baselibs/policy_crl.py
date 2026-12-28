# File: src/ftwpki/baselibs/policy_crl.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
policy_crl
===============================


Modul policy_crl documentation
"""

from pathlib import Path

from cryptography import x509

from ftwpki.baselibs.policies import BasePolicy


class CrlSignPolicy(BasePolicy):
    """Policy for crlSign Certificates."""

    def __init__(self, **kwargs) -> None:
        """
        Initialize the crlSign policy.

        Sets up BasicConstraints (CA:False),
        ExtendedKeyUsage (crl Signing).
        """
        super().__init__(**kwargs)
        self._basic_constraints = x509.BasicConstraints(ca=False, path_length=None)
        self._key_usage = x509.KeyUsage(
            digital_signature=False,    #True, # for compatibility with some clients if needed, 
                                        # not RFC 5280 conform
            content_commitment=False,
            key_encipherment=False,
            data_encipherment=False,
            key_agreement=False,
            key_cert_sign=False,
            crl_sign=True,
            encipher_only=False,
            decipher_only=False,
        )

    def get_extensions(self, **kwargs) -> list[tuple[x509.ExtensionType, bool]]:
        """
        Build X.509 extensions for an crl signing certificate **(ro)**.


        :param kwargs: Keyword arguments ar not used.
        :raises Exception: If the extension assembly fails.
        :returns: A list of tuples containing the extension objects and their criticality.
        """
        extensions = [
            (self._basic_constraints, True),
            (self._key_usage, True),
        ]

        return extensions

# Hier den Code einfügen

if __name__ == "__main__": # pragma: no cover
    from doctest import FAIL_FAST, testfile
    
    be_verbose = False
    be_verbose = True
    option_flags = 0
    option_flags = FAIL_FAST
    test_sum = 0
    test_failed = 0
    passed_files = 0
    # Pfad zu den dokumentierenden Tests
    testfiles_dir = Path(__file__).parents[3] / "doc/source/devel"
    test_files = [
        "policy_crl.rst",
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
                print(f"\nKeep going! You already passed {passed_files} files "
                  f"with {test_sum} tests before this hit.")                
                break  # Stop on first failure if FAIL_FAST is set
            passed_files += 1
        else:
            print(f"⚠️ Warning: Test file {test_file.name} not found.")
    if test_failed == 0:
        print(f"\nDocTests passed without errors, {test_sum} tests.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
