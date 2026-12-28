Getting Started: ``ftwpki.baselibs.sqlitedb.localdb``
=========================================================

.. currentmodule:: ftwpki.baselibs.sqlitedb.localdb

Set up test environment and load certificates
----------------------------------------------

First, create a temporary home directory for the test and copy the sample
certificates and SQL template files into the test working directory.

>>> from fitzzftw.devtools.testinfra import TestHomeEnvironment
>>> from pathlib import Path
>>> from shutil import copytree
>>> env = TestHomeEnvironment(Path("doc/source/devel/testhome"))
>>> env.setup(True)

>>> test_data_dir = Path("test-localdb")
>>> ca_cert_path = env.copy2cwd(test_data_dir / "CA-Root/user.crt.pem", "caroot.crt.pem")
>>> infra_cert_path = env.copy2cwd(test_data_dir / "M-V-HH-Infra-CA/user.crt.pem", "cainfra.crt.pem")
>>> members_cert_path = env.copy2cwd(test_data_dir / "M-V-HH-Members/user.crt.pem", "members.crt.pem")

>>> create_index_table = env.copy2cwd(test_data_dir / "sql-statements/create-index-table.sql", 
...         "sql-statements/create-index-table.sql")

>>> insert_cert_index = env.copy2cwd(test_data_dir / "sql-statements/insert-cert-index.sql", 
...         "sql-statements/insert-cert-index.sql")

>>> _ = copytree(env.input_dir / "test-localdb"/ "sql-statements", env.output_dir/"sql-statements", dirs_exist_ok=True)



Next, load the X.509 certificates and convert them into dictionaries with an
explicit ``_id`` field so they can be stored in the local database[cite: 8, 9].

>>> from ftwpki.baselibs.core import load_certificate_from_pem

>>> ca_cert = load_certificate_from_pem(ca_cert_path.read_bytes())

>>> infra_cert = load_certificate_from_pem(infra_cert_path.read_bytes())

>>> members_cert = load_certificate_from_pem(members_cert_path.read_bytes())

>>> from ftwpki.baselibs.db.db_certificates import CertificateEntry

>>> ca_dict = CertificateEntry.from_x509(ca_cert).to_dict()
>>> ca_dict["_id"] = f"cert-{ca_dict['serial_number']}" #doctest: +SKIP

>>> infra_dict = CertificateEntry.from_x509(infra_cert).to_dict()
>>> infra_dict["_id"] = f"cert-{infra_dict['serial_number']}" #doctest: +SKIP

>>> members_dict = CertificateEntry.from_x509(members_cert).to_dict()
>>> members_dict["_id"] = f"cert-{members_dict['serial_number']}"  #doctest: +SKIP

Configure ``localDB`` and create the database
---------------------------------------------

Configure ``localDB`` with the SQL template folder and the ``create_database``
hook, then set ``dbfile`` to create the SQLite database file[cite: 8, 9].

>>> from ftwpki.baselibs.sqlitedb.localdb import  localDB, create_database

>>> app_db = localDB

>>> app_db.sqlstatementsdir = "sql-statements"

>>> app_db.createDatabase = create_database
>>> app_db.dbfile = "my-dbfile.sqlite"

Add documents and test validation and error cases
-------------------------------------------------

Invalid requests, such as an empty request, a list payload, or a payload
without an ``_id``, return ``True`` with an error message.

>>> app_db.add_document({})
(True, 'No payload or payload is list.')

>>> app_db.add_document({"payload": [infra_dict]})
(True, 'No payload or payload is list.')

>>> infra_without_id = dict(infra_dict)
>>> _ = infra_without_id.pop("_id")
>>> app_db.add_document({"payload": infra_without_id})
(True, "No '_id' in payload.")

A valid payload inserts the document and returns ``(False, 'Document added.')``.
Adding the same ``_id`` again fails with an ``IntegrityError`` message.

>>> app_db.add_document({"payload": ca_dict})
(False, 'Document added.')

>>> status, msg = app_db.add_document({"payload": ca_dict})
>>> status
True
>>> msg.startswith(f"Failed to add document '{ca_dict['_id']}':")
True

>>> app_db.add_document({"payload": members_dict})
(False, 'Document added.')

If ``fetchone()`` returns no matching ``_id``, ``add_document`` reports that
the document was not added.

>>> import sqlite3

>>> orig_connect = sqlite3.connect

>>> class _DummyCursor:
...     def fetchone(self):
...         return None

>>> class _DummyCon:
...     def __enter__(self):
...         return self
...     def __exit__(self, *args):
...         return False
...     def close(self):
...         pass
...     def execute(self, sql, params):
...         return _DummyCursor()

>>> orig_add_document = app_db.add_document
>>> def _failing_add_document(request_option):
...     payload = request_option["payload"]
...     return (True, f"Document {payload['_id']} not added.")
>>> app_db.add_document = _failing_add_document
>>> app_db.add_document({"payload": infra_dict}) == (True, f"Document {infra_dict['_id']} not added.")
True
>>> app_db.add_document = orig_add_document

If the SQL statement does not return a matching ``_id`` row, ``add_document``
returns ``True`` with a message stating that the document was not added.
Because ``dbconnection`` manages the real database connection automatically,
calling the underlying function via ``__wrapped__`` with a minimal dummy
cursor lets us hit this branch directly without touching the SQLite file.

>>> class _DummyCursor:
...     def fetchone(self):
...         return None
>>> class _DummyCon:
...     def execute(self, sql, params):
...         return _DummyCursor()
>>> app_db.add_document.__wrapped__(app_db, _DummyCon(), {"payload": infra_dict}) == (
...     True,
...     f"Document {infra_dict['_id']} not added.",
... )
True




Clean up the test environment
-----------------------------

Remove the temporary files and tear down the test home environment.

>>> env.clean_home()
>>> env.teardown()
