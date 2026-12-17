# File: src/fitzzftw/couchdb_ddoc/programs.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
programs
===============================


Modul programs documentation
"""

import json
import traceback
from pathlib import Path

from fitzzftw.couchdb_ddoc.cli_parser import (
    sync_design_documents,
    to_file_parser,
    to_server_parser,
)
from fitzzftw.couchdb_ddoc.couchdb_bundler import STRICT_NAME, CouchDBBundler
from fitzzftw.couchdb_ddoc.mangoindexfile import MangoIndex, MangoIndexFile, MangoQuery


def bundle(template: Path ) -> CouchDBBundler:
    """
    Bundles a JavaScript design document template file.

    :param template: Path to the template file.
    :raises FileNotFoundError: If the template file does not exist.
    :returns: Configured CouchDBBundler instance.
    """
    if not template.is_file():
        raise FileNotFoundError(f"Template {template} does not exist.")
    ddoc: CouchDBBundler = CouchDBBundler()
    try:
        ddoc.bundle_file(file_path=template, raise_errors=STRICT_NAME)
    except Exception as e:
        traceback.print_exc()
        print("bundel:", type(e), e)
    return ddoc



def prog_bundle_to_file(vargs: list[str] | None = None) -> int:
    """
    Executes the command-line program to bundle a template to a JSON file.

    :param vargs: Optional list of command-line arguments.
    :returns: Exit status code (0 for success, 1 for failure).
    """
    try:
        parser = to_file_parser()
        args= parser.parse_args(vargs)
        ddoc = bundle(args.template)
        file_name = args.template.with_suffix(".json")
        file_name.write_text(ddoc.sourcecode)
        return 0
    except Exception as e:
        print("to file",type(e),e)
        return 1


def prog_bundle_upload(vargs:list[str]|None=None)->int:
    """
    Executes the command-line program to bundle and upload a template to CouchDB.

    :param vargs: Optional list of command-line arguments.
    :returns: Exit status code (0 for success, 1 for failure).
    """
    try:
        parser = to_server_parser()
        args = parser.parse_args(vargs)
        sync_design_documents(
            bundle=bundle,
            template=args.template, 
            base_url=f"http://{args.host}:{args.port}/{args.database}",
            auth=(args.user, args.password)
        )
        return 0
    except Exception as e:
        print(e)
        return 1

def prog_index_to_files(vargs: list[str] | None = None) -> int:
    """Export Mango index requests and query payloads to JSON files.

    :param vargs: Command-line arguments to parse, or ``None`` to use ``sys.argv``.
    :returns: ``0`` on success, ``1`` if an error occurs.
    """
    try:
        parser = to_file_parser()
        args = parser.parse_args(vargs)
        idx_file = MangoIndexFile(args.template)  # noqa: F841
        for idx in MangoIndex(idx_file.sourcecode).requests():
            with Path(f"{args.outdir}/{idx['name']}.idx.json").open("w") as fp:
                json.dump(idx, fp, ensure_ascii=False, indent=2, sort_keys=True)
        queries = MangoQuery(idx_file.sourcecode,Path(idx_file.filename).stem)
        for key, value in queries.queries.items():
            with Path(f"{args.outdir}/{key}.query.json").open("w") as fp:
                json.dump(value, fp, ensure_ascii=False, indent=2, sort_keys=True)
        return 0
    except Exception as e:
        print("Exception",e)
        return 1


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
        "programs.rst",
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
