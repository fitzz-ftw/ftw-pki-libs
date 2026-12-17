# File: src/fitzzftw/couchdb_ddoc/query.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
query
===============================


Parameterized query templates and placeholder substitution for CouchDB queries.

This module provides helpers to scan query dictionaries for typed
``%#name:type#%`` placeholders, validate allowed and non-conflicting
variable types, and substitute runtime values into a deep copy of a
query template.
"""

import re
from copy import deepcopy
from pathlib import Path
from typing import Any

ALLOWED_VAR_TYPES = ("list", "str", "None", "int", "float", "real", "number")
"""
Tuple of variable type names permitted in query placeholders.
"""
VAR_RE = re.compile(r"%#(?P<name>[a-zA-Z0-9_]+):?(?P<type>[a-zA-Z]*)#%")
"""
Compiled regular expression matching typed placeholder tokens in strings.

Captures the variable ``name`` and an optional ``type`` suffix inside
``%#...#%`` markers.
"""
VAR_SUBST_RE = re.compile(r"(%#[a-zA-Z0-9_]+:?[a-zA-Z]*#%)")
"""
Compiled regular expression matching full placeholder tokens for string replacement.
"""


def extract_vars(
    node: str | list | dict,
    *,
    allowed_types: tuple[str, ...] = ALLOWED_VAR_TYPES,
    regexfun=VAR_RE.finditer,
) -> dict[str, str]:
    """Extract variable name and type mappings from a query structure.

    :param node: Query value structure to scan for variable placeholders.
    :param allowed_types: Allowed variable type names.
    :param regexfun: Callable returning matches for variable placeholders in strings.
    :type regexfun: typing.Callable[[str], typing.Iterator[re.Match[str]]]
    :raises ValueError: If a variable uses an unsupported type or conflicting types.
    :returns: Mapping of variable names to their type names.
    """    
    found: dict[str, str] = {}

    def _walk(item: Any) -> None:
        """
        Recursively traverse a query structure and collect variable types.

        :param item: Current node (string, list, dict, or other value) being inspected.
        :raises ValueError: If a placeholder uses a disallowed or conflicting type.
        """
        if isinstance(item, str):
            for match in regexfun(item):
                name = match.group("name")
                var_type = match.group("type")
                var_type = var_type if var_type else "None"
                if var_type not in allowed_types:
                    raise ValueError(f"Unsupported variable type '{var_type}' for '{name}'")
                if name in found and found[name] != var_type:
                    raise ValueError(f"Conflicting types for '{name}': {found[name]} vs {var_type}")
                found[name] = var_type
        elif isinstance(item, list):
            for sub in item:
                _walk(sub)
        elif isinstance(item, dict):
            for sub in item.values():
                _walk(sub)

    _walk(node)
    return found


class Query:
    """
    Hold a parameterized query template and substitute typed values.
    """

    __slots__ =("_query", "_vars")
    def __init__(self, query:dict[str,dict[str,Any]]) -> None:
        """Initialize the query template and extract its declared variables.

        :param query: Query definition dictionary containing placeholders.
        :raises ValueError: If variable definitions in ``query`` are invalid.
        """

        self._query:dict[str,Any] = query 
        self._vars: dict[str, str] = extract_vars(self._query)

    #SECTION - Properties
    @property
    def vars(self) -> dict[str, str]:
        """
        Return the mapping of extracted variable names to types **(ro)**.

        :returns: Dictionary mapping variable names to their type strings.
        """
        return self._vars
    # !SECTION - Properties
    #SECTION - public Methodes
    def fill(self, entries:dict[str,Any]) -> dict[str, Any]:
        """
        Substitute variable values into a copy of the query template.

        :param entries: Mapping from variable names to replacement values.
        :raises KeyError: If ``entries`` keys do not match extracted variable names.
        :raises Exception: If a variable has an unknown type during replacement.
        :returns: Query structure with replaced variable values.
        """
        if not self._vars.keys() == entries.keys():
            raise KeyError("Variables name missmatch!")
        node = deepcopy(self._query)
        regexfun = VAR_RE.finditer

        def _walk(node: Any, prev: Any = None) -> Any:
            """Walk from root to leaf while passing parent node as prev."""
            if isinstance(node, str):
                item = node
                for match in regexfun(item):
                    name = match.group("name")
                    var_type = match.group("type")
                    var_type = var_type if var_type else "None"
                    match var_type:
                        case "list":
                            self._replace_list(entries[name], prev, name)
                        case "None":
                            self._replace_none(entries[name], prev, name)
                        case "int":
                            self._replace_int(entries[name], prev, name)
                        case "float"|"real":
                            self._replace_float(entries[name], prev, name)
                        case "number":
                            self._replace_number(entries[name], prev, name)
                        case _:
                            raise Exception(f"Not a valid type: {var_type}")

            if isinstance(node, dict):
                return {
                    key: _walk(val, node)
                    for key, val in node.items()
                }
            if isinstance(node, list):
                return [_walk(item, node) for item in node]
            return node
        _walk(node)
        return node
    # !SECTION - public Methodes
    #SECTION - intern Methodes
    def _replace_float(self, value: str, variable: dict[str, Any], name: str) -> None:
        """Replace matching placeholder entries in ``variable`` with a ``float``.

        :param value: Value converted to ``float``.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        """
        for key, val in variable.items():
            if name in val:
                variable[key] = float(value)

    def _replace_int(self, value: str, variable: dict[str, Any], name: str) -> None:
        """
        Replace matching placeholder entries in ``variable`` with an ``int``.

        :param value: Value converted to ``int``.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        """
        for key, val in variable.items():
            if name in val:
                variable[key] = int(value)

    def _replace_list(self, value: list, variable: dict[str, Any], name: str) -> None:
        """
        Replace matching placeholder entries in ``variable`` with a ``list`` copy.

        :param value: Sequence or iterable copied into a new ``list``.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        """
        for key, val in variable.items():
            if name in val:
                variable[key] = list(value)

    def _replace_none(self, value: str, variable: dict[str, Any], name:str) -> None:
        """
        Substitute matching placeholder strings in ``variable`` using regex.

        :param value: Replacement string passed to ``VAR_SUBST_RE.sub``.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        """
        for key, val in variable.items():
            if name in val:
                variable[key]=VAR_SUBST_RE.sub(value, val)

    def _replace_number(self, value: str, variable: dict[str, Any], name: str) -> None:
        """
        Replace matching placeholder entries as ``int`` or ``float``.

        :param value: Numeric value or string to convert.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        """
        if isinstance(value, int):
            self._replace_int(value, variable, name)
        else:
            self._replace_float(value, variable, name)

    def _replace_string(self, value: str, variable: dict[str, Any], name: str) -> None:
        """
        Substitute matching placeholder strings in ``variable`` with a ``str``.

        :param value: Replacement string passed to ``VAR_SUBST_RE.sub``.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        :returns: ``None``.
        """
        for key, val in variable.items():
            if name in val:
                variable[key] = str(VAR_SUBST_RE.sub(value, val))

    # !SECTION - intern Methodes
    #SECTION - Dundermethodes
    def __repr__(self) -> str:
        """
        Return a string representation containing the query definition.

        :returns: Formatted representation string with ``self._query``.
        """
        return f"{self.__class__.__name__}( {repr(self._query)} )"
    # !SECTION - Dundermethodes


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
        "query.rst",
        "query-mango.rst"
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
