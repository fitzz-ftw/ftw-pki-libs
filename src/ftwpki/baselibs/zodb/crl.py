# File: src/ftwpki/baselibs/zodb/crl.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
crl
===============================

Certificate Revocation List (CRL) storage and management.

This module provides persistence storage management for CRLs grouped by issuer path
using ZODB-compatible trees.

"""

from pathlib import Path
from typing import Optional

from BTrees._OOBTree import OOBTree
from BTrees._QOBTree import QOBTree
from persistent import Persistent

from ftwpki.baselibs.cert_data import CertificateRevocationListBase


class CRLStorageManager(Persistent):
    """
    ZODB root container for managing CRLs grouped by issuer URL path,
    using an OOBTree for O(log N) access via crl_number.

    :ivar OOBTree _crl_store: Dictionary-like structure storing inner BTrees
        mapped by issuer URL path.
    """

    def __init__(self) -> None:
        """Initializes the CRL storage manager with an empty OOBTree store."""
        super().__init__()
        # Key: issuer URL path (str),
        # Value: OOBTree (Key: crl_number [int],
        # Value: CertificateRevocationListBase)
        self._crl_store: OOBTree = OOBTree()

    def add_crl(self, issuer_path: str, crl_container: CertificateRevocationListBase) -> None:
        """
        Adds a new CRL container under the given issuer path, sorted by crl_number.

        :param issuer_path: The URL path identifying the CRL issuer.
        :param crl_container: The certificate revocation list container to add.
        """
        if issuer_path not in self._crl_store:
            self._crl_store[issuer_path] = QOBTree()

        # Insert into the inner BTree (Key: crl_number)
        self._crl_store[issuer_path][crl_container.crl_number] = crl_container

    def get_crl(self, issuer_path: str, crl_number: int) -> Optional[CertificateRevocationListBase]:
        """
        Retrieves a specific CRL by issuer path and crl_number.

        :param issuer_path: The URL path identifying the CRL issuer.
        :param crl_number: The sequential number of the target CRL.
        :returns: The certificate revocation list container if found, otherwise None.
        """
        issuer_tree = self._crl_store.get(issuer_path)
        if issuer_tree:
            return issuer_tree.get(crl_number)
        return None

    def get_latest_crl(self, issuer_path: str) -> Optional[CertificateRevocationListBase]:
        """
        Retrieves the most recent (highest number) CRL for a given issuer path instantly.

        :param issuer_path: The URL path identifying the CRL issuer.
        :returns: The latest certificate revocation list container if available, otherwise None.
        """
        issuer_tree = self._crl_store.get(issuer_path)
        if issuer_tree and len(issuer_tree) > 0:
            latest_number = issuer_tree.maxKey()
            return issuer_tree[latest_number]
        return None

    def get_next_crl_number(self, issuer_path: str) -> int:
        """
        Determines the next CRL number based on the current maximum plus one.
        
        Starts at 1 if no CRL exists for this issuer yet.

        :param issuer_path: The URL path identifying the CRL issuer.
        :returns: The next sequential CRL number.
        """
        issuer_tree = self._crl_store.get(issuer_path)
        if issuer_tree and len(issuer_tree) > 0:
            return issuer_tree.maxKey() + 1
        return 1

    def __repr__(self) -> str:
        """
        Returns the string representation of the CRLStorageManager instance.

        :returns: The string representation containing class name and issuer paths count.
        """
        return f"{self.__class__.__name__}(issuers_count={len(self._crl_store)})"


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
    testfiles_dir = Path(__file__).parents[3] / "doc/source/devel"
    test_files = [
        "get_started_crl.rst",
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
