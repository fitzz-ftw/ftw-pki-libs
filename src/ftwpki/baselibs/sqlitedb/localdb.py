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
from datetime import datetime, timezone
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

    create_database:Callable[[Database, str|Path], None]
    """
    Initialize the SQLite database file, index table, and certificate views.

    :param self: Target database instance.
    :param db_filename: Path to the SQLite database file.
    :return: None.
    """

    def revoke_certifikate(
        self: Database, con: Connection, request_options: RequestOptions
    ) -> tuple[bool, str | dict]:
        """
        Mark a certificate as revoked in the local SQLite database.

        Reads the SQL statement from ``revoke-certificate.sql`` and extracts
        ``id``, ``now_date``, and ``revoke_reason`` from ``request_options``.
        Missing timestamps default to the current UTC ISO-8601 time, and missing
        reasons default to ``"unknown"``. Executes the query inside the managed
        database connection and checks the returned row for ``_id`` and
        ``state == 'R'``.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :param request_options: Request mapping containing query parameters for
            the revocation operation.
        :returns: Tuple of ``(err_flag, payload)`` following an Erlang/Go-style
            error flag convention, where ``err_flag`` is ``False`` with the
            updated row dictionary on success, or ``True`` with a status or
            error message on failure.
        """
        ...

    def valid_certificates(
        self: Database, con: Connection, request_options: RequestOptions
    ) -> tuple[bool, str | list]:
        """
        Return all valid certificates issued by a specific CA.

        Loads ``select-valid-certificate-by-CA.sql`` and reads ``ca_hash20``
        from ``request_options``. Executes the query on the managed SQLite
        connection and returns all matching rows.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :param request_options: Request mapping containing query parameters for
            filtering certificates by CA hash.
        :returns: Tuple of ``(err_flag, payload)`` using the error-flag
            convention, where ``err_flag`` is ``False`` with the list of
            matching rows on success, or ``True`` with an error message on
            failure.
        """
        ...

    def get_crl_entries(
        self: Database, con: Connection, request_options: RequestOptions
    ) -> tuple[bool, str | list]:
        """
        Return revoked certificates for a CRL by CA hash.

        Loads ``select-revoke-certs.sql`` and reads ``ca_hash20`` from
        ``request_options``. Executes the query on the managed SQLite
        connection and returns all matching rows.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :param request_options: Request mapping containing query parameters for
            filtering revoked certificates by CA hash.
        :returns: Tuple of ``(err_flag, payload)`` using the error-flag
            convention, where ``err_flag`` is ``False`` with the list of
            matching rows on success, or ``True`` with an error message on
            failure.
        """
        ...


def create_database(self:Database, db_filename:str|Path) -> None:
    """
    Create a SQLite database and initialize its index table and views.

    Loads the SQL scripts for the certificate index table and the valid/invalid
    certificate views, then executes them against the configured SQLite
    database file.

    :param db_filename: Path to the SQLite database file.
    """
    index_table = self.sql_from_file("create-index-table.sql")
    valid_view = self.sql_from_file("create-valid-certs-view.sql")
    in_valid_view = self.sql_from_file("create-not-valid-certs-view.sql")
    with closing(sqlite3.connect(self.dbfile if self.dbfile else db_filename)) as con:
        con.execute(index_table)
        con.execute(valid_view)
        con.execute(in_valid_view)

    
