# File: src/ftwpki/baselibs/zodb/export2sqlite.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
export2sqlite
===============================

Export certificate collections to SQLite databases.

This module provides functionality to export persistent certificate collections
from the ZODB storage into an SQLite database table for relational queries.

"""

import json
import sqlite3
from dataclasses import fields, is_dataclass
from datetime import datetime
from pathlib import Path

from ftwpki.baselibs.zodb.certificates import CertificateCollection, CertificateEntry


class FtwDataclassJSONEncoder(json.JSONEncoder):
    """
    Zentraler JSON-Encoder für das Projekt, um Dataclasses
    (wie SanEntries und andere) sauber und ohne asdict()-Magie zu serialisieren.
    """

    def default(self, o):
        if is_dataclass(o):
            return {field.name: getattr(o, field.name) for field in fields(o)}
        if isinstance(o, datetime):
            return o.isoformat()

def export_collection_to_sqlite(collection: CertificateCollection, db_path: str | Path) -> None:
    """
    Exports certificates from a certificate collection into an SQLite table.

    :param collection: The certificate collection to export.
    :param db_path: The target path for the SQLite database file.
    :raises sqlite3.Error: If a database error occurs during creation or insertion.
    """
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE certificates(
            serial_number TEXT PRIMARY KEY,
            cert_type TEXT,
            ca TEXT,
            status TEXT,
            not_before TEXT,
            not_after TEXT,
            subject TEXT,
            san TEXT,
            ocsp_uris TEXT,
            crl_uris TEXT,
            path_length INTEGER,
            revocation_date TEXT,
            revocation_reason TEXT
        )
        """
    )

    for item in collection._tree.values():
        pl:CertificateEntry = item._payload
        ca = item.ca
        subject_json = json.dumps(pl.subject, cls=FtwDataclassJSONEncoder)
        san_json = json.dumps(pl.san, cls=FtwDataclassJSONEncoder)
        ocsp_json = json.dumps({"ocsp_uris":pl.ocsp_uris })
        crl_json = json.dumps({"crl_uris": pl.crl_uris})

        cursor.execute(
            """
            INSERT INTO certificates (
                serial_number, cert_type, ca, status, not_before, not_after,
                subject, san, ocsp_uris, crl_uris,
                path_length, revocation_date, revocation_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(pl.serial_number),
                pl.cert_type,
                ca,
                pl.status,
                str(pl.not_before) if pl.not_before else None,
                str(pl.not_after) if pl.not_after else None,
                subject_json,
                san_json,
                ocsp_json,
                crl_json,
                pl.path_length,
                pl.revocation_date,
                pl.revocation_reason,
            ),
        )

    conn.commit()
    conn.close()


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
        # "export2sqlite.rst",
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
