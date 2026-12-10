# File: src/ftwpki/baselibs/zodb/certdb.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
certdb
===============================

ZODB certificate database management and transaction control.

This module provides classes and protocols for managing ZODB connections, storage configurations,
transactions, and certificate persistence operations.
"""

import sys
from pathlib import Path
from typing import Any, Protocol, Self

import transaction
import ZODB
from BTrees._OOBTree import OOBTree as BTree
from cryptography import x509

from ftwpki.baselibs.zodb.cert2object import map_x509_cert_to_certificate_entry
from ftwpki.baselibs.zodb.certificates import (
    CertificateCatalogue,
    CertificateCollection,
    CertificatePersistent,
)

try:
    from ZEO.ClientStorage import ClientStorage  # type: ignore

    ZEO_AVAILABLE = True # pragma: no cover ZEO is for future use
except ImportError:
    ZEO_AVAILABLE = False

_EDICT = {}
_ESTR = ""
_ETUPEL = tuple()
_ETUPEL_s_i: tuple[str, int] = ("", 0)


class ZODBConnection(Protocol):
    """Protocol defining the required interface for ZODB connections."""

    def root(self) -> Any:
        """Returns the root object of the database connection **(ro)**."""

    def close(self) -> None:
        """Closes the database connection."""


class ZODBManager:
    """
    Manages ZODB storage, connections, transactions, and entry creation in a single class.

    This class also acts as a context manager to handle connection lifecycles and transactions
    automatically.
    """

    def __init__(self, storage: tuple[str, int] | Path | str) -> None:
        """
        Initializes the ZODB manager with the specified storage backend.

        :param storage: The ZEO address tuple, file path, or string path for the storage.
        """
        if isinstance(storage, tuple):  # pragma: no cover ZEO is for future use
            zeo_address: tuple[str, int] = storage
            if not ZEO_AVAILABLE:
                raise ImportError("ZEO package is not installed.")
            host, port = zeo_address
            self._storage = ClientStorage((host, port))
        else:
            if storage is None:
                self._storage = storage
            else:
                if isinstance(storage, str):
                    storage = Path(storage)
                if not storage.is_file():
                    storage.parent.mkdir(parents=True, exist_ok=True)
                # self._storage = FileStorage(str(storage))
                self._storage = str(storage)

        self._ctx: bool = False
        self._catalogue_name = "main"
        self._db: ZODB.DB = ZODB.DB(self._storage)

        self._connection: ZODBConnection = self._db.open()
        # self._connection: ZODBConnection = ZODB.connection(self._storage)
        root = self._connection.root()
        # print(f"\t Before commit: {root!r}: {not hasattr(root, 'certificates')=}", file=sys.stderr)  # noqa: E501
        if not hasattr(root, "certificates"):
            root.certificates = CertificateCollection(btree=BTree())
            root.certificates.add_catalogue(
                CertificateCatalogue(collection=root.certificates, name=self._catalogue_name)
            )
        self.commit()
        # print(f"\t After commit: {repr(root)}: {not hasattr(root, 'certificates')=}", file=sys.stderr)  # noqa: E501
        self._connection.close()
        self._db.close()
        self._connection = None  # type: ignore

    def open(self) -> Self:
        """
        Opens the storage and connection, returning self for context manager usage.

        :returns: The active ZODB manager instance.
        """
        if not self._connection:
            self._db: ZODB.DB = ZODB.DB(self._storage)
            self._connection = self._db.open()
            # self._connection = ZODB.connection(self._storage)
        return self

    def close(self) -> None:
        """Closes the database connection and storage cleanly."""
        if self._connection:
            self._connection.close()
            self._connection = None  # type: ignore
        self._db.close() if self._db else ...

    @property
    def root(self) -> Any:
        """
        The database root object, opening the connection on demand **(ro)**.

        :raises RuntimeError: If no database connection is open.
        :returns: The database root container.
        """
        if not self._connection:
            raise RuntimeError("No database connection open!")
        return self._connection.root()

    @property
    def certificates(self) -> CertificateCollection:
        """
        The certificate collection container stored in the database **(ro)**.

        :returns: The certificate collection instance.
        """
        return self.root.certificates

    def ensure_cert_with_chain(
        self, cert: x509.Certificate, fullchain: list[x509.Certificate]
    ) -> None:
        """
        Ensures that a certificate and its complete chain are stored in the database.

        :param cert: The target certificate to ensure.
        :param fullchain: The list of certificates representing the full trust chain.
        """
        # 1. Prüfen, ob das Hauptzertifikat schon in der ZODB ist
        # print("\tStart ensure", file=sys.stderr)
        # print(f"\t\t\t{cert.serial_number in self.root.certificates=}", file=sys.stderr)
        if cert.serial_number in self.root.certificates:
            # print("\t\t\t\t <-return\n", file=sys.stderr)
            return  # Schon da, nichts zu tun

        # 2. Schleife über die fullchain mit Existenzprüfung und korrektem CA-Fallback
        for i, cert_item in enumerate(fullchain):
            # print(f"\t\t{i}. Zertifikat", file=sys.stderr)
            serial_str = cert_item.serial_number

            # print(f"\t\tSnr: {serial_str}", file=sys.stderr)

            # Prüfen, ob dieses Zertifikat aus der Kette schon existiert

            if serial_str in self.root.certificates:
                continue

            # for t in self.root.certificates._tree.keys():
            # print(f"\t\tKey: {t}", file=sys.stderr)

            # Versuchen, den Nachfolger als CA-Referenz zu ermitteln;
            # am Ende der Kette ist es das Root-Zertifikat (sich selbst)
            try:
                ca_snr = str(fullchain[i + 1].serial_number)
            except IndexError:
                ca_snr = str(serial_str)

            # print(f"\t\tAdding {i}. Zertifikat", file=sys.stderr)
            self.add_certificate(cert=cert_item, ca_cert_or_snr=ca_snr)
        # print("\tEnd ensure", file=sys.stderr)

    def add_certificate(
        self, cert: x509.Certificate, ca_cert_or_snr: CertificatePersistent | str
    ) -> None:
        """
        Convenience method using cert2object to map and store a certificate in the ZODB root.

        :param cert: The cryptography x509 certificate to add.
        :param ca_cert_or_snr: The certificate authority instance or its serial number string.
        """
        # """Convenience method using cert2object to map and store a certificate in the ZODB root."""  # noqa: E501
        # 1. Nutzung deiner Funktion aus cert2object.py
        cert_entry = map_x509_cert_to_certificate_entry(cert)

        # 2. Erstellen der Persistent-Klasse (gemäß certificates.py)
        # Hinweis: Katalog-/Index-Manager müsste hier je nach Setup übergeben oder verwaltet werden

        cert_persistent = CertificatePersistent(
            index_manager=self.root.certificates.get_catalogue(self._catalogue_name),
            load=cert_entry,
            CA=ca_cert_or_snr,
        )

        

        self.root.certificates.add(cert_persistent)

    def commit(self) -> None:
        """Commits the current transaction."""
        transaction.commit()

    def abort(self) -> None:
        """Aborts the current transaction."""
        transaction.abort()

    def __enter__(self) -> Self:
        """
        Enters the runtime context for the ZODB manager.

        :returns: The active ZODB manager instance.
        """
        # self.open()
        return self.open()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        Exits the runtime context for the ZODB manager and finalizes transactions.

        :param exc_type: The exception type, if an exception occurred.
        :param exc_val: The exception instance, if an exception occurred.
        :param exc_tb: The traceback object, if an exception occurred.
        """
        if exc_type is not None:
            print("ZODBMANAGER: Fehler", file=sys.stderr)
            self.abort()
        else:
            self.commit()
        self.close()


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
        # "certdb.rst",
        "get_started_certificates_zodb.rst"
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
