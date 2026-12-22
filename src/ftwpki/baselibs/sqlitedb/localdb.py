# File: src/ftwpki/baselibs/sqlitedb/localdb.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
localdb
===============================


Modul localdb documentation
"""

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from sqlite3 import Connection, IntegrityError
from typing import Protocol, cast

from fitzzftw.couchdb_client.types_protocols import RequestOptions
from fitzzftw.rdbm_manager.db_sqlite import Database, DatabaseProtocol


class LocalDBProtocol(DatabaseProtocol, Protocol):
    """
    Protocol for the local SQLite database instance with certificate index helpers.
    """    
    def add_document(self, request_option: RequestOptions) -> tuple[bool, str]:
        """
        Insert a new document with an explicit ``_id`` into the SQLite database.

        Reads the insert SQL statement from ``insert-cert-index.sql``, validates
        that ``request_option["payload"]`` is a non-empty mapping containing an
        ``_id`` field, serializes the payload to JSON, and executes the statement
        using the provided connection.

        :param con: Open SQLite database connection managed by ``localDB.dbconnection``.
        :param request_option: Request dictionary containing the ``payload`` to insert.
        :returns: Tuple ``(has_error, message)`` where ``has_error`` is ``False``
            when the document was inserted and ``True`` with an error description
            otherwise.
        """
        ...
    create_database:Callable


def create_database(self, db_filename:str|Path) -> None:
    """
    Create a SQLite database and run the index table SQL script.

    :param db_filename: Path to the SQLite database file.
    """
    sql = self.sql_from_file("create-index-table.sql")
    with closing(sqlite3.connect(self.dbfile)) as con:
        con.execute(sql)                                    
    
def local_db_factory()  -> LocalDBProtocol:
    """
    Create and configure a ``Database`` instance with ``add_document``.

    :returns: Configured database instance typed as ``LocalDBProtocol``.
    """
    localDB = Database()

    @localDB.dbconnection
    def add_document(self, con:Connection, request_option: RequestOptions)->tuple[bool, str]:
        """
        Insert a new document with an explicit ``_id`` into the SQLite database.

        Reads the insert SQL statement from ``insert-cert-index.sql``, validates
        that ``request_option["payload"]`` is a non-empty mapping containing an
        ``_id`` field, serializes the payload to JSON, and executes the statement
        using the provided connection.

        :param con: Open SQLite database connection managed by ``localDB.dbconnection``.
        :param request_option: Request dictionary containing the ``payload`` to insert.
        :returns: Tuple ``(has_error, message)`` where ``has_error`` is ``False``
            when the document was inserted and ``True`` with an error description
            otherwise.
        """    
        sql =self.sql_from_file("insert-cert-index.sql")
        payload = request_option.get("payload")
        if not payload or isinstance(payload, list):
            return (True, "No payload or payload is list.")
        id = payload.get("_id")
        if not id:
            return (True, "No '_id' in payload.")
        payload_json = json.dumps(payload, ensure_ascii=False)
        try:
            cur = con.execute(sql, {"id": id,"payload_json":payload_json})
            row = cur.fetchone()
            if bool(row and row.get("_id") == id):
                return (False, "Document added.")
            return (True, f"Document {id} not added.") # Zeile 58

        except IntegrityError as exc:
            # Inspect the exact SQLite error message or code if needed.
            return (True, f"Failed to add document '{id}': {exc}")
    return cast(LocalDBProtocol,localDB)

localDB = local_db_factory()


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
    testfiles_dir = Path(__file__).parents[4] / "doc/source/devel"
    test_files = [
        "get_started_localdb.rst",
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