def local_db_factory()  -> LocalDBProtocol:
    """
    Create and configure a ``Database`` instance with ``add_document``.

    :returns: Configured database instance typed as ``LocalDBProtocol``.
    """
    localDB:Database = Database()

    @localDB.dbconnection
    def add_document(self:Database, 
                     con:Connection, 
                     request_option: RequestOptions)->tuple[bool, str]:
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
    
    @localDB.dbconnection
    def revoke_certifikate(
        self: Database, con: Connection, request_options: RequestOptions
    ) -> tuple[bool, str|dict]:
        """
        Mark a certificate as revoked in the local SQLite database.

        Reads the SQL statement from ``revoke-certificate.sql`` and extracts
        ``id``, ``now_date``, and ``revoke_reason`` from ``request_options``.
        Missing timestamps default to the current UTC ISO-8601 time, and missing
        reasons default to ``"unknown"``. Executes the query inside the managed
        database connection and checks the returned row for ``_id`` and
        ``state == 'R'``.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :param request_options: Request mapping containing query parameters for
            the revocation operation.
        :returns: Tuple of ``(err_flag, payload)`` following an Erlang/Go-style
            error flag convention, where ``err_flag`` is ``False`` with the
            updated row dictionary on success, or ``True`` with a status or
            error message on failure.
        """
        sql = self.sql_from_file("revoke-certificate.sql")
        id, now_date, revoke_reason = None, None, None
        for item in request_options.get("query", []):
            match item["param"]:
                case "id":
                    id = item["value"]
                case "now_date":
                    now_date = item["value"]
                case "revoke_reason":
                    revoke_reason = item["value"]
        now_date = now_date if now_date is not None else datetime.now(timezone.utc).isoformat()
        revoke_reason = revoke_reason if revoke_reason is not None else "unknown"
        try:
            if id is None:
                raise ValueError("ID is 'None'.")        
            cur = con.execute(sql, {"id": id, "now_date": now_date, "revoke_reason": revoke_reason})
            ret = cur.fetchone()
            if ret and ret["_id"] == id and ret["status"] == 'R':
                return (False,ret)
            else:
                return (True, "Certifikate not revoked.")
        except Exception as err:
            return (True, f"Following error occures: {err}")

    @localDB.dbconnection
    def valid_certificates(self:Database, 
                           con:Connection, 
                           request_options:RequestOptions)-> tuple[bool,str|list]:
        """
        Return all valid certificates issued by a specific CA.

        Loads ``select-valid-certificate-by-CA.sql`` and reads ``ca_hash20``
        from ``request_options``. Executes the query on the managed SQLite
        connection and returns all matching rows.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :param request_options: Request mapping containing query parameters for
            filtering certificates by CA hash.
        :returns: Tuple of ``(err_flag, payload)`` using the error-flag
            convention, where ``err_flag`` is ``False`` with the list of
            matching rows on success, or ``True`` with an error message on
            failure.
        """
        sql = self.sql_from_file("select-valid-certificate-by-CA.sql")
        ca_hash20 = None
        for item in request_options.get("query", []):
            match item["param"]:
                case "ca_hash20":
                    ca_hash20 = item["value"]
                    break
        try:
            if ca_hash20 is None:
                raise ValueError("CA hash is 'None'")
            cur = con.execute(sql, {"ca_hash20":ca_hash20})
            ret = cur.fetchall()
            return (False, ret)
        except Exception as err:
            return (True, f"Following error occures: {err}")

    @localDB.dbconnection
    def update_expired(self:Database, 
                       con:Connection,
                       )->tuple[bool,str|dict]:
        """
        Mark expired certificates as ``'E'`` in the local SQLite database.

        Loads ``update-expired.sql`` and executes it on the managed SQLite
        connection. Records the number of affected rows from ``cursor.rowcount``
        and returns it in a dictionary on success.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :returns: Tuple of ``(err_flag, payload)`` using the error-flag
            convention, where ``err_flag`` is ``False`` with ``{"changed": ret}``
            on success, or ``True`` with an error message on failure.
        """
        sql = self.sql_from_file("update-expired.sql")
        try:
            cur=con.execute(sql)
            ret = cur.rowcount
            return (False, {"changed":ret})
        except Exception as err:
            return (True, f"Following error occures: {err}")

    @localDB.dbconnection
    def get_crl_entries(self:Database, 
                        con:Connection, 
                        request_options:RequestOptions)->tuple[bool, str|list]:
        """
        Return revoked certificates for a CRL by CA hash.

        Loads ``select-revoke-certs.sql`` and reads ``ca_hash20`` from
        ``request_options``. Executes the query on the managed SQLite
        connection and returns all matching rows.

        :param con: Active SQLite connection injected by ``dbconnection``.
        :param request_options: Request mapping containing query parameters for
            filtering revoked certificates by CA hash.
        :returns: Tuple of ``(err_flag, payload)`` using the error-flag
            convention, where ``err_flag`` is ``False`` with the list of
            matching rows on success, or ``True`` with an error message on
            failure.
        """
        sql = self.sql_from_file("select-revoke-certs.sql")
        ca_hash20 = None
        for item in request_options.get("query", []):
            match item["param"]:
                case "ca_hash20":
                    ca_hash20 = item["value"]
                    break
        try:
            if ca_hash20 is None:
                raise ValueError("CA hash is 'None'")
            cur = con.execute(sql, {"ca_hash20": ca_hash20})
            ret = cur.fetchall()
            return (False, ret)
        except Exception as err:
            return (True, f"Following error occures: {err}")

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
        # "get_started_localdb.rst", 
        "get_started_localdb_queries.rst",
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
