# File: src/fitzzftw/knowlage_db/couchdb_bundler.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
couchdb_bundler
===============================


Modul couchdb_bundler documentation
"""

import re
from json import dumps, loads
from pathlib import Path
from typing import Any, DefaultDict, Literal, cast

_IMPORT_PATTERN: re.Pattern[str] = re.compile(
    r'import\s+\{(?P<imports>[^}]+)\}\s+from\s+["\'](?P<module>[^"\']+)["\'];?'
    )

_COUCHDB_METADATA_PATTERN: re.Pattern[str] = re.compile(r'@couchdb-(?P<key>[\w-]+)\s+(?P<value>.+)')

_REMOVE_EXPORT_PATTERN: re.Pattern[str] = re.compile(r'\bexport\s+(async\s+)?function\b')

_VERSION_PATTERN: re.Pattern[str] = re.compile(r'\bconst\s+ddocVersion\s*?=\s*?(?P<version>\d+)')

_CODE_MARKER: str = "// --- COUCHDB_VIEW_CODE_START ---"

# Raise errors option bitmasks
NO_ERRORS = 0
STRICT_NAME = 1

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
        "_version"
    )
    def __init__(self, 
                 filepath:str|Path, 
                 visited_file:set[str], 
                 raise_errors:int=NO_ERRORS) -> None:
        """Initializes a JSSourceFile instance and reads the source file.

        :param filepath: Path to the JavaScript source file.
        :param visited_file: Set of already visited file paths.
        :param raise_errors: Bitmask options for error raising.
        :raises ValueError: If the code marker is missing or name 
                mismatch occurs under strict checks.
        """
        self._imports: DefaultDict[str,list[str]] = DefaultDict(list)
        self._exports: dict[str,str]={}
        self._version: int= 0
        self._sourcecode:str=""
        self._file_path:Path= Path(filepath)
        self._visited: set[str] = visited_file
        self._code_lines:list[str]=[]
        self._visited.add(self._file_path.as_posix())
        self._metadata:dict[str,str]={}
        self._raise_errors:int = raise_errors
        self._read_file()

    #SECTION - Properties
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
    def version(self)->int:
        """
        Design document or module version number **(ro)**.
        """
        return self._version
    # !SECTION - Properties

    #SECTION - public Methodes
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
    #SECTION - intern Methodes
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
                    code = code.replace('"','\\"')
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

    def _read_header(self, header:str) -> None:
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
        keys = [k for k in self._imports.keys() if k.endswith("-stubs.js") ]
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

    __slots__ = ("_imports",
                 "_visited",
                 "_ddoc",
                 "_sourcecode")
    def __init__(self) -> None:
        """
        Initializes a CouchDBBundler instance.
        """
        self._imports: DefaultDict[str,list[str]] = DefaultDict(list)
        self._visited:set[str] = set()
        self._sourcecode:str =""
        self._ddoc:JSSourceFile|None = None

    #SECTION - Properties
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
    def version(self)-> int:
        """
        Version number of the design document **(ro)**.
        """
        return self._ddoc.version if self._ddoc else 0
    # !SECTION - Properties

    #SECTION - public Methodes
    def bundle_file(self, 
                    file_path: Path,
                    raise_errors:int = NO_ERRORS) -> tuple[dict[str, str], str]:
        """
        Reads a JS view file, extracts JSDoc metadata, and bundles all imports.

        :param file_path: Path to the main JavaScript file to bundle.
        :param raise_errors: Bitmask options for error raising.
        :returns: Tuple containing metadata dictionary and bundled JavaScript string.
        """
        file_= JSSourceFile(filepath=file_path, 
                            visited_file=self._visited,
                            raise_errors=raise_errors)
        if file_.has_sourcecode:
            self._ddoc =file_
        if not file_.has_imports:
            return file_.metadata, file_.sourcecode
        exports:dict[str,str]= {}
        for mod_files, _ in cast(JSSourceFile,self._ddoc).imports.items():
            mod_file: Path = file_path.parent/mod_files
            if mod_file in self._visited:
                continue
            file_ = JSSourceFile(filepath=mod_file, 
                                 visited_file=self._visited,
                                 raise_errors=raise_errors)
            if file_.has_exports:
                exports.update(file_.exports)
        metadata: dict[str, str]=file_.metadata
        exports = {k: f'{v}'.replace("\n", "\\n") for k, v in exports.items()}
        sourcecodes: str = cast(JSSourceFile,self._ddoc).sourcecode.format(**exports)
        sourcecode:Any = loads(sourcecodes)
        self._sourcecode = dumps(sourcecode, ensure_ascii=False,indent=2) #.replace("\\n", "\n")
        bundled_js: str = self._sourcecode
        return metadata, bundled_js
    # !SECTION - public Methodes
    #SECTION - Dundermethodes
    def __repr__(self) -> str:
        """
        Return a string representation of the bundler instance.

        :returns: Summary string containing the document name and version.
        """
        return f"{self.__class__.__name__}(name={self.document_name} version={self.version})"

    #!SECTION - Dundermethodes

if __name__ == "__main__": # pragma: no cover
    from doctest import FAIL_FAST, TestResults, testfile
    
    be_verbose = False
    be_verbose = True
    option_flags:Literal[0]|Literal[1024] = 0
    option_flags = FAIL_FAST
    test_sum = 0
    test_failed = 0
    passed_files = 0
    # Pfad zu den dokumentierenden Tests
    testfiles_dir: Path = Path(__file__).parents[3] / "doc/source/devel"
    test_files: list[str] = [
        "couchdb_jssourcefile.rst",
        "couchdb_bundler.rst",
        # "debug.rst"
    ]
    for file in test_files:
        test_file: Path = testfiles_dir / file
        if test_file.exists():
            print(f"--- Running Doctest for {test_file.name} ---")
            doctestresult: TestResults = testfile(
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
        print(
            f"\nDocTests passed without errors, {test_sum} tests in {passed_files} "
            f"file{'s' if passed_files>1 else ''}.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
