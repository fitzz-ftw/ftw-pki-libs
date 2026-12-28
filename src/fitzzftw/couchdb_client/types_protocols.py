# File: src/fitzzftw/couchdb_client/types_protocols.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
types_protocols
===============================


Modul types_protocols documentation
"""

from collections import namedtuple
from collections.abc import Callable
from pathlib import Path
from typing import Any, NotRequired, Protocol, TypedDict

#SECTION - Namedtuple
DBErrorResponse = namedtuple("DBErrorResponse", "code, reason")
"""
Represents a database error response with code and reason.
"""
# !SECTION - Namedtuple


# SECTION - TypeDicts


class QueryEntry(TypedDict): # pyright: ignore[reportGeneralTypeIssues]
    """
    A single query parameter entry.
    """
    param: str
    """
    The query parameter name.
    """
    value: str | list[str]
    """
    The query parameter value or list of values.
    """


class RequestOptions(TypedDict):
    """
    Options and payload wrapper for CouchDB requests.
    """
    query: NotRequired[list[QueryEntry]]
    """
    Optional list of query parameter entries.
    """
    payload: NotRequired[dict[str, Any] | list[dict[str, Any]]]
    """
    Optional request payload data.
    """


class ResponseObject(TypedDict):
    """
    The standard response object structure.
    """

    data: NotRequired[dict[str, Any]]
    """
    Optional response data dictionary.
    """
    messages: dict[str, Any]
    """
    Response messages dictionary.
    """


# !SECTION - TypeDicts


# SECTION - Protocols
class CouchDBClientProtocol(Protocol):
    """
    Protocol defining the public interface of CouchDBClient for static type checkers.
    """

    # Properties
    @property
    def auth(self) -> tuple[str, str]:
        """
        Authentication credentials as a ``(username, password)`` tuple **(ro)**.

        :returns: Current username and password tuple.
        """
        ...

    @property
    def auth_exception(self) -> bool:
        """
        Flag indicating whether authentication exceptions should be raised **(rw)**.

        :param value: True for exceptions should be raised.
        :returns: False for exceptions should **not** be raised, the default.
        """
        ...
    @auth_exception.setter
    def auth_exception(self, value: bool) -> None:
        """
        Flag indicating whether authentication exceptions should be raised **(rw)**.

        :param value: True for exceptions should be raised.
        :returns: False for exceptions should **not** be raised, the default.
        """
        ...

    @property
    def base_url(self) -> str:
        """
        Base URL of the CouchDB server instance and database **(ro)**.

        :returns: Combined server and database URL.
        """
        ...

    @property
    def has_db(self) -> bool:
        """
        Flag indicating whether the configured database exists **(ro)**.

        :returns: True if the database exists, False otherwise.
        """
        ...

    @property
    def headers(self) -> dict[str, str]:
        """
        HTTP headers dictionary **(rw)**.

        :param value: New headers dictionary set as new default.
            If value is not a dict or empty, the module default
            headers will be set.
        :returns: A copy of the default headers.
        """
        ...
    @headers.setter
    def headers(self, value: dict[str, str]) -> None:
        """
        HTTP headers dictionary **(rw)**.

        :param value: New headers dictionary set as new default.
            If value is not a dict or empty, the module default
            headers will be set.
        :returns: A copy of the default headers.
        """
        ...

    @property
    def user(self) -> str:
        """
        Username for authentication **(rw)**.

        :param value: New username string.
        :returns:The username for database authentication.
        """
        ...

    @user.setter
    def user(self, value: str) -> None:
        """
        Username for authentication **(rw)**.

        :param value: New username string.
        :returns:The username for database authentication.
        """
        ...

    @property
    def password(self) -> str:
        """
        Password for authentication **(rw)**.

        :param value: New password string.
        :returns:The passwort for database authentication.
        """
        ...
    @password.setter
    def password(self, value: str) -> None:
        """
        Password for authentication **(rw)**.

        :param value: New password string.
        :returns:The passwort for database authentication.
        """
        ...

    @property
    def dbname(self) -> str:
        """
        Target database name **(rw)**.

        :param value: New database name string.
        :returns: The current database name.
        """
        ...
    @dbname.setter
    def dbname(self, value: str) -> None:
        """
        Target database name **(rw)**.

        :param value: New database name string.
        :returns: The current database name.
        """
        ...

    # Public Methods
    def change_own_db_password(self, password)->int:
        """
        Change the password of the currently authenticated user in ``_users``.

        :param password: New password for the current user.
        :returns: 0 if the password was updated, 1 otherwise.
        """
        ...    

    # Static Methods
    @staticmethod
    def get_file_header(file_path: str) -> dict[str, str]:
        """
        Determine MIME content type and optional encoding headers for a file path.

        :param file_path: File path used to guess MIME type and encoding.
        :returns: Headers dictionary containing ``Content-Type`` and optional ``Content-Encoding``.
        """
        ...

    # Framework Style Decorators (Public)
    def delete(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ) -> Callable[..., Any]:
        """
        Decorator shortcut for mapping a handler to an HTTP DELETE route.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        ...

    def get(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ) -> Callable[..., Any]:
        """
        Decorator shortcut for mapping a handler to an HTTP GET route.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        ...

    def head(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ) -> Callable[..., Any]:
        """
        Decorator shortcut for mapping a handler to an HTTP HEAD route.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        ...

    def post(
        self,
        *,
        auth: bool,
        bulk: bool = False,
        find: bool = False,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ) -> Callable[..., Any]:
        """
        Decorator shortcut for mapping a handler to an HTTP POST database route.

        This acts as a convenient shortcut wrapper around the route method where the path parameter
        is omitted, as `POST` is known to throw errors if it does not target the database itself as
        an endpoint instead of a design document. If you really need this and you know what you are
        doing, use the `@route` decorator with `method='POST'`, but be warned.

        :param auth: Whether authentication credentials are required.
        :param bulk: Whether to target ``_bulk_docs``.
        :param find: Whether to target ``_find``.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        ...

    def prepare(self, method_name: str) -> Callable[[Callable], None]:
        """
        Prepare a method binding within this manager.

        Decorator to prepare arguments as a tuple (with response and request dicts as the first
        two elements) and invoke a target route method.

        :param method_name: Name of the method which is invoked after this method.
        """
        ...

    def put(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ) -> Callable[..., Any]:
        """
        Decorator shortcut for mapping a handler to an HTTP PUT route.

        This acts as a convenient shortcut wrapper around the underlying route method.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        ...

    def route(
        self,
        path: str,
        *,
        method: str,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ) -> Callable[..., Any]:
        """
        Decorator that binds a function to a CouchDB HTTP endpoint and request lifecycle.

        Route sa function execution to a specific CouchDB path/endpoint.

        This serves as the underlying implementation that is wrapped by the various HTTP method
        shortcuts.


        :param path: Target endpoint path relative to ``base_url``.
        :param method: HTTP method name.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise ``CouchDBResponseError`` on errors.
        """
        ...

