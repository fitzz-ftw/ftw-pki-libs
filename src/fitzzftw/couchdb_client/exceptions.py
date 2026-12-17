# File: src/fitzzftw/couchdb_client/exceptions.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
exceptions
===============================

Custom exception classes for the CouchDB client.

Defines base and specific error types for authentication, connection,
and HTTP response failures when talking to CouchDB.
"""

from pathlib import Path
from typing import Any


class CouchDBError(Exception):
    """
    Base exception class representing general CouchDB client errors.
    """

    pass

class CouchDBAuthError(CouchDBError):
    """
    Represents an authentication error due to missing, invalid, or failed credentials.
    """

    pass

class CouchDBConnectionError(CouchDBError):
    """
    Represents a connection failure when communicating with the CouchDB instance.
    """
    pass

class CouchDBResponseError(CouchDBError):
    """
    Represents a server response error when an HTTP error status code (>= 400) is returned.
    """
    
    def __init__(
        self, 
        message: str, 
        messages: dict[str, Any], 
        db: str | None = None, 
        server_url: str | None = None
    ) -> None:
        """
        Initializes a CouchDBResponseError instance.

        :param message: Human-readable error description message.
        :param messages: Dictionary containing detailed response or error messages.
        :param db: Optional name of the database associated with the error.
        :param server_url: Optional server URL associated with the error.
        """
        super().__init__(message)
        self.messages = messages
        self.db = db
        self.server_url = server_url        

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
        "exceptions.rst",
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
