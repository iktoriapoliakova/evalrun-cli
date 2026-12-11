# evalrun-cli

A local prompt-evaluation runner. It reads cases from an INI file, sends each prompt to a deterministic stub, and scores exact-match output. Every run is stored in SQLite so repeated experiments can be compared.

```sh
python -m evalrun.cli cases.ini --scorer exact --db evalruns.sqlite3
```

Case sections need `prompt`, `expected`, and an optional `stub` reply. Use `--quiet` to suppress per-case output.

The command exits 0 when all cases pass and 1 when any case fails. Exit status 2 means the case file could not be loaded. Run the test suite with `python -m unittest discover -s tests`.