class CouchDBManagerProtocol(CouchDBClientProtocol,Protocol):
    """
    Protocol defining the public interface of CouchDBManager for static type checkers.
    """

    @property
    def base_url(self) -> str:
        """
        Server root URL used for admin tasks **(ro)**.

        Return the server URL without a database name for server-level calls.

        :returns: CouchDB server root URL.
        """
        ...

    def add_role2db(
        self,
        db_name: str,
        role: str,
        auth: tuple[str, str] | tuple[()] = (),
        admin_user: bool = False,
    ) -> bool:
        """
        Add a role to a database security document.

        Fetch ``/{db_name}/_security``, add the role to ``admins.roles`` or
        ``members.roles`` if missing, and save the document.

        :param db_name: Target database name.
        :param role: Role name to add.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :param admin_user: If True, add to ``admins.roles``; otherwise add to ``members.roles``.
        :raise KeyError: If ``admins`` or ``members`` is missing in the security document.
        :returns: True if role is present or saved with status 200, False otherwise.
        """
        ...
    def add_role2user(
        self,
        username: str,
        role: str,
        auth: tuple[str, str] | tuple[()] = (),
    ) -> bool:
        """
        Add a role to an existing user in ``_users``.

        Load ``org.couchdb.user:<username>``, append the role if not already
        present, and update the user document.

        :param username: Username without the ``org.couchdb.user:`` prefix.
        :param role: Role name to append to the user's ``roles`` list.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if the role is set on the user document, False otherwise.
        """
        ...
    def add_user2db(
        self,
        username: str,
        db_name: str,
        auth: tuple[str, str] | tuple[()] = (),
        admin_user: bool = False,
    ) -> int:
        """
        Add a user to a database security document.

        Load ``/{db_name}/_security``, append the username to ``admins.names``
        or ``members.names``, and send the updated document.

        :param username: Username to add to the security section.
        :param db_name: Target database name.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :param admin_user: If True, add to ``admins.names``; otherwise add to ``members.names``.
        :raise KeyError: If ``admins`` or ``members`` is missing in the security document.
        :returns: HTTP status code from the ``PUT`` request, or 0 if ``GET`` did not return 200.
        """
        ...
    def create_db(self, db_name: str, auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Create a new database on the server.

        Send a ``PUT`` request to create the database with the given name.

        :param db_name: Name of the database to create.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if creation returned status 201 or 202, False otherwise.
        """
        ...
    def create_user(
        self,
        *,
        username: str,
        initial_password: str,
        roles: list[str],
        db_name: str = "",
        auth: tuple[str, str] | tuple[()] = (),
    ) -> tuple[int, dict]:
        """
        Create a user in ``_users`` and assign it to a database.

        Create the user document with ``force_password_change`` set to True and
        add the user to the target database security list.

        Status codes in the returned tuple:
            0: User created and added to database
            1: User not created
            2: User already exists
            3: User created, but adding to database failed

        :param username: Name of the new user.
        :param initial_password: Initial password hashed by CouchDB.
        :param roles: List of role names assigned to the user.
        :param db_name: Target database name, or empty to fall back to ``self._db_name``.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: Tuple of ``(status_code, user_response_data)``.
        """
        ...
    def database_exists(self, db_name: str, auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Check if a specific database exists on the server.

        :param db_name: Name of the database to check.
        :param auth: Optional admin credentials tuple.
        :returns: True if the database exists, False otherwise.
        """
        ...
    def drop_db(
        self,
        db_name: str,
        auth: tuple[str, str] | tuple[()] = (),
    ) -> bool:
        """
        Delete a database from the server.

        Send a ``DELETE`` request for ``db_name`` and handle a missing
        database (404) as False.

        :param db_name: Name of the target database.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if deleted (200/202), False if empty, 404, or failed.
        """
        ...
    def drop_user(
        self,
        username: str,
        auth: tuple[str, str] | tuple[()] = (),
    ) -> int:
        """
        Delete a user from CouchDB's ``_users`` system database.

        Fetch the user document to get ``_rev`` and delete it via ``DELETE``.

        Status codes:
            0: User deleted
            1: User not deleted
            2: User does not exist

        :param username: Username without the ``org.couchdb.user:`` prefix.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: Status code indicating the outcome of the delete operation.
        """
        ...
    def ensure_database(self, db_name: str, auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Ensure a database exists, creating it if it is missing.

        :param db_name: Name of the target database.
        :param auth: Optional admin credentials tuple.
        :returns: True if the database was created or already exists.
        """
        ...
    def sync_design_documents(
        self, *, 
        raise_errors: int = 0, 
        auth: tuple[str, str] | tuple[()] = ()
    ) -> None:
        """
        Synchronize design documents from templates with the target database.

        Compares local template versions against remote design documents and uploads
        newer versions.

        :param raise_errors: Error handling level for bundling.
        :param auth: Optional ``(username, password)`` credentials tuple.
        """
        ...
    def update_user(self, 
                    user:dict,
                    auth: tuple[str, str] | tuple[()] = (),
                    )->int:
        """
        Update an existing user document in ``_users``.

        Send the user dictionary to ``/_users/<user_id>`` using ``Put``.

        :param user: User document dictionary containing ``user_id`` and current revision.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: 0 if the update returned status 200, 1 otherwise.
        """
        ...

    @staticmethod
    def is_valid_couchdb_dbname(db_name: str) -> bool:
        """
        Validate a candidate CouchDB database name.

        Check that ``db_name`` is a non-empty string matching
        ``COUCHDB_DB_NAME_PATTERN``.

        :param db_name: Candidate database name.
        :returns: True if ``db_name`` matches ``COUCHDB_DB_NAME_PATTERN``, False otherwise.
        """
        ...

class RouteFunction(Protocol):
    """
    Protocol defining the structure of route handler functions.
    """
    __name__: str
    """
    Name attribute of the route function.
    """

    def __call__(
        self, request_options: RequestOptions, response: ResponseObject, **kwargs: Any
    ) -> Any:
        """
        Executes the route handler function.

        :param request_options: Request options and payload wrapper.
        :param response: Standard response object structure.
        :param kwargs: Additional keyword arguments.
        """
        ...


# !SECTION - Protocols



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
        "types_protocols.rst",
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
