# File: src/fitzzftw/couchdb_ddoc/nouveauindexfile.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
nouveauindexfile
===============================


Parsing, query templating, and bundling helpers for CouchDB Nouveau index files.

Provides variable extraction and substitution for Nouveau queries, boolean
query expression builders, file readers for Nouveau index and JavaScript source
files, and bundlers for design documents and Nouveau queries.
"""

import re
from copy import deepcopy
from json import dumps, loads
from pathlib import Path
from typing import Any, DefaultDict, cast

from fitzzftw.couchdb_ddoc.couchdb_bundler import (
    _CODE_MARKER,
    _COUCHDB_METADATA_PATTERN,
    _IMPORT_PATTERN,
    _VERSION_PATTERN,
)

ALLOWED_VAR_TYPES = ("list", "str","string", "None","integer", "int", "float", "real", "number")
"""
Tuple of variable type names permitted in Nouveau query placeholders.
"""
VAR_RE = re.compile(r"\$%(?P<name>[a-zA-Z0-9_]+):?(?P<type>[a-zA-Z]*)%")
"""
Compiled regular expression matching typed Nouveau variable placeholders.
"""
VAR_SUBST_RE = re.compile(r"(\$%[a-zA-Z0-9_]+:?[a-zA-Z]*%)")
"""
Compiled regular expression matching full Nouveau placeholder tokens for substitution.
"""
INDEX_FUN_RE=re.compile(r"\"index\"\s*:\s*(?P<func>\w+\(\w*?\))")
"""
Compiled regular expression matching an inline ``index`` function call in JSON-like lines.
"""

# Raise errors option bitmasks
NO_ERRORS = 0
"""
Bitmask option indicating no strict validation errors are raised.
"""
STRICT_NAME = 1
"""
Bitmask option requiring metadata names to match the file stem.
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
        Recursively walk a query structure and collect placeholder variable types.

        :param item: Current node being scanned for variable placeholders.
        :raises ValueError: If a placeholder uses an unsupported or conflicting type.
        """
        # print("Walk:",item, "\n")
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

def escape(text:str)->str:
    """
    Escape special Lucene/Nouveau query syntax characters in a string.

    :param text: Input string to escape.
    :returns: Escaped string safe for query expressions.
    """
    esclist=["+", "-", 
             "&&", "||", "!", 
             "(", ")", 
             "{", "}", 
             "[", "]", 
             "^", '"', "~", 
             "*", "?", ":", 
             "\\", "/",
             ]
    for item in esclist:
        text = text.replace(f"{item}", f"\\{item}")
    return text


def logicdict(value:dict):
    """
    Convert a boolean logic mapping into a list of query clauses.

    .. note::
        ``value`` and the return value have no type annotations in the signature.

    :param value: Dictionary mapping ``"AND"``, ``"OR"``, or ``"NOT"`` to operands.
    :raises KeyError: If any key is not ``"AND"``, ``"OR"``, or ``"NOT"``.
    :returns: List of formatted clause strings or nested lists.
    """
    ret_list=[]
    for key, item in value.items():
        match key:
            case "AND":
                ret_list.append(andfun(item))
            case "OR":
                ret_list.append(orfun(item))
            case "NOT":
                ret_list.append(notfun(item))
            case _:
                raise KeyError(f"Key {key} is not allowed here! "
                               "Only: 'AND'|'OR'|'NOT'")    
    return ret_list


def andfun(value: dict| list | tuple | str) -> str|list:
    """
    Build a conjunction (``AND``) expression from a string, sequence, or logic dict.

    :param value: Operand or collection of operands to combine with ``AND``.
    :raises ValueError: If the resulting collection or string is empty.
    :raises TypeError: If ``value`` has an unsupported type.
    :returns: Formatted conjunction string or intermediate list.
    """
    if isinstance(value, dict):
        value = logicdict(value)
    if isinstance(value, tuple):
        value = list(value)
    if isinstance(value, list) and len(value)>1:
        ret = f"({' AND '.join(value)})"
    elif isinstance(value, list) and value:
        ret = f" +{value[0]} "
    elif isinstance(value, str) and value:
        ret= f" +{value} "
    elif not value:
        raise ValueError("List is empty!")
    else:
        raise TypeError(f"Type {type(value)} not suported yet!")
    return ret.replace("  "," ").replace(" )",")")


def orfun(value:list|tuple|str)-> str:
    """
    Build a disjunction (``OR``) expression from a dict, list, tuple, or string.

    .. note::
        ``dict`` is handled at runtime but is not listed in the ``value`` type annotation.

    :param value: Operand or collection of operands to combine with ``OR``.
    :raises ValueError: If the resulting collection or string is empty.
    :raises TypeError: If ``value`` has an unsupported type.
    :returns: Formatted disjunction string.
    """
    if isinstance(value, dict):
        value = logicdict(value)
    if isinstance(value, tuple):
        value = list(value)
    if isinstance(value, list) and len(value) > 1:
        ret = f"({' OR '.join(value)})"
    elif isinstance(value, list) and value:
        ret = f" {value[0]} "
    elif isinstance(value, str) and value:
        ret = f" {value} "
    elif not value:
        raise ValueError("List is empty!")
    else:
        raise TypeError(f"Type {type(value)} not suported yet!")
    return ret.replace("  ", " ").replace(" )", ")")


def notfun(value: list | tuple | str) -> str:
    """
    Build a negation (``NOT``) expression from a dict, list, tuple, or string.

    .. note::
        ``dict`` is handled at runtime but is not listed in the ``value`` type annotation.

    :param value: Operand or collection of operands to negate.
    :raises ValueError: If the resulting collection or string is empty.
    :raises TypeError: If ``value`` has an unsupported type.
    :returns: Formatted negation string.
    """
    if isinstance(value, dict):
        value = logicdict(value)
    if isinstance(value, tuple):
        value = list(value)
    if isinstance(value, list) and len(value) > 0:
        ret = f" NOT ({' '.join(value)}) "
    elif isinstance(value, list) and value:
        ret = f" -{value[0]} "
    elif isinstance(value, str) and value:
        # ret = f" -{value} "
        ret = f" NOT ({value}) "
    elif not value:
        raise ValueError("List is empty!")
    else:
        raise TypeError(f"Type {type(value)} not suported yet!")
    return ret.replace("  ", " ").replace(" )", ")")

class NouveauQuery:
    """
    Hold a parameterized query template and substitute typed values.
    """

    __slots__ = ("_query", "_vars")

    def __init__(self, query: dict[str, dict[str, Any]]) -> None:
        """Initialize the query template and extract its declared variables.

        :param query: Query definition dictionary containing placeholders.
        :raises ValueError: If variable definitions in ``query`` are invalid.
        """

        self._query: dict[str, Any] = query
        self._vars: dict[str, str] = extract_vars(self._query)

    # SECTION - Properties
    @property
    def vars(self) -> dict[str, str]:
        """
        Return the mapping of extracted variable names to types **(ro)**.

        :returns: Dictionary mapping variable names to their type strings.
        """
        return self._vars

    # !SECTION - Properties
    # SECTION - public Methodes
    def fill(self, entries: dict[str, Any]) -> dict[str, Any]:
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
                        case "int"|"integer":
                            self._replace_int(entries[name], prev, name)
                        case "float" | "real":
                            self._replace_float(entries[name], prev, name)
                        case "number":
                            self._replace_number(entries[name], prev, name)
                        case _:
                            raise Exception(f"Not a valid type: {var_type}")

            if isinstance(node, dict):
                return {key: _walk(val, node) for key, val in node.items()}
            if isinstance(node, list):
                return [_walk(item, node) for item in node]
            return node

        _walk(node)
        return node

    # !SECTION - public Methodes
    # SECTION - intern Methodes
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

    def _replace_none(self, value: str, variable: dict[str, Any], name: str) -> None:
        """
        Substitute matching placeholder strings in ``variable`` using regex.

        :param value: Replacement string passed to ``VAR_SUBST_RE.sub``.
        :param variable: Parent dictionary containing placeholder entries.
        :param name: Variable name to match inside entry values.
        """
        for key, val in variable.items():
            if name in val:
                variable[key] = VAR_SUBST_RE.sub(value, val)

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
    # SECTION - Dundermethodes
    def __repr__(self) -> str:
        """
        Return a string representation containing the query definition.

        :returns: Formatted representation string with ``self._query``.
        """
        return f"{self.__class__.__name__}( {repr(self._query)} )"

    # !SECTION - Dundermethodes


class NouveauIndexFile:
    """
    Read and parse a CouchDB Nouveau index file with metadata and JavaScript code.
    """

    __slots__ = (
        "_file_path",
        "_metadata",
        "_sourcecode",
        "_code_lines",
        "_raise_errors",
        "_version",
    )

    def __init__(self, filepath: str | Path, raise_errors: int = NO_ERRORS) -> None:
        """
        Initialize the reader and load metadata and source code from the file.

        :param filepath: Path to the Nouveau index file.
        :param raise_errors: Bitmask flags that control error checks.
        :raises ValueError: If the code marker is missing or a strict name check fails.
        :raises OSError: If the file cannot be read.
        """
        self._sourcecode: str = ""
        self._file_path: Path = Path(filepath)
        self._code_lines: list[str] = []
        self._metadata: dict[str, str] = {}
        self._raise_errors: int = raise_errors
        self._read_file()

    # SECTION - Properties

    @property
    def filename(self):
        """
        Return the file name of the Nouveau index file **(ro)**.

        .. note::
            No return type annotation is present on ``filename`` in the signature.

        :returns: Name portion of ``self._file_path``.
        """
        return self._file_path.name

    @property
    def has_sourcecode(self) -> bool:
        """
        Check whether extracted source code is available **(ro)**.

        :returns: ``True`` if source code is not empty, ``False`` otherwise.
        """
        return len(self._sourcecode) > 0

    @property
    def metadata(self) -> dict[str, str]:
        """
        Dictionary of extracted JSDoc metadata **(ro)**.

        :returns: Mapping of metadata keys to their string values.
        """
        return self._metadata

    @property
    def sourcecode(self) -> str:
        """
        Processed source code string **(ro)**.

        :returns: Extracted source code text.
        """
        return self._sourcecode

    # !SECTION - Properties
    # SECTION - public Methodes
    def check_strict_name(self) -> None:
        """
        Validate the file stem against metadata names when strict checking is active.

        :raises ValueError: If no name key is present or the file stem does not match.
        """
        if not (self._raise_errors & STRICT_NAME):
            return

        check_value: str = ""
        if "design-doc" in self._metadata:
            check_value = self._metadata["design-doc"]
        elif "view-name" in self._metadata:
            check_value = self._metadata["view-name"]
        elif "function" in self._metadata:
            check_value = self._metadata["function"]
        elif "index" in self._metadata:
            check_value = self._metadata["index"]
        else:
            raise ValueError("No name in file.")

        check_value = check_value.replace("_design/", "")
        if self._file_path.stem != check_value:
            raise ValueError("Namemissmatch")

    #!SECTION - public Methodes
    # SECTION - intern Methodes
    def _read_code(self, js_source: str) -> None:
        """
        Extract the object literal lines for the design document from JavaScript code.

        :param js_source: Raw JavaScript section after the code marker.
        :raises IndexError: If ``"design-doc"`` metadata does not contain ``"/"``.
        """
        js_code: str = js_source.strip()

        ddoc_name: str = self.metadata.get("design-doc", "")
        ddoc: str = ddoc_name.split("/", 1)[1]
        search_patern: str = rf"const\s+{ddoc}\s*=\s*(?P<line>{{.*$)"
        doc_found = False

        for js_line in js_code.splitlines():
            if not doc_found:
                dmatch: re.Match[str] | None = re.match(search_patern, js_line)
                if dmatch:
                    self._code_lines = [
                        dmatch.group("line"),
                    ]
                    doc_found = True
                    continue
            if "ddocVersion" in js_line:
                js_line = js_line.replace("ddocVersion", f"{self._version}")
            if "index" in js_line:
                # print("index found")
                m = INDEX_FUN_RE.search(js_line)
                if m:
                    f = m.group("func")
                    js_line = js_line.replace(f, f'"{f}"')
            self._code_lines.append(js_line)
        all_source = loads("".join(self._code_lines))
        # all_source = "".join(self._code_lines)
        # print(all_source)
        if "nouveau" in all_source:
            # print("nouveau found")
            del all_source["nouveau"]
        self._sourcecode = dumps(all_source, ensure_ascii=False,indent=2)

    def _read_file(self) -> None:
        """
        Read the file, split header and code sections, and parse both parts.

        :raises ValueError: If the code marker is missing or a strict name check fails.
        :raises OSError: If reading the file fails.
        """
        content: str = self._file_path.read_text(encoding="utf-8")
        if _CODE_MARKER in content:
            header, js_code = content.split(_CODE_MARKER, 1)
        else:
            raise ValueError(f"Code marker '{_CODE_MARKER}' not found in {self._file_path}")
        self._read_header(header)
        self._read_code(js_code)

    def _read_header(self, header: str) -> None:
        """
        Parse metadata entries from the header text and run strict name checks.

        :param header: Header text before the code marker.
        :raises ValueError: If strict name validation fails.
        :returns: ``None``.
        """
        for line in header.splitlines():
            match_meta: re.Match[str] | None = _COUCHDB_METADATA_PATTERN.search(line)
            if match_meta:
                key, value = match_meta.group("key"), match_meta.group("value").strip()
                self._metadata[key] = value
            match_version = _VERSION_PATTERN.search(line)
            if match_version:
                self._version = int(match_version.group("version"))

        self.check_strict_name()

    # !SECTION - intern Methodes
    # SECTION - Dundermethodes
    def __repr__(self) -> str:
        """Return a string representation showing the class name and file path.

        :returns: Formatted representation string with the file path.
        """
        return f"<{self.__class__.__name__}(file={self._file_path.as_posix()}) >"

    #!SECTION - Dundermethodes


class JSSourceFile:
    """
    Represents a JavaScript source file, parsing JSDoc metadata, imports, and exports.
    """

    __slots__ = (
        "_imports",
        "_file_path",
        "_metadata",
        "_sourcecode",
        "_visited",
        "_code_lines",
        "_exports",
        "_raise_errors",
        "_version",
    )

    def __init__(
        self, filepath: str | Path, visited_file: set[str], raise_errors: int = NO_ERRORS
    ) -> None:
        """Initializes a JSSourceFile instance and reads the source file.

        :param filepath: Path to the JavaScript source file.
        :param visited_file: Set of already visited file paths.
        :param raise_errors: Bitmask options for error raising.
        :raises ValueError: If the code marker is missing or name
                mismatch occurs under strict checks.
        """
        self._imports: DefaultDict[str, list[str]] = DefaultDict(list)
        self._exports: dict[str, str] = {}
        self._version: int = 0
        self._sourcecode: str = ""
        self._file_path: Path = Path(filepath)
        self._visited: set[str] = visited_file
        self._code_lines: list[str] = []
        self._visited.add(self._file_path.as_posix())
        self._metadata: dict[str, str] = {}
        self._raise_errors: int = raise_errors
        self._read_file()

    # SECTION - Properties
    @property
    def exports(self) -> dict[str, str]:
        """
        Dictionary of exported functions **(ro)**.
        """
        return self._exports

    @property
    def has_exports(self) -> bool:
        """
        True if exports exist, False otherwise **(ro)**.
        """
        return len(self._exports) > 0

    @property
    def has_imports(self) -> bool:
        """
        True if imports exist, False otherwise **(ro)**.
        """
        return len(self._imports) > 0

    @property
    def has_sourcecode(self) -> bool:
        """
        True if sourcecode exists, False otherwise **(ro)**.
        """
        return len(self._sourcecode) > 0

    @property
    def imports(self) -> DefaultDict[str, list[str]]:
        """
        Dictionary of imported modules and functions **(ro)**.
        """
        return self._imports

    @property
    def metadata(self) -> dict[str, str]:
        """
        Dictionary of extracted JSDoc metadata **(ro)**.
        """
        return self._metadata

    @property
    def sourcecode(self) -> str:
        """
        Processed source code string **(ro)**.
        """
        return self._sourcecode

    @property
    def version(self) -> int:
        """
        Design document or module version number **(ro)**.
        """
        return self._version

    # !SECTION - Properties

    # SECTION - public Methodes
    def check_strict_name(self):
        """
        Validates file name against metadata design-doc, view-name, or function under strict rules.

        :raises ValueError: If no name is found in metadata or name mismatch occurs.
        """
        if not (self._raise_errors & STRICT_NAME):
            return

        check_value: str = ""
        if "design-doc" in self._metadata:
            check_value = self._metadata["design-doc"]
        elif "view-name" in self._metadata:
            check_value = self._metadata["view-name"]
        elif "function" in self._metadata:
            check_value = self._metadata["function"]
        else:
            raise ValueError("No name in file.")

        check_value = check_value.replace("_design/", "")
        if self._file_path.stem != check_value:
            raise ValueError(f"Namemissmatch: {self._file_path.stem} != {check_value}")

    #!SECTION - public Methodes
    # SECTION - intern Methodes
    def _read_code(self, js_source: str) -> None:
        """
        Parses JavaScript source code and extracts exported functions or design document structures.

        :param js_source: The JavaScript source code string.
        """
        js_code: str = js_source.strip()
        ddoc: str = self.metadata.get("design-doc", "")
        if ddoc:
            self._read_design_doc(js_code=js_code, ddoc_name=ddoc)
            return
        parts = re.split(r"\b(?=export\s+?function\b)", js_code)

        findall_re: re.Pattern[str] = re.compile(
            # r"^export\s+function\s+?(?P<funname>[a-zA-Z_-]+?)\s*?(?P<code>\(.*?\)\s*{.*}$)",
            r"^export\s+function\s+?(?P<funname>[a-zA-Z_-]+?)\s*?(?P<code>\(.*?\)\s*{.*}$)",
            re.DOTALL | re.MULTILINE,
        )
        for part in parts:
            exports_found: list[Any] = findall_re.findall(part.strip())
            if exports_found:
                for funname, code in exports_found:
                    code = code.replace('"', '\\"')
                    self._exports[funname] = f"function{code}"
        self._sourcecode = ""

    def _read_design_doc(self, js_code: str, ddoc_name: str) -> None:
        """
        Processes design document source code, injecting version and substituting imports.

        :param js_code: JavaScript source code for the design document.
        :param ddoc_name: Name of the design document.
        """
        ddoc: str = ddoc_name.split("/", 1)[1]
        search_patern: str = rf"const\s+{ddoc}\s*=\s*(?P<line>{{.*$)"
        doc_found = False

        imports_strings: list[str] = []
        if self._imports:
            js_code = js_code.replace("{", "{{").replace("}", "}}")
        for ilist in self._imports.values():
            imports_strings.extend(ilist)
        imports_pattern: str = rf"(?P<signatur>(?P<funname>{'|'.join(imports_strings)})\s*\(.*\))"
        imports_re: re.Pattern[str] = re.compile(imports_pattern)
        for js_line in js_code.splitlines():
            if not doc_found:
                dmatch: re.Match[str] | None = re.match(search_patern, js_line)
                if dmatch:
                    self._code_lines = [
                        dmatch.group("line"),
                    ]
                    doc_found = True
                    continue
            if "ddocVersion" in js_line:
                js_line = js_line.replace("ddocVersion", f"{self.version}")
            imatch: re.Match[str] | None = imports_re.search(js_line)
            if imatch:
                js_line: str = js_line.replace(
                    f"{imatch.group('signatur')}", f'"{{{imatch.group("funname")}}}"'
                )
            self._code_lines.append(js_line)
        self._sourcecode = "".join(self._code_lines)

    def _read_file(self) -> None:
        """
        Reads a JS view file, extracts JSDoc metadata, and validates code markers.

        :raises ValueError: If the code marker is not found in the file.
        """
        content: str = self._file_path.read_text(encoding="utf-8")
        if _CODE_MARKER in content:
            header, js_code = content.split(_CODE_MARKER, 1)
        else:
            raise ValueError(f"Code marker '{_CODE_MARKER}' not found in {self._file_path}")
        self._read_header(header)
        self._read_code(js_code)

    def _read_header(self, header: str) -> None:
        """
        Parses metadata headers, import statements, and version definitions.

        :param header: Header string containing metadata and imports.
        """
        for line in header.splitlines():
            match_meta: re.Match[str] | None = _COUCHDB_METADATA_PATTERN.search(line)
            if match_meta:
                key, value = match_meta.group("key"), match_meta.group("value").strip()
                self._metadata[key] = value
            match_import: re.Match[str] | None = _IMPORT_PATTERN.search(line)
            if match_import:
                module_name: str | Any = match_import.group("module")
                functions: str | Any = match_import.group("imports")
                functionsl: list[str | Any] = [x.strip() for x in functions.split(",")]
                if module_name in self._imports:
                    self._imports[module_name].extend(functionsl)
                else:
                    self._imports[module_name] = functionsl
            match_version = _VERSION_PATTERN.search(line)
            if match_version:
                self._version = int(match_version.group("version"))
        keys = [k for k in self._imports.keys() if k.endswith("-stubs.js")]
        if keys:
            for key in keys:
                del self._imports[key]
        self.check_strict_name()

    # !SECTION - intern Methodes
    # SECTION - Dundermethodes
    def __repr__(self) -> str:
        """
        Return a string representation of the JavaScript source file instance.

        :returns: Summary string containing the POSIX file path and version.
        """
        return (
            f"{self.__class__.__name__}(file={self._file_path.as_posix()} version={self.version})"
        )

    #!SECTION - Dundermethodes


class CouchDBBundler:
    """
    Responsible exclusively for parsing JSDoc metadata and bundling ES6 JS files.
    """

    __slots__ = ("_imports", "_visited", "_ddoc", "_sourcecode")

    def __init__(self) -> None:
        """
        Initializes a CouchDBBundler instance.
        """
        self._imports: DefaultDict[str, list[str]] = DefaultDict(list)
        self._visited: set[str] = set()
        self._sourcecode: str = ""
        self._ddoc: JSSourceFile | None = None

    # SECTION - Properties
    @property
    def document_name(self) -> str:
        """
        Name of the design document **(ro)**.
        """
        assert self._ddoc is not None
        return self._ddoc._metadata.get("design-doc", "")

    @property
    def sourcecode(self) -> str:
        """
        Bundled and serialized source code string **(ro)**.
        """
        return self._sourcecode

    @property
    def version(self) -> int:
        """
        Version number of the design document **(ro)**.
        """
        return self._ddoc.version if self._ddoc else 0

    # !SECTION - Properties

    # SECTION - public Methodes
    def bundle_file(
        self, file_path: Path, raise_errors: int = NO_ERRORS
    ) -> tuple[dict[str, str], str]:
        """
        Reads a JS view file, extracts JSDoc metadata, and bundles all imports.

        :param file_path: Path to the main JavaScript file to bundle.
        :param raise_errors: Bitmask options for error raising.
        :returns: Tuple containing metadata dictionary and bundled JavaScript string.
        """
        file_ = JSSourceFile(
            filepath=file_path, visited_file=self._visited, raise_errors=raise_errors
        )
        if file_.has_sourcecode:
            self._ddoc = file_
        if not file_.has_imports:
            return file_.metadata, file_.sourcecode
        exports: dict[str, str] = {}
        for mod_files, _ in cast(JSSourceFile, self._ddoc).imports.items():
            mod_file: Path = file_path.parent / mod_files
            if mod_file in self._visited:
                continue
            file_ = JSSourceFile(
                filepath=mod_file, visited_file=self._visited, raise_errors=raise_errors
            )
            if file_.has_exports:
                exports.update(file_.exports)
        metadata: dict[str, str] = file_.metadata
        exports = {k: f"{v}".replace("\n", "\\n") for k, v in exports.items()}
        sourcecodes: str = cast(JSSourceFile, self._ddoc).sourcecode.format(**exports)
        
        sourcecode: dict[str,Any] = loads(sourcecodes)
        # Nur für Nouveauindexes
        if "queries" in sourcecode:
            del sourcecode["queries"]
            for key, value in sourcecode["nouveau"].items():
                value["index"] = str(VAR_SUBST_RE.sub(key, value["index"]))
        self._sourcecode = dumps(sourcecode, ensure_ascii=False, indent=2)  # .replace("\\n", "\n")
        bundled_js: str = self._sourcecode
        return metadata, bundled_js

    # !SECTION - public Methodes
    # SECTION - Dundermethodes
    def __repr__(self) -> str:
        """
        Return a string representation of the bundler instance.

        :returns: Summary string containing the document name and version.
        """
        return f"{self.__class__.__name__}(name={self.document_name} version={self.version})"

    #!SECTION - Dundermethodes

class CouchDBQueryBundler:
    """
    Responsible exclusively for parsing JSDoc metadata and bundling ES6 JS files.
    """

    __slots__ = ("_imports", 
                 "_visited", 
                 "_ddoc", 
                 "_sourcecode",
                 "_queries",)

    def __init__(self) -> None:
        """
        Initializes a CouchDBBundler instance.
        """
        self._imports: DefaultDict[str, list[str]] = DefaultDict(list)
        self._visited: set[str] = set()
        self._sourcecode: str = ""
        self._ddoc: JSSourceFile | None = None
        self._queries:list[NouveauQuery]=[]

    # SECTION - Properties
    @property
    def document_name(self) -> str:
        """
        Name of the design document **(ro)**.
        """
        assert self._ddoc is not None
        return self._ddoc._metadata.get("design-doc", "")

    @property
    def has_queries(self)->bool:
        """
        Check whether extracted Nouveau queries are available **(ro)**.

        :returns: ``True`` if at least one query was collected, ``False`` otherwise.
        """
        return len(self._queries) > 0

    @property
    def queries(self) -> list[NouveauQuery]:
        """
        Return the list of extracted ``NouveauQuery`` instances **(ro)**.

        :returns: Collected ``NouveauQuery`` objects.
        """
        return self._queries

    @property
    def sourcecode(self) -> str:
        """
        Bundled and serialized source code string **(ro)**.
        """
        return self._sourcecode

    @property
    def version(self) -> int:
        """
        Version number of the design document **(ro)**.
        """
        return self._ddoc.version if self._ddoc else 0

    # !SECTION - Properties

    # SECTION - public Methodes
    def bundle_file(
        self, file_path: Path, raise_errors: int = NO_ERRORS
    ) -> tuple[dict[str, str], str]:
        """
        Reads a JS view file, extracts JSDoc metadata, and bundles all imports.

        :param file_path: Path to the main JavaScript file to bundle.
        :param raise_errors: Bitmask options for error raising.
        :returns: Tuple containing metadata dictionary and bundled JavaScript string.
        """
        file_ = JSSourceFile(
            filepath=file_path, visited_file=self._visited, raise_errors=raise_errors
        )
        if file_.has_sourcecode:
            self._ddoc = file_
        if not file_.has_imports:
            return file_.metadata, file_.sourcecode
        exports: dict[str, str] = {}
        for mod_files, _ in cast(JSSourceFile, self._ddoc).imports.items():
            mod_file: Path = file_path.parent / mod_files
            if mod_file in self._visited:
                continue
            file_ = JSSourceFile(
                filepath=mod_file, visited_file=self._visited, raise_errors=raise_errors
            )
            if file_.has_exports:
                exports.update(file_.exports)
        metadata: dict[str, str] = file_.metadata
        exports = {k: f"{v}".replace("\n", "\\n") for k, v in exports.items()}
        sourcecodes: str = cast(JSSourceFile, self._ddoc).sourcecode.format(**exports)

        sourcecode: dict[str, Any] = loads(sourcecodes)
        # Nur für Nouveauindexes
        if "nouveau" in sourcecode:
            del sourcecode["nouveau"]
            for _key, value in sourcecode["queries"].items():
                self._queries.append(NouveauQuery(value))
                # value["index"] = str(VAR_SUBST_RE.sub(key, value["index"]))

        self._sourcecode = dumps(sourcecode, ensure_ascii=False, indent=2)  # .replace("\\n", "\n")
        bundled_js: str = self._sourcecode
        return metadata, bundled_js

    # !SECTION - public Methodes
    # SECTION - Dundermethodes
    def __repr__(self) -> str:
        """
        Return a string representation of the query bundler instance.

        :returns: Summary string containing the document name and version.
        """
        return f"{self.__class__.__name__}(name={self.document_name} version={self.version})"

    #!SECTION - Dundermethodes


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
        # "nouveauindexfile.rst",
        # "logic-funktions.rst",
        "nouveau-queries.rst",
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
