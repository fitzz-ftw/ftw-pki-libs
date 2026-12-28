# File: src/fitzzftw/knowlage_db/couchdb_manager.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
couchdb_manager
===============================


Modul couchdb_manager documentation
"""

import base64
import functools
import json
import re
import time
from collections.abc import Callable
from functools import wraps
from mimetypes import guess_type
from pathlib import Path
from types import MethodType
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fitzzftw.couchdb_client.exceptions import CouchDBAuthError, CouchDBResponseError
from fitzzftw.couchdb_client.types_protocols import (
    QueryEntry,
    RequestOptions,
    ResponseObject,
    RouteFunction,
)
from fitzzftw.couchdb_ddoc.couchdb_bundler import NO_ERRORS, CouchDBBundler

#SECTION - Regular Expressions
COUCHDB_DB_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_$()+/-]{0,237}\Z")
"""
CouchDB database names have restrictions in terms of which characters can be used. Based 
on these restrictions, a database name:

1. must begin with a lowercase letter from a to z, no diacritics etc.

2. Each character in the name must be one of:
    1. a lowercase letter from a to z
    2. a number from 0-9
    3. an underscore, dollar sign, open or closed parenthesis
    4. the plus and minus signs
    5. a slash
3. May be no longer than 238 characters.
"""
# !SECTION - Regular Expressions


# SECTION - Empties
_eD: dict = {}
_eL:list =[]
"""
A standard empty dict used as a default in 
signatures instead of `None`.
"""

EmptyResponse: ResponseObject = ResponseObject(data={}, messages={})
"""
A standard empty response object structure used as a default in 
signatures instead of `None`.
"""
EResp: ResponseObject = EmptyResponse
"""
Alias for `EmptyResponse` representing an empty response object structure.
"""

# !SECTION - Empties

#SECTION - global Constancies
DEFAULT_HEADERS: dict[str, str] = {
    "Content-Type": "application/json; charset=utf-8",
    "Accept": "application/json",
}
"""
Default HTTP headers dictionary for JSON content exchange with CouchDB.
"""
# !SECTION - global Constancies


class CouchDBClient:
    """
    Client for interacting with a CouchDB HTTP API and binding endpoint methods.

    Provides configuration and request execution helpers along with decorators
    for preparing arguments and registering route handlers on the client instance.
    """

    def __init__(
        self,
        url: str,
        db_name: str,
        design_docs:list[str] =_eL,
        auth_exception: bool = False,
    ) -> None:
        """
        Initialize a CouchDBClient instance.

        Store the target CouchDB server URL, database name, design document
        templates directory, and authentication error behavior.


        :param url: Base URL of the CouchDB server.
        :param db_name: Name of the target database.
        :param design_docs: Sequence of design document names required for this client.
                Can be set or changed later.
        :param auth_exception: Whether to raise an exception on missing authentication.
        """
        if design_docs is _eL:
            design_docs = []
        self._server_url: str = f"{url.rstrip('/')}"
        self._db_name: str = db_name
        self._headers: dict[str, str] = DEFAULT_HEADERS.copy()
        self._bundler: CouchDBBundler = CouchDBBundler()
        self._auth_exception: bool = auth_exception
        self._user: str = ""
        self._password: str = ""
        self._required_design_docs: list[str] = design_docs

# SECTION - Properties
    @property
    def auth(self) -> tuple[str, str]:
        """
        Authentication credentials as a ``(username, password)`` tuple **(ro)**.

        Return a tuple containing the configured username and password.

        Indicate whether missing authentication raises an exception.

        :returns: Current username and password tuple.
        """
        return (self._user, self._password)

    @property
    def auth_exception(self) -> bool:
        """
        Flag indicating whether authentication exceptions should be raised **(rw)**.

        Update whether authentication errors raise an exception and reject
        non-boolean values.

        :param value: True for exceptions should be raised.
        :returns: False for exceptions should **not** be raised, the default.
        """
        return self._auth_exception

    @auth_exception.setter
    def auth_exception(self, value: bool) -> None:
        """
        Flag indicating whether authentication exceptions should be raised **(rw)**.

        Update whether authentication errors raise an exception and reject
        non-boolean values.

        :param value: True for exceptions should be raised.
        :returns: False for exceptions should **not** be raised, the default.
        """
        if not isinstance(value, bool):
            raise ValueError("auth_exception must be a boolean value.")
        self._auth_exception = value

    @property
    def base_url(self) -> str:
        """
        Base URL of the CouchDB server instance and database **(ro)**.

        Combine the CouchDB server URL and the configured database name.

        :returns: Combined server and database URL.
        """
        return f"{self._server_url}/{self._db_name}"


    @property
    def has_db(self) -> bool:
        """
        Flag indicating whether the configured database exists **(ro)**.

        Return a shallow copy of the HTTP headers used for requests.

        :returns: True if the database exists, False otherwise.
        """
        return self._database_exists(auth=self.auth)

    @property
    def headers(self) -> dict[str, str]:
        """
        HTTP headers dictionary **(rw)**.

        Replace the HTTP headers dictionary or reset to module defaults if
        empty or not a dict.

        :param value: New headers dictionary set as new default.
            If value is not a dict or empty, the module default
            headers will be set.
        :returns: A copy of the default headers.
        """
        return self._headers.copy()

    @headers.setter
    def headers(self, value: dict[str, str]) -> None:
        """
        HTTP headers dictionary **(rw)**.

        Replace the HTTP headers dictionary or reset to module defaults if
        empty or not a dict.

        :param value: New headers dictionary set as new default.
            If value is not a dict or empty, the module default
            headers will be set.
        :returns: A copy of the default headers.
        """
        if not isinstance(value, dict) or not value:
            self._headers = DEFAULT_HEADERS.copy()
        else:
            self._headers = value.copy()

    @property
    def required_design_docs(self) -> list[str]:
        """
        Required design document names for this client **(rw)**.

        :param value: Sequence of design document names.
        :returns: List copy of design document names without ``_design/`` prefix.
        """
        return list(self._required_design_docs)

    @required_design_docs.setter
    def required_design_docs(self, value: list[str] | tuple[str, ...]) -> None:
        """
        Required design document names for this client **(rw)**.

        :param value: Sequence of design document names.
        :returns: List copy of design document names without ``_design/`` prefix.
        """
        self._required_design_docs = list(value)

    @property
    def user(self) -> str:
        """
        Username for authentication **(rw)**.

        Store the username used for CouchDB authentication.

        :param value: New username string.
        :returns:The username for database authentication.
        """
        return self._user

    @user.setter
    def user(self, value: str) -> None:
        """
        Username for authentication **(rw)**.

        Store the username used for CouchDB authentication.

        :param value: New username string.
        :returns:The username for database authentication.
        """
        self._user = value

    @property
    def password(self) -> str:
        """
        Password for CouchDB authentication **(rw)**.

        :param value: New password string.
        :returns: The passwort stored for CouchDB authentication.
        """
        return self._password

    @password.setter
    def password(self, value: str) -> None:
        """
        Password for authentication **(rw)**.

        Return the password stored for CouchDB authentication.

        :param value: The new password used for CouchDB authentication.
        :returns:The passwort for database authentication.
        """
        self._password = value

    @property
    def dbname(self):
        """
        Target database name **(rw)**.

        :param value: The new database name used by the client.
        :returns: The name of the database used by the client.
        """
        return self._db_name

    @dbname.setter
    def dbname(self, value:str):
        """
        Target database name **(rw)**.

        :param value: The new database name used by the client.
        :returns: The name of the database used by the client.
        """
        self._db_name = value

# !SECTION - Properties

# SECTION - public Methodes
    def has_required_design_docs(self) -> bool:
        """
        Verify that all required design documents exist in the database.

        Check each configured design document in the target database.

        :returns: True if all required design documents exist, False otherwise.
        """
        for doc_name in self._required_design_docs:
            clean_name = doc_name.removeprefix("_design/")
            url = f"{self.base_url}/_design/{clean_name}"
            headers = self._get_auth_headers(True)
            req = Request(url, headers=headers, method="HEAD")
            try:
                status_code, _body, _headers = self._send_request_with_retry(req)
            except HTTPError as exc:
                if exc.code == 404:
                    return False
                raise
            if status_code != 200:
                return False
        return True

    def change_own_db_password(self, password)->int:
        """
        Change the password of the active user.

        Load the current user document from ``_users``, update its password
        field, and write it back with ``PUT``.

        :param password: New password for the current user.
        :returns: 0 if the password was updated, 1 otherwise.
        """
        state = 1
        headers = self._get_auth_headers(auth=True)
        user_id = f"org.couchdb.user:{self._user}"
        user_url = f"{self._server_url}/_users/{user_id}"
        req = Request(user_url, headers=headers, method="GET")
        status_code, user_data, _resp_headers = self._send_request_with_retry(req)
        if status_code == 200:
            user_data["password"]=password
            data = json.dumps(user_data, ensure_ascii=False, indent=2).encode("utf-8")
            req = Request(user_url, data=data, headers=headers, method="PUT")
            status_code, user_data, _resp_headers = self._send_request_with_retry(req)
            if status_code == 200:
                state = 0
        return state


# !SECTION - public Methodes

# SECTION - intern Methodes

    def _build_query_param(self, parameter: list[QueryEntry]) -> dict[str, str | list[str]]:
        """
        Builds a dictionary of query parameters from a list of query entries.

        :param parameter: List of query parameter entry dicts.
        :returns: Dictionary of built query parameters.
        """
        ret: dict[str, str|list[str]] = {}
        for param in parameter:
            # print(param)
            ret[param["param"]] = param["value"]
        return ret

    def _change_auth_headers(self, 
                             auth: tuple[str, str] | tuple[()] = (), 
                             auth_exception: bool = False,
                             ) -> dict[str, str]:
        """
        Build headers with optional temporary credentials.

        Temporarily switch user and password if a two-item tuple is given, or
        raise ``CouchDBAuthError`` when required and missing.

        :param auth: Optional ``(username, password)`` credentials tuple.
        :param auth_exception: Whether to raise ``CouchDBAuthError`` when auth is missing.
        :raise CouchDBAuthError: If authentication is required and missing.
     
        :returns: Request headers dictionary.
        """
        if len(auth) == 2:
            old_auth = self.auth
            self.user, self.password = auth
            headers = self._get_auth_headers(True)
            self.user, self.password = old_auth
        elif self.auth_exception:
            raise CouchDBAuthError(
                "Authentication credential is missing."
            )
        else:
            headers = self._get_auth_headers(False)
        return headers

    def _database_exists(self, db_name: str="", auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Check if a database exists on the server.

        Send a ``GET`` request to the database endpoint and check for status 200.

        :param db_name: Database name to check, or empty to use ``self._db_name``.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if the database responds with status 200, False otherwise.
        """
        if not db_name and self._db_name:
            db_name = self._db_name
        if not db_name:
            return False
        headers = self._change_auth_headers(auth=auth, auth_exception=False)
        # headers = self.headers
        db_url = f"{self._server_url}/{db_name}"

        req = Request(db_url, headers=headers, method="GET")
        status_code, _doc_data, _resp_headers = self._send_request_with_retry(req) 

        return status_code == 200

    def _execute_request(
        self,
        endpoint: str,
        method: str,
        payload: dict[str, Any],
        query: dict[str, Any],
        auth: bool,
        raise_error: bool,
    ) -> ResponseObject:
        """
        Execute an HTTP request and normalize the response.

        Build the target URL with query parameters, send the request, and
        return a structured response with ``data`` and ``messages``.

        :param endpoint: Relative endpoint path under ``base_url``.
        :param method: HTTP method name (such as ``GET``, ``POST``, ``PUT``, ``DELETE``).
        :param payload: Request body dictionary, or None.
        :param query: Query string parameters dictionary.
        :param auth: Whether to include basic authentication headers.
        :param raise_error: Whether to raise ``CouchDBResponseError`` on HTTP or network errors.
        :raise CouchDBResponseError: When ``raise_error`` is True and an HTTP or network error 
                occurs.
        :returns: Normalized response object with ``data`` and ``messages`` dicts.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        # print("q.i:", query.items())
        if query:
            # Automatisch Listen/Dicts (wie 'key', 'startkey' etc.) in JSON umwandeln
            processed_query = {
                k: (
                    json.dumps(v)
                    if isinstance(v, (list, dict, tuple))
                    else f"'{v}'"
                    if isinstance(v, str)
                    else v
                )
                for k, v in query.items()
            }
            url = f"{url}?{urlencode(processed_query).replace('%27', '%22')}"
        headers = self._get_auth_headers(auth)
        data = json.dumps(payload).encode("utf-8") if payload is not None else None

        req = Request(url, data=data, headers=headers, method=method.upper())
        response: ResponseObject = {"data": {}, "messages": {}}
        try:
            status, response_body, headers = self._send_request_with_retry(req)
            parsed_body = json.loads(response_body) if response_body else {}
            # Extract real response headers and status code
            response_headers = {key.lower(): value for key, value in headers.items()}
            response["messages"] = {
                "status_code": status,
                **response_headers,
            }

            if method.upper() == "GET":
                response["data"] = parsed_body
            elif method.upper() == "POST" and not isinstance(parsed_body, dict):
                response["data"] = parsed_body
            else:
                response["data"] = {}
                # For PUT, POST, DELETE, merge the response body
                # (like {"ok": true, "id": ..., "rev": ...}) into messages
                if isinstance(parsed_body, dict):
                    response["messages"].update(parsed_body)
                else:
                    response["data"] = parsed_body
            return response
        except HTTPError as e:
            error_body = e.read().decode("utf-8", errors="ignore")
            try:
                error_json = json.loads(error_body)  # .get("error", error_body)
            except json.JSONDecodeError:
                error_json = {"error": "http_error", "reason": error_body}
            error_headers = {key.lower(): value for key, value in headers.items()}
            response["data"] = {}
            message = {
                "status_code": e.code,
                **error_headers,
                **error_json,
            }
            response["messages"] = message
            if raise_error:
                raise CouchDBResponseError(
                    message=(
                        "CouchDB request failed with status"
                        f" {response['messages'].get('status_code')}:"
                        f" {response['messages'].get('error')}"
                    ),
                    messages=response["messages"],
                    db=self._db_name,
                    server_url=self._server_url,
                )
            return response

        except URLError as e:
            response["data"] = {}
            response["messages"] = {
                "status_code": 0,
                "error": "network_error",
                "reason": str(e.reason),
            }
            if raise_error:
                raise CouchDBResponseError(
                    message=(
                        "CouchDB request failed with status"
                        f" {response['messages'].get('status_code')}:"
                        f" {response['messages'].get('error')}"
                    ),
                    messages=response["messages"],
                    db=self._db_name,
                    server_url=self._server_url,
                )
            return response

    def _get_auth_headers(self, auth: bool) -> dict[str, str]:
        """
        Create request headers with optional Basic auth.

        Copy current headers and add an ``Authorization`` header if requested.

        :param auth: Whether to attach Basic auth credentials from ``self.auth``.
        :returns: Headers dictionary for the request.
        """
        headers = self.headers
        if auth:
            user, password = self.auth
            credentials = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("utf-8")
            headers["Authorization"] = f"Basic {credentials}"
        return headers

    def _send_request_with_retry(self, req: Request, retries: int = 3, delay: float = 0.5) -> Any:
        """
        Send an HTTP request with retry on connection reset.

        Retry ``urlopen`` when ``ConnectionResetError`` occurs up to ``retries``
        times with a short pause between attempts.

        :param req: Prepared request object.
        :param retries: Maximum number of retry attempts.
        :param delay:  Delay in seconds between retries.
        :returns: Tuple of `(status_code, response_body, response_headers)`.
        """
        attempt = 0
        while True:
            try:
                with urlopen(req) as dbresponse:
                    response_body = dbresponse.read().decode("utf-8")
                    return dbresponse.status, response_body, dbresponse.headers
            except HTTPError as e:
                return e.code, {}, e.headers
            except (ConnectionResetError) as e:
                attempt += 1
                if attempt >= retries:
                    raise e
                print(f"Netzwerkwackler ({e}), Retry {attempt}/{retries} nach {delay}s...")
                time.sleep(delay)

    def _validate_query_keys(
        self,
        query_keys: tuple[str | tuple[str, str], ...],
        query_params: dict[str, str],
    ) -> dict[str, str]:
        """
        Validate and extract allowed query parameters.

        Check mandatory keys, apply default values for tuple entries, and
        return string values.


        :param query_keys: Allowed keys or ``(key, default)`` pairs.
        :param query_params: Input query parameters dictionary.
        :raise ValueError: If a mandatory query parameter is missing.
        :returns: Dictionary of validated string query parameters.
        """
        processed_query: dict[str, str] = {}
        existing_query = query_params if isinstance(query_params, dict) else {}
        # print("vqk", existing_query)
        for item in query_keys:
            if isinstance(item, tuple):
                key, default_val = item
                val = existing_query.get(key, default_val)
                processed_query[key] = str(val)
            else:
                key = item
                if key not in existing_query:
                    raise ValueError(f"Mandatory query parameter '{key}' is missing.")
                processed_query[key] = str(existing_query[key])
        return processed_query

# !SECTION - intern Methodes

# SECTION - static Methodes
    @staticmethod
    def get_file_header(file_path: str) -> dict[str, str]:
        """
        Determine MIME content type and optional encoding headers for a file path.

        Guess the MIME type and optional encoding from the file name.

        :param file_path: File path used to guess MIME type and encoding.
        :returns: Headers dictionary containing ``Content-Type`` and optional ``Content-Encoding``.
        """
        mime_type, encoding = guess_type(file_path)
        if mime_type is None:
            mime_type = "application/octet-stream"

        headers = {"Content-Type": mime_type}
        if encoding:
            headers["Content-Encoding"] = encoding

        return headers

# !SECTION - static Methodes

# SECTION - Framework Style Decorators
    def delete(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ):
        """
        Decorator shortcut for mapping a handler to an HTTP DELETE route.

        Wrap ``route`` with ``method="DELETE"`` for the given path.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        return self.route(
            path,
            method="DELETE",
            query_keys=query_keys,
            auth=auth,
            raise_error=raise_error,
        )

    def get(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ):
        """
        Decorator shortcut for mapping a handler to an HTTP GET route.

        Wrap ``route`` with ``method="GET"`` for the given path.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        return self.route(
            path,
            method="GET",
            query_keys=query_keys,
            auth=auth,
            raise_error=raise_error,
        )

    def head(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ):
        """
        Decorator shortcut for mapping a handler to an HTTP HEAD route.

        Wrap ``route`` with ``method="HEAD"`` for the given path.

        :param path: Target document or endpoint path relative to ``base_url``.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        """
        return self.route(
            path,
            method="HEAD",
            query_keys=query_keys,
            auth=auth,
            raise_error=raise_error,
        )

    def post(
        self,
        *,
        auth: bool,
        bulk:bool = False,
        find:bool =False,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ):
        """
        Decorator shortcut for mapping a handler to an HTTP POST database route.

        Wrap ``route`` with ``method="POST"`` targeting the database root,
        ``_bulk_docs``, or ``_find``.

        This acts as a convenient shortcut wrapper around the route method where the path parameter
        is omitted, as `POST` is known to throw errors if it does not target the database itself as
        an endpoint instead of a design document. If you really need this and you know what you are
        doing, use the `@route` decorator with `method='POST'`, but be warned.

        :param auth: Whether authentication credentials are required.
        :param bulk: Whether to target ``_bulk_docs``.
        :param find: Whether to target ``_find``.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        :raise ValueError: If ``bulk`` and ``find`` are both True.
        """
        if bulk and find:
            raise ValueError("Parameters 'bulk' and 'find' cannot both be True at the same time.")
        target_path:str=""
        if bulk:
            target_path = "_bulk_docs"
        if find:
            target_path = "_find"
        return self.route(
            target_path, method="POST", query_keys=query_keys, auth=auth, raise_error=raise_error
        )

    def prepare(self, method_name: str) -> None:
        """
        Bind a preparation wrapper for a route method.

        Attach a wrapped method that prepares arguments and calls the named
        target method on the instance.

        It has to return prepare darguments as a tuple (with response and request dicts as the first
        two elements).

        :param method_name: Name of the method which is invoked after this method.
        """

        def decorator(func: Callable) -> None:
            """
            Wrap a preparation function and attach the resulting method to the client.

            .. note::
                ``func`` has no type annotation on its return value in the signature.

            :param func: Preparation function returning a tuple starting with response and 
                    request dicts.
            """

            @functools.wraps(func)
            def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
                """
                Prepare arguments via the wrapped function and invoke the target method.

                :param self: Target instance on which the prepared method runs.
                :param args: Positional arguments passed to the wrapped function.
                :param kwargs: Keyword arguments passed to the wrapped function.
                :raises TypeError: If the return value is not a tuple or its first two items are 
                        not dicts.
                :raises ValueError: If the returned tuple contains fewer than two elements.
                :returns: Result returned by the target method named ``method_name``.
                """
                prepared_tuple = func(self, *args, **kwargs)

                if not isinstance(prepared_tuple, tuple):
                    raise TypeError(
                        f"Prepared method '{func.__name__}' must return a tuple,"
                        f" got {type(prepared_tuple).__name__}."
                    )

                if len(prepared_tuple) < 2:
                    raise ValueError(
                        "Prepared tuple must contain at least 2 elements,"
                        f" got {len(prepared_tuple)}."
                    )

                if not isinstance(prepared_tuple[0], dict) or not isinstance(
                    prepared_tuple[1], dict
                ):
                    raise TypeError(
                        "The first two elements of the prepared tuple must be"
                        " dictionaries (response and request dicts)."
                    )

                target_method = getattr(self, method_name)
                return target_method(*prepared_tuple)

            self.__setattr__(func.__name__, wrapper)

    def put(
        self,
        path: str,
        *,
        auth: bool,
        query_keys: tuple[str | tuple[str, Any], ...] = (),
        raise_error: bool = False,
    ):
        """
        Decorator shortcut for mapping a handler to an HTTP PUT route.

        Wrap ``route`` with ``method="PUT"`` for the given path.

        :param path: Target document or endpoint path.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise on HTTP or network errors.
        :returns: Route decorator function.
        """
        return self.route(
            path,
            method="PUT",
            query_keys=query_keys,
            auth=auth,
            raise_error=raise_error,
        )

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
        
        Validate query keys and payload rules, fetch ``_rev`` if requested,
        run the request, and pass the result to the handler.

        :param path: Target endpoint path relative to ``base_url``.
        :param method: HTTP method name.
        :param auth: Whether authentication credentials are required.
        :param query_keys: Allowed or required query parameter keys.
        :param raise_error: Whether to raise ``CouchDBResponseError`` on errors.
        """

        def decorator(func: RouteFunction) -> None:
            """
            Bind a route handler function as a bound method on the client instance.

            :param func: Handler function called with ``(request, raw_result, **kwargs)``.
            """

            @wraps(func)
            def wrapper(
                self, request: RequestOptions, response: ResponseObject=EmptyResponse, **kwargs: Any
            ) -> Any:
                """
                Execute the HTTP request lifecycle for a route and delegate to the handler.

                Normalizes the response object, builds and validates query parameters,
                enforces HTTP method payload and ``_rev`` rules (including ``"fetch"``
                via a ``HEAD`` request), runs ``_execute_request``, and forwards the
                raw response to ``func``.

                :param self: ``CouchDBClient`` instance executing the request.
                :param request: Request options containing payload and query parameters.
                :param response: Optional response object, defaulting to ``EmptyResponse``.
                :param kwargs: Additional keyword arguments forwarded to ``func``.
                :raises ValueError: If payload or ``_rev`` requirements fail, revision fetching 
                    fails, or ``method`` is not supported.
                :returns: Value returned by ``func(request, raw_result, **kwargs)``.
                """
                # Allow parameters to be passed via function arguments or kwargs
                response = (
                    response
                    if response is not EmptyResponse
                    else ResponseObject(data={}, messages={})
                )
                payload = request.get("payload", {}) 
                query_params = request.get("query",{})
                # print(query_params)
                query_params = self._build_query_param(query_params)
                # print(query_params)
                # print(query_keys)
                # Process query keys using the dedicated helper method
                processed_query = self._validate_query_keys(query_keys, query_params)

                match method.upper():
                    case "GET":
                        payload = {}  # GET requests should not have a body
                    case "POST":
                        if payload is None:
                            raise ValueError(f"{method} requests require a 'payload' argument.")
                        if isinstance(payload, dict):
                            payload.pop("_rev",None)
                    case "PUT" | "DELETE":
                        if payload is None or not isinstance(payload, dict):
                            raise ValueError(
                                f"{method} requests require a 'payload' argument of type dict."
                            )
                        elif payload.get("_rev") is None:
                            raise ValueError(
                                "A mandatory '_rev' argument (either the 'fetch' sentinel"
                                " or an explicit revision string) "
                                f"must be provided for {method} operations."
                            )

                        if payload.get("_rev") == "fetch":
                            # Fetch the current revision from CouchDB
                            try:
                                existing_doc = self._execute_request(
                                    path,
                                    method="HEAD",
                                    payload=None,
                                    query={},
                                    auth=auth,
                                    raise_error=raise_error,
                                )
                                # CouchDB stores the revision in the ETag header 
                                # (usually enclosed in quotes)
                                etag = existing_doc["messages"].get("etag")
                                payload["_rev"] = etag.strip('"') if etag else None
                                if payload["_rev"] is None:
                                    raise ValueError(
                                        f"Document at {path} does not exist;"
                                        f" cannot perform {method}."
                                    )
                            except RuntimeError as e:
                                raise ValueError(
                                    f"Failed to fetch current revision for {path}: {e}"
                                ) from e
                    case _:
                        raise ValueError(f"Unsupported HTTP method: {method}")
                # Execute the underlying request
                raw_result = self._execute_request(
                    path,
                    method=method,
                    payload=payload,
                    query=processed_query,
                    auth=auth,
                    raise_error=raise_error,
                )

                # Pass raw result to the decorated function for custom post-processing / mapping
                return func(request, raw_result, **kwargs)

            bound_method = MethodType(wrapper, self)
            self.__setattr__(func.__name__, bound_method)

            # self.__setattr__(func.__name__, wrapper)

        return decorator

    # !SECTION - Framework-Style Decorators

