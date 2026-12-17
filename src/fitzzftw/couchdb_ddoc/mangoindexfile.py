# File: src/fitzzftw/couchdb_ddoc/indexfile.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
indexfile
===============================


Modul indexfile documentation
"""

import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from fitzzftw.couchdb_ddoc.couchdb_bundler import (
    _CODE_MARKER,
    _COUCHDB_METADATA_PATTERN,
)
from fitzzftw.couchdb_ddoc.query import Query

# Raise errors option bitmasks
NO_ERRORS = 0
STRICT_NAME = 1



class MangoIndexFile:
    """
    Read and parse a CouchDB Mango index file with metadata and JavaScript code.
    """

    __slots__ = (
        "_file_path",
        "_metadata",
        "_sourcecode",
        "_code_lines",
        "_raise_errors",
    )

    def __init__(
        self, 
        filepath: str | Path, 
        raise_errors: int = NO_ERRORS
    ) -> None:
        """
        Initialize the reader and load metadata and source code from the file.

        :param filepath: Path to the Mango index file.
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
    def filename(self) -> str:
        """
        Return the base file name of the Mango index source file **(ro)**.

        :returns: Name part of ``self._file_path``.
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
            self._code_lines.append(js_line)
        self._sourcecode = "".join(self._code_lines)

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
        self.check_strict_name()

    # !SECTION - intern Methodes
    # SECTION - Dundermethodes
    def __repr__(self) -> str:
        """Return a string representation showing the class name and file path.

        :returns: Formatted representation string with the file path.
        """
        return (
            f"<{self.__class__.__name__}(file={self._file_path.as_posix()}) >"
        )

    #!SECTION - Dundermethodes


class MangoIndex:
    """Represent a CouchDB Mango index definition loaded from a JSON string."""

    __slots__ = ("_source")
    def __init__(self, source:str) -> None:
        """Load the Mango index JSON data and remove the queries section.

        :param source: JSON string containing the Mango index definition.
        :raises json.JSONDecodeError: If ``source`` is not valid JSON.
        :raises KeyError: If ``"queries"`` is missing from the parsed JSON data.
        """
        self._source:dict[str,Any] = json.loads(source)
        del self._source["queries"]

    @property
    def source_dom(self) -> dict[str, Any]:
        """Return the parsed source dictionary (**ro**).

        :returns: Parsed source mapping without the ``"queries"`` key.
        """
        return self._source

    def requests(self) -> list[dict[str, Any]]:
        """Build Mango index creation request payloads from the source data.

        :raises KeyError: If required keys (``"indices"``, ``"def"``, ``"ddoc"``,
            ``"name"``, or ``"type"``) are missing.
        :returns: List of request dictionaries for creating indexes.
        """
        indices: list[dict] = self._source["indices"]
        requests:list[dict] = []
        for index in indices: 
            req = {
                "index": index["def"],
                "ddoc": self._source["ddoc"],
                "name": index["name"],
                "type": index["type"]
            }
            partial_ = self._source.get("partitioned")
            if partial_:
                req["partitioned"] = partial_
            requests.append(req)
        return requests

    def same_version(self, response:dict[str,Any])->bool:
        """Check whether a CouchDB index response matches a local index definition.

        :param response: Index description dictionary returned by CouchDB.
        :returns: ``True`` if a matching index has the same definition, ``False`` otherwise.
        """
        ret = True
        index_name:str|None = response.get("name")
        if index_name is None:
            return False
        local_requests = self.requests()
        if not local_requests:
            return False
        local_idx:dict[str,Any]|None = next(
            (idx for idx in local_requests 
             if idx["name"] == index_name),
             None)
        if not local_idx:
            return False
        for key in ["index", "ddoc", "type"]:
            ret = local_idx.get(key) == response.get(key)
            if not ret:
                return ret
        if "partitioned" in local_idx:
            ret:bool = local_idx.get("partitioned") == response.get("partitioned")
        return ret

    def __repr__(self)->str:
        """
        Return a formatted string representation with the configured index names.

        :returns: Summary string listing the index names from ``self._source``.
        """
        indices: list[str] = [k.get("name") for k in self._source.get("indices", [])]
        ret: str = f'<{self.__class__.__name__}(indices: [{", ".join(indices)!r}] )>'
        return ret

class MangoQuery:
    """
    Build and expose CouchDB Mango query payloads from a JSON definition.
    """

    __slots__ = ("_source", "_queries", "_prefix", "_variables",)
    optionalkeys = [
        "limit",
        "skip",
        "sort",
        "fields",
        "allow_fallback",
        "conflicts",
        "r",
        "update",
        "stable",
        "execution_stats",
    ]
    """Optional CouchDB Mango query keys copied when present."""

    sep:str="!"
    """Separator character used when building prefixed query names."""

    def __init__(self, source: str, prefix:str) -> None:
        """
        Load query definitions from JSON and build request payloads.

        :param source: JSON string containing query and index definitions.
        :param prefix: Prefix string stored on the instance.
        :raises json.JSONDecodeError: If ``source`` is not valid JSON.
        :raises KeyError: If ``"indices"`` or ``"queries"`` is missing.
        """
        self._prefix = prefix
        self._source: dict[str, Any] = json.loads(source)
        del self._source["indices"]
        self._variables:dict[str,dict[str,str]]
        self._requests()

    # SECTION - Properties

    @property
    def prefix(self) -> str:
        """
        Configured prefix string **(ro)**.

        :returns: Prefix string passed during initialization.
        """
        return self._prefix 

    #DOC - change
    @property
    def queries(self) -> dict[str, Any]:
        """
        Return a deep copy of the built Mango query payloads **(ro)**.

        :returns: Mapping from query name to query request dictionary.
        """
        return deepcopy(self._queries)

    # !SECTION - Properties
    # SECTION - intern Methodes

    def _requests(self) -> None:
        """
        Build query request dictionaries for each entry in the source data.

        :raises KeyError: If required keys (``"queries"``, ``"selector"``,
            ``"name"``, ``"ddoc"``, or ``"indexname"``) are missing.
        """
        self._queries:dict[str,dict[str,Any]] ={}
        queries:list[dict[str,Any]] = self._source["queries"]
        for query in queries:
            req: dict[str, Any] = {"selector": query["selector"]}
            for key in self.optionalkeys:
                if key in query:
                    req[key] = query[key]
            if "use_index" in query:
                req["use_index"] = [self._source["ddoc"], query["indexname"]]
            # self._queries[f"{self._prefix}{self.sep}{query['name']}"] = req
            self._queries[f"{query['name']}"] = req

    # !SECTION - intern Methodes
    # SECTION - Dundermethodes

    def __contains__(self, item:str) -> bool:
        """
        Check whether a query name exists in the built queries.

        :param item: Query name key to look up.
        :returns: ``True`` if ``item`` is present, ``False`` otherwise.
        """
        return item in self._queries

    def __getitem__(self, key:str) -> Any:
        """
        Return a deep copy of the query payload for ``key``.

        :param key: Query name key to retrieve.
        :raises KeyError: If ``key`` is not in the built queries.
        :returns: Deep copy of the matching query dictionary.
        """
        return deepcopy(self._queries[key])

    def __len__(self)->int:
        """
        Return the number of built query definitions.

        :returns: Total count of stored queries.
        """
        return len(self._queries)

    def __repr__(self) -> str:
        """
        Return a readable representation listing all query names.

        :returns: Formatted representation string with query names.
        """
        return f"{self.__class__.__name__}({', '.join(self._queries.keys())})"

    # !SECTION - Dundermethodes


class MangoQueriesContainer:
    """
    Store and look up ``MangoQuery`` instances keyed by prefix.
    """

    __slots__ = ("_source", "_queries", "_prefix")
    sep: str = "!"
    """Separator character used between prefix and query name."""

    def __init__(self) -> None:
        """
        Initialize an empty container for ``MangoQuery`` objects.
        """
        self._queries:dict[str, MangoQuery]={}

    #SECTION - Properties
    #DOC - change
    @property
    def queries(self):
        """
        Return a deep copy of all queries keyed by ``prefix!name`` **(ro)**.

        :returns: Mapping of prefixed query keys to query payload dictionaries.
        """
        ret = {}
        for prefix, query in self._queries.items():
            for name, values in query.queries.items():
                ret[f"{prefix}{self.sep}{name}"] = values
        # return {f"{prefix}{self.sep}{name}": values
        #     for name, values in query.queries.items()
        #     for prefix, query in self._queries.items()
        # }
        return deepcopy(ret)

    # !SECTION - Properties
    #SECTION - public Methodes
    def add(self, query:MangoQuery) -> None:
        """
        Register a ``MangoQuery`` instance under its prefix.

        :param query: Query collection instance to add.
        :raises ValueError: If ``query.prefix`` is empty.
        """
        prefix:str = query.prefix
        if not prefix:
            raise ValueError('Query has to have a prefix!')
        self._queries[f"{prefix}"] = query
        print("Addeed query, now:", self._queries)

    def find(self, queryname:str)->list[str]:
        """
        Find all stored prefixes that contain a given query name.

        :param queryname: Query name to search for.
        :returns: List of matching prefix strings.
        """
        ret:list[str] = []
        for prefix, query in self._queries.items():
            if queryname in query:
                ret.append(prefix)
        return ret

    # !SECTION - public Methodes
    #SECTION - Dundermethodes
    def __contains__(self, key) -> bool:
        """
        Check whether a combined ``prefix!name`` key exists.

        :param key: Combined key string formatted as ``prefix!name``.
        :type key: str
        :raises ValueError: If ``key`` does not contain the separator character.
        :raises KeyError: If the prefix is not in the container.
        :returns: ``True`` if the query name exists under the prefix, ``False`` otherwise.
        """
        key, name = key.split(self.sep)
        return name in self._queries[key]

    def __getitem__(self, key: str) -> Query:
        """
        Return a ``Query`` instance built from a deep copy of a stored query.

        :param key: Combined key string formatted as ``prefix!name``.
        :raises ValueError: If ``key`` does not contain the separator character.
        :raises KeyError: If the prefix or query name does not exist.
        :returns: ``Query`` object initialized from the selected query payload.
        """
        key, name = key.split(self.sep)
        return Query(deepcopy(self._queries[key].queries[name]))

    def __len__(self) -> int:
        """
        Return the number of registered query prefixes.

        :returns: Count of stored ``MangoQuery`` entries.
        """
        return len(self._queries)

    def __repr__(self) -> str:
        """
        Return a readable representation listing all registered prefixes.

        :returns: Formatted representation string with prefix keys.
        """
        return f"{self.__class__.__name__}({', '.join(self._queries.keys())})"

    # !SECTION - Dundermethodes


# json.dump("",Path(".").open(), ensure_ascii=False, indent=2, sort_keys=True)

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
        # "mango-index.rst",
        # "mango-query.rst",
        # "query-mango.rst",
        "mangoindexfile.rst",
        # "mangoqdebug.rst"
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
