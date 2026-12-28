# File: src/fitzzftw/rdbm_manager/db_sqlite.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
db_sqlite
===============================

SQLite database wrapper, connection decorator, and SQL template helper.

Provides ``Database`` for managing SQLite connections, row factories,
SQL statement files, and optional database creation hooks, along with
custom path and directory error types.
"""

from collections.abc import Callable
from contextlib import closing
from functools import wraps
from pathlib import Path
from sqlite3 import Cursor, Row, connect
from types import MethodType
from typing import Any, Protocol

# SECTION - Datenbank-Ausnahmen

# ANCHOR - DatabaseFileError


class DatabaseFileError(FileNotFoundError):
    """
    Exception raised when a SQLite database file is missing or not configured.
    """

    pass


# ANCHOR - DatabaseDirError
class DatabaseDirError(NotADirectoryError):
    """
    Exception raised when an SQL template directory is missing or invalid.
    """

    pass


#!SECTION - Datenbank-Ausnahmen

# CLASS - DatabaseProtocol
class DatabaseProtocol(Protocol):
    """
    Protocol for SQLite database objects.
    """
    @property
    def dbfile(self)->None | Path:
        """
        Configured SQLite database file path **(rw)**.
        """
        ...

    db_rowfactory: tuple[str, Callable[..., Any] | Callable[..., Any]]|Callable[..., Any]
    """
    Active row factory name and callable **(ro)**.
    """

    sqlstatementsdir: None | Path
    """
    Directory containing SQL statement files **(rw)**.
    """

    sqltemplates_extensions:str
    """
    File extension used for SQL template files **(rw)**.
    """
    # createDatabase:Callable

# !CLASS - DatabaseProtocol

#CLASS - Datenbank-Klasse
class Database(object):
    """
    Manage SQLite connections, SQL statement templates, and row factories.

    Handles database file and template directory validation, configures row
    factories such as :meth:`dict_factory`, and provides the
    :meth:`dbconnection` decorator for transactional methods.
    """

    # __slots__ = [
    #     "_sqltemplatedir",
    #     "_db_file",
    #     "_db_rowfactory",
    #     "_sqltem_ext"
    #     ]

    # METHOD - Initialiser
    def __init__(
        self, dbfile: Path | str | None = None, sqltemplates: Path | str | None = None
    ):
        """
        Initialize the ``Database`` instance with optional paths.

        .. note::
            ``__init__`` has no return type annotation in the signature.

        :param dbfile: Optional path to the SQLite database file.
        :param sqltemplates: Optional directory containing SQL statement files.
        :raises DatabaseDirError: If ``sqltemplates`` is not an existing directory,
            or if ``dbfile`` does not exist and ``sqltemplates`` is not set.
        :raises DatabaseFileError: If ``dbfile`` does not exist and no
            ``createDatabase`` hook is defined on the instance.
        """
        if (sqltemplates is not None):
            self.sqlstatementsdir = Path(sqltemplates)
        else:
            self._sqltemplatedir = None
        self.db_rowfactory = "dict_factory"
        self.sqltemplates_extensions = ".sql"
        if (dbfile is not None):
            self.dbfile = Path(dbfile)
        else:
            self._db_file = None

    # !METHOD - Initialiser
    # SECTION - Properties
    # GET/SET - dbFile
    @property
    def dbfile(self) -> None | Path:
        """
        Return the configured SQLite database file path **(rw)**.

        :returns: Path to the database file or ``None`` if unset.
        """
        return self._db_file

    @dbfile.setter
    def dbfile(self, filepath:str|Path) -> None:
        """
        Set and validate the SQLite database file path **(rw)**.

        Calls ``createDatabase()`` if present and ``filepath`` does not yet exist,
        provided ``sqlstatementsdir`` has already been configured.

        :param filepath: Target database file path.
        :raises DatabaseDirError: If ``filepath`` is missing and ``_sqltemplatedir`` is ``None``.
        :raises DatabaseFileError: If ``filepath`` is missing and no ``createDatabase`` callable 
                exists.
        """
        filepath = Path(filepath)
        if not filepath.exists(): # Zeile 123->133
            if hasattr(self, "createDatabase") and isinstance(self.createDatabase, Callable):  # type: ignore
                if self._sqltemplatedir is None:
                    raise DatabaseDirError(
                        "Directory for SQL-statements must be set before database file."
                    )
                self._db_file = filepath
                self.createDatabase(self, self._db_file)  # type: ignore
            else:
                raise DatabaseFileError(f"No {filepath} found on {filepath.parent.absolute()}")
        self._db_file = filepath

    #!GET/SET - dbFile

    # GET/SET - dbRowFactory
    @property
    def db_rowfactory(self) -> tuple[str, Callable[..., Any] | Callable[..., Any]]:
        """
        Return the active row factory name and callable **(ro)**.

        :returns: Tuple of ``(factory_name, factory_callable)``.
        """
        assert self._db_rowfactory is not None
        return (self._db_rowfactory.__name__, self._db_rowfactory)

    @db_rowfactory.setter
    def db_rowfactory(self, factory: Callable | str | None):
        """
        Set the SQLite connection row factory from a callable or method name **(rw)**.

        .. note::
            The setter has no return type annotation in the signature.

        :param factory: Row factory callable, name of a callable attribute on ``self``,
            or ``None`` to clear it.
        """
        if factory is None:
            self._db_rowfactory = None
        elif isinstance(factory, Callable):
            self._db_rowfactory = factory
        elif isinstance(factory, str):  # Zeile 166->exit
            if hasattr(self, factory):
                attr = getattr(self, factory)
                if isinstance(attr, Callable):  # Zeile 169->exit
                    self._db_rowfactory = attr

    #!GET/SET -dbRowFactory

    # GET/SET - sqltemplates
    @property
    def sqlstatementsdir(self) -> None | Path:
        """
        Return the directory containing SQL statement files **(rw)**.

        :returns: Directory path or ``None`` if not set.
        """
        return self._sqltemplatedir

    @sqlstatementsdir.setter
    def sqlstatementsdir(self, sqltemplatesdir) -> None:
        """
        Set and validate the directory for SQL statement files **(rw)**.

        :param sqltemplatesdir: Path to the SQL templates directory.
        :raises DatabaseDirError: If ``sqltemplatesdir`` is not an existing directory.
        """
        sqltemplatesdir = Path(sqltemplatesdir)
        if not sqltemplatesdir.is_dir():
            raise DatabaseDirError(
                "".join(
                    [
                        "Directory ",
                        str(sqltemplatesdir),
                        " does not exists in\n\t",
                        str(sqltemplatesdir.absolute().parent),
                        " .",
                    ]
                )
            )
        else:
            self._sqltemplatedir = sqltemplatesdir

    #!GET/SET - sqltemplates

    # GET/SET - sqltemplatesExtention
    @property
    def sqltemplates_extensions(self) -> str:
        """
        Return the file extension used for SQL template files **(rw)**.

        :returns: File extension string including a leading dot.
        """
        return self._sqltem_ext

    @sqltemplates_extensions.setter
    def sqltemplates_extensions(self, value: str) -> None:
        """
        Set the SQL template file extension, normalizing a missing leading dot **(rw)**.

        :param value: File extension string such as ``".sql"`` or ``"sql"``.
        """
        if not value.startswith("."):
            value = "".join([".", value])
        self._sqltem_ext = value

    #!GET/SET - sqltemplatesExtention
    #!SECTION - Properties

    # SECTION - Decorators
    # METHOD - dbconnection
    def dbconnection(self, func:Callable) -> None:
        """
        Decorator binding a transactional SQLite method onto ``self``.

        Opens a connection to ``self.dbfile``, applies ``self._db_rowfactory`` if
        configured, wraps execution in a transaction context, and attaches the
        bound wrapper under ``func.__name__``.

        :param func: Target method accepting ``(self, con, *args, **kwarg)``.
        """

        @wraps(func)
        def db_connect_wrapper(self,*args, **kwarg)->Callable:
            """
            Open a SQLite connection and execute ``func`` within a transaction.

            :param args: Positional arguments forwarded to ``func``.
            :param kwarg: Keyword arguments forwarded to ``func``.
            :raises DatabaseFileError: If ``self.dbfile`` is not set.
            :returns: Return value from ``func``.
            """
            if not self.dbfile:
                raise DatabaseFileError
            with closing(connect(self.dbfile)) as con:
                if self._db_rowfactory:
                    con.row_factory = self._db_rowfactory
                with con:
                    ret_func = func(self, con, *args, **kwarg)
            return ret_func
        bound_method = MethodType(db_connect_wrapper, self)
        self.__setattr__(func.__name__, bound_method)
    # !METHOD - dbconnection
    # !SECTION - Decorators
    
    # SECTION - Instanzmethoden
    # METHOD - sqlFromFile
    def sql_from_file(self, sqlfilename: str | Path) -> str:
        """
        Read an SQL statement template from ``sqlstatementsdir``.

        Appends ``self.sqltemplates_extensions`` automatically if ``sqlfilename``
        has no file suffix.

        :param sqlfilename: File name or relative path of the SQL template.
        :raises AssertionError: If ``self.sqlstatementsdir`` is not a ``Path``.
        :raises OSError: If reading the SQL file fails.
        :returns: SQL query text read from disk.
        """
        sqlfilename = Path(sqlfilename)
        if not sqlfilename.suffix:
            sqlfilename = sqlfilename.with_suffix(self.sqltemplates_extensions)
        assert isinstance(self.sqlstatementsdir, Path) 
        return (self.sqlstatementsdir / sqlfilename).read_text()

    # !METHOD - sqlFromFile

    # !SECTION - Instanzmethoden

    # SECTION - Staticmethoden
    # FUNCTION - dict_factory
    @staticmethod
    def dict_factory(cursor:Cursor, row:Row) -> dict[Any, Any]:
        """
        Convert a SQLite result row into a dictionary keyed by column names.

        :param cursor: SQLite cursor providing column descriptions.
        :param row: Sequence of column values for the current row.
        :returns: Dictionary mapping column names to row values.
        """
        fields = [column[0] for column in cursor.description]
        return {key: value for key, value in zip(fields, row, strict=True)}

    # !FUNCTION - dict_factory

    #!SECTION - Staticmethoden



#!CLASS - Datenbank-Klasse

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
        "get_started_fitzzftw-db_sqlite.rst",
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