class CouchDBManager(CouchDBClient):
    """
    Manager class for CouchDB administrative tasks such as database
    provisioning and user management.
    """

    def __init__(
        self,
        url: str,
        db_name:str="",
        templates_dir: str | Path = "",
        auth_exception: bool = True,
    ) -> None:
        """
        Initialize a CouchDBManager instance for administrative operations.
        
        Set up the manager for administrative tasks with optional default
        database name and templates directory.

        :param url: Base URL of the CouchDB server.
        :param db_name: Optional default target database name.
        :param templates_dir: Directory path containing design document templates.
        :param auth_exception: Whether to raise an exception on missing authentication.
        """
        # Pass a dummy db_name since admin actions operate on server-level or specific dbs
        super().__init__(url=url, 
                         db_name=db_name, 
                         auth_exception=auth_exception)
        self.templates_dir = Path(templates_dir)

    @property
    def base_url(self) -> str:
        """
        Server root URL used for admin tasks **(ro)**.

        Return the server URL without a database name for server-level calls.

        :returns: CouchDB server root URL.
        """
        return self._server_url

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
        if not db_name or not role: # or section not in ("members", "admins"):
            return False

        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        sec_url = f"{self._server_url}/{db_name}/_security"

        req = Request(sec_url, headers=headers, method="GET")
        status_code, secur_doc, _resp_headers = self._send_request_with_retry(req)
        if status_code != 200:
            return False

        secur_doc:dict[str,Any] = (json.loads(secur_doc) 
                                   if isinstance(secur_doc, (str, bytes)) 
                                   else secur_doc)
        section = secur_doc["admins"] if admin_user else secur_doc["members"]
        roles = list(section.get("roles", []))

        if role in roles:
            return True

        roles.append(role)
        section["roles"] = roles

        put_req = Request(
            sec_url,
            data=json.dumps(secur_doc).encode("utf-8"),
            headers=headers,
            method="PUT",
        )
        put_status, _put_data, _put_headers = self._send_request_with_retry(put_req)
        return put_status == 200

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
        if not username or not role:
            return False

        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        user_url = f"{self._server_url}/_users/org.couchdb.user:{username}"

        req = Request(user_url, headers=headers, method="GET")
        status_code, raw_data, _resp_headers = self._send_request_with_retry(req)
        if status_code != 200:
            return False

        user_doc = json.loads(raw_data) if isinstance(raw_data, (str, bytes)) else raw_data
        roles = list(user_doc.get("roles", []))
        if role in roles:
            return True

        roles.append(role)
        user_doc["roles"] = roles

        put_req = Request(
            user_url,
            data=json.dumps(user_doc).encode("utf-8"),
            headers=headers,
            method="PUT",
        )
        put_status, _put_data, _put_headers = self._send_request_with_retry(put_req)
        return put_status in (201, 202)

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
        state:int = 0 
        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        sec_url = f"{self._server_url}/{db_name}/_security"
        req = Request(sec_url, headers=headers, method="GET")
        status_code, security_doc_s, _resp_headers = self._send_request_with_retry(req)
        security_doc = json.loads(security_doc_s)

        if status_code == 200:
            names = (
                security_doc["admins"].get("names", [])
                if admin_user
                else security_doc["members"].get("names", [])
            )
            names.append(username)
            data = json.dumps(security_doc, ensure_ascii=False, indent=2).encode("utf-8")
            req = Request(sec_url, data=data, headers=headers, method="PUT")
            state, _security_doc, _resp_headers = self._send_request_with_retry(req)
        return state

    def create_db(self, db_name: str, auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Create a new database on the server.

        Send a ``PUT`` request to create the database with the given name.

        :param db_name: Name of the database to create.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if creation returned status 201 or 202, False otherwise.
        """
        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        db_url = f"{self._server_url}/{db_name}"

        req = Request(db_url, headers=headers, method="PUT")
        status_code, _doc_data, _resp_headers = self._send_request_with_retry(req)
        return status_code in (201, 202)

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
        user_created: int = 1
        user_id = f"org.couchdb.user:{username}"
        user_doc = {
            "name": username,
            "type": "user",
            "roles": roles,
            "password": initial_password,
            "force_password_change": True,
        }

        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        user_url = f"{self._server_url}/_users/{user_id}"
        req = Request(user_url, headers=headers, method="GET")
        status_code, user_data, _resp_headers = self._send_request_with_retry(req)
        if status_code == 200:
            user_created = 2
            return user_created, user_data

        data = json.dumps(user_doc, ensure_ascii=False, indent=2).encode("utf-8")
        req = Request(user_url, data=data, headers=headers, method="PUT")
        status_code, user_data, _resp_headers = self._send_request_with_retry(req)
        if status_code == 201:
            user_created = 0
            if not db_name:
                db_name = self._db_name
            status_code = self.add_user2db(username=username, db_name=db_name, auth=auth)
            if not status_code == 200:
                user_created = 3
        return user_created, user_data

    def database_exists(self, db_name: str, auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Check if a database exists on the server.

        Delegate to ``_database_exists`` for the given database name.

        :param db_name: Name of the database to check.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if the database exists, False otherwise.
        """
        return self._database_exists(db_name=db_name, auth=auth)

    def databases_with_user(self, *,
                            username:str,
                            auth: tuple[str, str] | tuple[()] = (), 
                            remove:bool=False ) -> tuple[list[str], bool]:
        """
        Find all non-system databases where a user is listed in security.

        Query ``_all_dbs`` for user databases, inspect each ``_security``
        document for ``username`` in ``admins.names`` or ``members.names``,
        and optionally remove the user from matching databases.

        :param username: Target username to search for in security objects.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :param remove: Remove the user from matching databases when True.
        :raise KeyError: If ``admins`` or ``members`` is missing in a security document.
        :returns: Tuple of sorted matching database names and removal status flag.
        """
        dbs:set[str]=set()
        removed:bool=False
        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        all_db_url = f"{self._server_url}/_all_dbs"
        req = Request(all_db_url, headers=headers, method="GET")
        status_code, all_dbs, resp_headers = self._send_request_with_retry(req)
        all_dbs = json.loads(all_dbs)
        all_dbs = [item for item in all_dbs if not item.startswith("_") ]
        # print(f"{status_code=}\n{all_dbs=}\n{resp_headers=}")
        for db in all_dbs:
            db_url = f"{self._server_url}/{db}/_security"
            req = Request(db_url, headers=headers, method="GET")
            status_code, secur_doc, resp_headers = self._send_request_with_retry(req)
            secur_doc = json.loads(secur_doc)
            # print(secur_doc)
            admin_names = secur_doc["admins"].get("names", [])
            if username in admin_names:
                dbs.add(db)
            member_names:list[str] = secur_doc["members"].get("names", [])
            if username in member_names:
                 dbs.add(db)
            if remove:
                removed = self.remove_user_from_db(db_name=db,
                                                   username=username,
                                                   auth=auth)
        dbsl: list[str] = list(dbs)
        dbsl.sort()
        return (dbsl, removed)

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
        if not db_name:
            return False

        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        db_url = f"{self._server_url}/{db_name}"

        req = Request(db_url, headers=headers, method="DELETE")
        try:
            status_code, _doc_data, _resp_headers = self._send_request_with_retry(req)
        except HTTPError as exc:
            if exc.code == 404:
                return False
            raise
        return status_code in (200, 202)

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
        if not username:
            return 1

        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        user_id = f"org.couchdb.user:{username}"
        user_url = f"{self._server_url}/_users/{user_id}"
        # user_url = f"{self._server_url}/_users/{username}"

        req = Request(user_url, headers=headers, method="GET")
        status_code, raw_data, _resp_headers = self._send_request_with_retry(req)
        if status_code == 404:
            return 2

        if status_code != 200:
            return 1

        user_doc = json.loads(raw_data) if isinstance(raw_data, str) else raw_data
        rev = user_doc.get("_rev")
        if not rev:
            return 1

        delete_url = f"{user_url}?rev={rev}"
        del_req = Request(delete_url, headers=headers, method="DELETE")
        try:
            del_status, _del_data, _del_headers = self._send_request_with_retry(del_req)
        except HTTPError as exc:
            if exc.code == 404:
                return 2
            raise

        return 0 if del_status in (200, 202) else 1

    def ensure_database(self, db_name: str, auth: tuple[str, str] | tuple[()] = ()) -> bool:
        """
        Ensure a database exists on the server.

        Return True if the database already exists, or create it if missing.

        :param db_name: Name of the target database.
        :param auth: Optional ``(username, password)`` credentials tuple.
        :returns: True if the database already exists or was created, False otherwise.
        """

        if self.database_exists(db_name, auth=auth):
            return True
        return self.create_db(db_name=db_name, auth=auth)

    def remove_user_from_db(self, *, 
                            db_name: str, 
                            username:str, 
                            auth: tuple[str, str] | tuple[()] = ())->bool:
        """
        Remove a user from a database security object.

        Load ``/{db_name}/_security``, remove ``username`` from ``admins`` and
        ``members`` name lists if present, and save the updated document.


        :param db_name: Target database name.
        :param username: Username to remove from security lists.
        :param auth: Optional credentials tuple.
        :raise KeyError: If ``admins`` or ``members`` is missing in a security document.
        :returns: True if ``PUT`` returns status 200, False otherwise.
        """
        headers = self._change_auth_headers(auth=auth, auth_exception=True)
        db_url = f"{self._server_url}/{db_name}/_security"
        req = Request(db_url, headers=headers, method="GET")
        status_code, secur_doc, resp_headers = self._send_request_with_retry(req)
        secur_doc = json.loads(secur_doc)
        admin_names = secur_doc["admins"].get("names", [])
        if username in admin_names:
            secur_doc["admins"]["names"] = [
                name for name in admin_names if name != username
            ]
        member_names:list[str] = secur_doc["members"].get("names", [])
        if username in member_names:
            secur_doc["members"]["names"]=[name for name in member_names if name != username ]

        data = json.dumps(secur_doc,ensure_ascii=False,indent=2).encode("utf-8")
        req = Request(db_url, data=data, headers=headers, method="PUT")
        status_code, secur_doc, resp_headers = self._send_request_with_retry(req)
        return status_code == 200

    def sync_design_documents(
        self, *, raise_errors: int = NO_ERRORS, auth: tuple[str, str] | tuple[()] = ()
    ) -> None:
        """
        Synchronize design documents with the database.

        Bundle ``.js`` design document templates and upload documents whose
        version is higher than the remote version.

        :param raise_errors: Error handling level for bundling.
        :param auth: Optional ``(username, password)`` credentials tuple.
        """
        if not self.templates_dir.exists():
            print(f"Templates directory {self.templates_dir} does not exist.")
            return

        if not self._db_name:
            print("No database name given.")
            return

        headers = self._change_auth_headers(auth=auth, auth_exception=True)

        for file_path in (
            f for f in self.templates_dir.glob("*.js") if not f.name.endswith(".test.js")
        ):
            if not file_path.is_file():
                continue
            # Delegate bundling and metadata extraction to the Bundler class
            ddoc: CouchDBBundler = CouchDBBundler()
            ddoc.bundle_file(file_path=file_path, raise_errors=0)

            doc_url = f"{self.base_url}/{self._db_name}/{ddoc.document_name}"
            rev = None
            remote_version = 0

            # Check existing document in CouchDB
            try:
                req = Request(doc_url, headers=headers, method="GET")
                code, doc_data, resp_headers = self._send_request_with_retry(req)
                print("1:", code, doc_url)
                doc_data = json.loads(doc_data) if isinstance(doc_data, str) else doc_data
                rev = doc_data.get("_rev")
                remote_version = int(doc_data.get("version", 0))
            except HTTPError as e:
                if e.code != 404:
                    print(f"Sync ddoc: Error fetching {ddoc.document_name}: {e.code} - {e.reason}")
                    continue
            except URLError as e:
                print(f"Sync ddoc: Network error connecting to CouchDB: {e.reason}")
                return

            if ddoc.version <= remote_version:
                print(
                    f"Sync ddoc: Skipping {file_path.name}: Local version ({ddoc.version}) "
                    "is up-to-date."
                )
                continue

            if rev:
                payload = json.loads(ddoc.sourcecode)
                payload["_rev"] = rev
                data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
                # data = json.dumps(payload)
            else:
                data = ddoc.sourcecode.encode("utf-8")

            # Upload / Update document using admin auth
            try:
                req = Request(doc_url, data=data, headers=headers, method="PUT")
                self._send_request_with_retry(req)
                action = "Updated" if rev else "Created"
                print(
                    f"Sync ddoc: Successfully {action} {ddoc.document_name} "
                    f"to version {ddoc.version}."
                )
            except HTTPError as e:
                print(
                    f"Sync ddoc: Failed to sync {file_path.name}: {e.code} - "
                    f"{e.read().decode('utf-8')}"
                )
            except URLError as e:
                print(f"Sync ddoc: Network error during sync: {e.reason}")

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
        state=1
        user_id = user["user_id"]
        headers = self._change_auth_headers(auth=auth)
        user_url = f"{self._server_url}/_users/{user_id}"
        data = json.dumps(user, ensure_ascii=False, indent=2).encode("utf-8")

        req = Request(user_url,data=data, headers=headers, method="Put")
        status_code, user_data, _resp_headers = self._send_request_with_retry(req)
        if status_code == 200:
            state = 0
        return state 

    @staticmethod
    def is_valid_couchdb_dbname(db_name: str) -> bool:
        """
        Validate a candidate CouchDB database name.

        Check that ``db_name`` is a non-empty string matching
        ``COUCHDB_DB_NAME_PATTERN``.

        :param db_name: Candidate database name.
        :returns: True if ``db_name`` matches ``COUCHDB_DB_NAME_PATTERN``, False otherwise.
        """
        if not isinstance(db_name, str) or not db_name:
            return False
        return COUCHDB_DB_NAME_PATTERN.match(db_name) is not None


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
        "couchdb_client.rst",
        # "couchdb_manager.rst",
        # "couchdb_manager_admin.rst",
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
