from fitzzftw.couchdb_ddoc.programs import prog_bundle_to_file

cmdl: list[str] = ["-t", "template-ddocs/navigation.js", "-o", "test-json-out/"]

prog_bundle_to_file(cmdl)
