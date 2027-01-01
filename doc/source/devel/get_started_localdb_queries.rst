>>> from fitzzftw.devtools.testinfra import TestHomeEnvironment
>>> from pathlib import Path
>>> from shutil import copytree
>>> import sqlite3
>>> env = TestHomeEnvironment(Path("doc/source/devel/testhome"))
>>> env.setup(True)
>>> env.clean_output()

>>> _ = copytree(env.input_dir / "test-localdb-db"/ "sql-statements", env.output_dir/"sql-statements", dirs_exist_ok=True)

>>> db_path = env.copy2cwd("test-localdb-db/index.sqlite", "index.sqlite")

>>> from ftwpki.baselibs.sqlitedb.localdb import  local_db_factory

>>> app_db = local_db_factory()

>>> app_db.sqlstatementsdir = "sql-statements"

>>> app_db.dbfile = "index.sqlite"

>>> ca_request = {"query":[{"param":"include_docs", "value":False},{"param":"ca_hash20", "value":"3a9f9b097f4bbdb9e819"}]}

>>> err, value = app_db.valid_certificates(ca_request)

>>> err
False


>>> value #doctest: +SKIP

>>> len(value)
32

>>> empty_request = {}

>>> err, value = app_db.valid_certificates(empty_request)

>>> err
True

>>> value
"Following error occures: CA hash is 'None'"

>>> revo1_id = '5934357964838392498258687391436967613699881130373a9f9b097f4bbdb9e8191798326535.225636'
>>> revo2_id = '6205324086593070970384510768245541413889556222303a9f9b097f4bbdb9e8191798326538.935632'
>>> revo3_id = '452566931267747504612900496995045583565373145393a9f9b097f4bbdb9e8191798378967.283995'
>>> revo4_id = "5455325918756137891661789775356517473881323932563a9f9b097f4bbdb9e8191798379006.428348"

>>> rev_request= {"query":[
...         {"param":"id", "value": revo1_id}, 
...         {"param": "revoke_reason", "value": "keyCompromise"},
...         {"param": "now_date", "value": '2027-12-26T14:43:26+00:00'}, 
...         ]}

>>> false_rev_request= {"query":[
...         {"param":"id", "value": '62053240865930709703845107682455414138'}, 
...         {"param": "revoke_reason", "value": "keyCompromise"},
...         {"param": "now_date", "value": '2027-12-26T14:43:26+00:00'}, 
...         ]}

>>> long_rev_request= {"query":[
...         {"param":"id", "value": revo1_id},
...         {"param":"include_docs", "value":False},
...         {"param": "revoke_reason", "value": "unspecified"},
...         {"param": "now_date", "value": '2027-12-26T14:43:26+00:00'}, 
...         ]}


>>> err, value = app_db.revoke_certifikate(rev_request)

>>> err
False

>>> value #doctest: +ELLIPSIS
{'_id':...


>>> err, value = app_db.revoke_certifikate(empty_request)

>>> err
True

>>> value
"Following error occures: ID is 'None'."

>>> err, value = app_db.revoke_certifikate(false_rev_request)

>>> err
True

>>> value
'Certifikate not revoked.'

>>> err, value = app_db.revoke_certifikate(long_rev_request)

>>> err
False

>>> value #doctest: +ELLIPSIS
{'_id':...


>>> err, value = app_db.get_crl_entries(ca_request)

>>> err
False

>>> value #doctest: +NORMALIZE_WHITESPACE
[{'revocation_date': '2027-12-26T14:43:26+00:00', 
  'revocation_reason': 'unspecified', 
  'serial_number': '593435796483839249825868739143696761369988113037'}]

>>> err, value = app_db.get_crl_entries(empty_request)

>>> err
True

>>> value
"Following error occures: CA hash is 'None'"


>>> err, value = app_db.update_expired()

>>> err
False

>>> value
{'changed': 0}


>>> ts = db_path.rename("test.sqlite")


>>> err, value = app_db.update_expired()

>>> err
True

>>> value
'Following error occures: no such table: cert_index'

>>> Path("index.sqlite").unlink(missing_ok=True)

>>> db_path = ts.rename("index.sqlite")

Clean up the test environment
-----------------------------

Remove the temporary files and tear down the test home environment.

>>> env.clean_home()
>>> env.teardown()
