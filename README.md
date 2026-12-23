# Restore Verifier

An offline tool for recovery drills. Capture a baseline from a known-good directory, restore your backup into an isolated directory, and verify the recovered files by content.

## Demo

With Python 3.12 or later, run `python verify.py demo` and `python -m unittest -v`. The synthetic demo reports one matching file, one missing file, one unexpected file, and one changed file.

```sh
python verify.py baseline ./known-good ./baseline.json
python verify.py verify ./restored ./baseline.json
```

Keep the baseline outside both scanned directories and retain it in a trusted location. The baseline command refuses to overwrite an existing manifest. Verification exits with 0 for a match, 1 for differences, and 2 for invalid input or a scan error.

## Architecture and limits

The scanner streams each regular file through SHA-256 and indexes results by relative path. The comparison stage reports missing, unexpected, changed and matching files. The CLI handles manifest persistence, validation and automation exit codes. It refuses symbolic links and Windows junctions.

Use quiescent directories and a trusted manifest. The tool checks file contents and names. It does not validate ACLs, alternate data streams, timestamps, empty directories, application startup or recovery time. Manifest filenames can themselves be sensitive.
