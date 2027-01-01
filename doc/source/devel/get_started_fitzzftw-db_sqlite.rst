Getting Started: ``fitzzftw.rdbm_manager.db_sqlite``
=====================================================

.. currentmodule:: fitzzftw.rdbm_manager.db_sqlite

Setup temporary paths for isolated doctest execution
----------------------------------------------------

>>> from pathlib import Path
>>> import sqlite3
>>> from contextlib import closing
>>> from tempfile import TemporaryDirectory
>>> from fitzzftw.rdbm_manager.db_sqlite import (
...     Database,
...     DatabaseDirError,
...     DatabaseFileError,
...     SQL_PACKAGE_STATEMENTS,
... )

>>> tmp = TemporaryDirectory()
>>> base_dir = Path(tmp.name)
>>> sql_dir = base_dir / "sql"
>>> sql_dir.mkdir()
>>> (sql_dir / "select_all.sql").write_text(
...     "SELECT id, name FROM users ORDER BY id;",
...     encoding="utf-8",
... )
39

>>> db_path = base_dir / "example.sqlite"

Directory and file validation
-----------------------------

Setting a non-existent SQL template directory raises :exc:`DatabaseDirError`:

>>> db = Database()
>>> db.dbfile is None
True
>>> db.sqlstatementsdir is None
True
>>> db.sqlstatementsdir = base_dir / "missing_sql" #doctest: +ELLIPSIS 
Traceback (most recent call last):
    ...
fitzzftw.rdbm_manager.db_sqlite.DatabaseDirError: ...

Configuring a valid directory and reading SQL templates (with and without
explicit extension):

>>> db.sqlstatementsdir = sql_dir
>>> db.sqltemplates_extensions
'.sql'
>>> db.sqltemplates_extensions = "sql"
>>> db.sqltemplates_extensions
'.sql'
>>> db.sql_from_file("select_all")
'SELECT id, name FROM users ORDER BY id;'
>>> db.sql_from_file("select_all.sql")
'SELECT id, name FROM users ORDER BY id;'

Pointing ``dbfile`` to a non-existent file without a ``createDatabase`` hook
raises :exc:`DatabaseFileError`:

>>> db.dbfile = db_path  #doctest: +ELLIPSIS
Traceback (most recent call last):
    ...
fitzzftw.rdbm_manager.db_sqlite.DatabaseFileError: ...

Creating a database automatically via ``createDatabase``
---------------------------------------------------------

If a subclass defines ``createDatabase`` and ``sqlstatementsdir`` is already
set, assigning a missing ``dbfile`` invokes ``createDatabase()`` before
assigning ``self._db_file``:

>>> class InitializedDatabase(Database):
...     def createDatabase(self, hdl, dbfile) -> None:
...         assert self.dbfile is not None
...         assert self.sqlstatementsdir is not None
...         schema_sql = (
...             "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL);"
...             "INSERT INTO users (id, name) VALUES (1, 'Ada'), (2, 'Grace');"
...         )
...         with closing(sqlite3.connect(self.dbfile)) as conn:
...             conn.executescript(schema_sql)


If ``sqlstatementsdir`` is not set when ``createDatabase`` exists, assigning a
missing ``dbfile`` raises :exc:`DatabaseDirError`:

>>> unconfigured = InitializedDatabase()
>>> unconfigured.dbfile = db_path #doctest: +ELLIPSIS
Traceback (most recent call last):
    ...
fitzzftw.rdbm_manager.db_sqlite.DatabaseDirError: Directory for SQL-statements must be set before database file.

Now initialize with both ``sqltemplates`` and ``dbfile``:

>>> app_db = InitializedDatabase(dbfile=db_path, sqltemplates=sql_dir)
>>> app_db.dbfile == db_path
True
>>> app_db.db_rowfactory[0]
'dict_factory'

Using ``dbconnection`` and row factories
-----------------------------------------

Methods decorated with ``@db.dbconnection`` receive ``(self, con, *args, **kwarg)``
and run inside a transaction:

>>> app_db.dbconnection #doctest: +ELLIPSIS
<bound method Database.dbconnection of <__main__.InitializedDatabase ...>>



>>> @app_db.dbconnection #doctest: +SKIP
... def fetch_users(self, con: sqlite3.Connection) -> list[dict[str, object]]:
...     sql = self.sql_from_file("select_all")
...     cur = con.execute(sql)
...     return cur.fetchall()

>>> def fetch_users(self, con: sqlite3.Connection) -> list[dict[str, object]]:
...     sql = self.sql_from_file("select_all")
...     cur = con.execute(sql)
...     return cur.fetchall()

>>> bound_fetch = app_db.dbconnection(fetch_users)

>>> app_db.fetch_users()
[{'id': 1, 'name': 'Ada'}, {'id': 2, 'name': 'Grace'}]

Switching row factories via method name string, custom callable, or ``None``:

>>> app_db.db_rowfactory = "nonexistent_factory"
>>> app_db.db_rowfactory[0]
'dict_factory'
>>> app_db.db_rowfactory = "not_a_callable"
>>> app_db.db_rowfactory[0]
'dict_factory'
>>> app_db.db_rowfactory = lambda cur, row: tuple(row)
>>> app_db.db_rowfactory[0]
'<lambda>'
>>> app_db.fetch_users()
[(1, 'Ada'), (2, 'Grace')]
>>> app_db.db_rowfactory = None
>>> app_db.db_rowfactory
Traceback (most recent call last):
    ...
AssertionError
>>> app_db.fetch_users()
[(1, 'Ada'), (2, 'Grace')]

Calling a ``dbconnection``-decorated method when ``dbfile`` is unset raises
:exc:`DatabaseFileError`:

>>> no_file_db = Database()

>>> def ping(self, con: sqlite3.Connection) -> bool:
...     return True

>>> _ = no_file_db.dbconnection(ping)

>>> no_file_db.ping()
Traceback (most recent call last):
    ...
fitzzftw.rdbm_manager.db_sqlite.DatabaseFileError

Re-assigning an existing ``dbfile`` path takes the false branch of
``if not filepath.exists():``:

>>> app_db.dbfile = db_path
>>> app_db.dbfile == db_path
True

Passing a non-callable attribute name as string or a value of another type
exercises the remaining ``db_rowfactory`` branches:

>>> app_db._sql_ext = ".sql"
>>> app_db.db_rowfactory = "_sql_ext"
>>> app_db.db_rowfactory
Traceback (most recent call last):
    ...
AssertionError
>>> app_db.db_rowfactory = 123
>>> app_db.db_rowfactory
Traceback (most recent call last):
    ...
AssertionError
>>> app_db.db_rowfactory = "dict_factory"
>>> app_db.db_rowfactory[0]
'dict_factory'

Wrong SQL file extention:

>>> app_db.sqltemplates_extensions = "lsql"

>>> app_db._resolve_sql_name("select_all")
'select_all.lsql'

>>> app_db.set_package_sqlstatement_dir("stub_" + SQL_PACKAGE_STATEMENTS)

>>> app_db.get_package_sqlstatement_dir()
'stub_sql_statements'

>>> app_db.sql_from_file("stub_statement.lsql")
'This is a stub sql file.'

>>> app_db._sqltemplatedir= None

>>> app_db.sql_from_file("stub_statement.lsql")
'This is a stub sql file.'



Cleanup temporary directory
---------------------------

>>> tmp.cleanup()
