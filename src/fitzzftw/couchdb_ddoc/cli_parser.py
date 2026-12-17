# File: src/fitzzftw/couchdb_ddoc/cli_parser.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
cli_parser
===============================


Modul cli_parser documentation
"""

import base64
import json
from argparse import ArgumentParser
from collections.abc import Callable
from pathlib import Path
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fitzzftw.couchdb_ddoc.couchdb_bundler import CouchDBBundler


class ToFileProtocol(Protocol):
    """
    Protocol for objects that write output to a file using a template and directory.
    """

    template: Path
    """
    Path to the template file used to render the output.
    """

    outdir: Path
    """
    Target directory where the generated file is written.
    """


def to_file_parser() -> ArgumentParser:
    """
    Creates and returns an argument parser configured for file-based template operations.

    :returns: Configured ArgumentParser instance.
    """
    parser = ArgumentParser()
    parser.add_argument("-t", "--template",
                        dest="template",
                        type=Path,
                        required=True,
                        help="File with the design documents template.")
    parser.add_argument("-o", "--outdir",
                        dest="outdir",
                        type=Path,
                        help="Directory for the Outfiles.",
                        default=".",
    )
    return parser


def to_server_parser() -> ArgumentParser:
    """
    Creates and returns an argument parser configured for server-based operations with 
    connection options.

    :returns: Configured ArgumentParser instance.
    """
    parser = to_file_parser()
    parser.add_argument("host", 
                        dest="host",
                        default="127.0.0.1", 
                        help="The CouchDB server. (Defaults: %(default)s)")
    parser.add_argument("-p", "--port", 
                        dest="port", 
                        default=5984, 
                        type=int,
                        help="The port of the CouchDB server. (Defaults: %(default)s)",
                        )
    parser.add_argument("-u", "--user", 
                        dest="user", 
                        required=True,
                        help="The user used for upload.")
    parser.add_argument("-w", "--password", 
                        dest="password", 
                        required=True,
                        help="The password for the user")
    parser.add_argument("-d", "--db", "--database",
                        dest="database",
                        help="The name of the database.",
                        required=True
                        )
    return parser

def sync_design_documents(
    bundle:Callable[[Path],CouchDBBundler],
    template: Path, 
    base_url: str, 
    auth: tuple[str, str] | tuple[()] = ()
) -> None:
    """Sync a bundled design document with CouchDB based on its version number.

    :param bundle: Callable that builds a ``CouchDBBundler`` instance from ``template``.
    :param template: Path to the source template file.
    :param base_url: Base URL of the target CouchDB database.
    :param auth: Tuple with username and password for Basic Auth, or an empty tuple.
    :raises ValueError: If ``auth`` does not contain a username and password pair.
    :raises Exception: If HTTP or network errors occur while reading or writing to CouchDB.
    :returns: ``None``.
    """
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
    }

    if len(auth) == 2:
        user, password = auth
        credentials = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("utf-8")
        headers["Authorization"] = f"Basic {credentials}"

    else:
        raise ValueError("Authentication credentials are required for syncing design documents.")

    ddoc = bundle(template)

    doc_url = f"{base_url}/{ddoc.document_name}"
    rev = None
    remote_version = 0

    # Check existing document in CouchDB
    try:
        req = Request(doc_url, headers=headers, method="GET")
        with urlopen(req) as response:
            doc_data = json.loads(response.read().decode("utf-8"))
            rev = doc_data.get("_rev")
            remote_version = int(doc_data.get("version", 0))
    except HTTPError as e:
        if e.code != 404:
            raise Exception(
                f"Sync ddoc: Error fetching {ddoc.document_name}: {e.code} - {e.reason}"
            )
    except URLError as e:
        raise Exception(f"Sync ddoc: Network error connecting to CouchDB: {e.reason}")

    if ddoc.version <= remote_version:
        print(f"Sync ddoc: Skipping {template}: Local version ({ddoc.version}) is up-to-date.")
    else:
        if rev:
            payload = json.loads(ddoc.sourcecode)
            payload["_rev"] = rev
            data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            # data = json.dumps(payload)
        else:
            data = ddoc.sourcecode.encode("utf-8")

        # Upload / Update document using admin auth
        try:
            # data = json.dumps(payload).encode("utf-8")
            req = Request(doc_url, data=data, headers=headers, method="PUT")
            with urlopen(req) as response:
                doc_data = json.loads(response.read().decode("utf-8"))

            # self._send_request_with_retry(req)
            action = "Updated" if rev else "Created"
            print(
                f"Sync ddoc: Successfully {action} {ddoc.document_name} to version {ddoc.version}."
            )
        except HTTPError as e:
            raise Exception(
                f"Sync ddoc: Failed to sync {template}: {e.code} - {e.read().decode('utf-8')}"
            )
        except URLError as e:
            raise Exception(f"Sync ddoc: Network error during sync: {e.reason}")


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
        "cli_parser.rst",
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
