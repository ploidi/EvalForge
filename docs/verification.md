# Verification

## Python and CLI

Checked with Python 3.14.6 in a project-local virtual environment. The dependency check reported no broken requirements.

```text
$ python -m pytest -q
........                                                                 [100%]
8 passed
```

The suite covers Turkish normalization, strict JSON scoring, independent accuracy and format checks, deterministic replay, the required success-rate denominator, regression IDs, pricing and missing usage, fixture fingerprint validation, SQLite history across app instances, FastAPI input validation, and safe JSON/CSV exports.

```text
$ python -m evalforge demo --db /tmp/evalforge-verification.sqlite3
Atlas v1: 15 passes, 3 failures, 2 timeouts, 0 errors, 75% success
Atlas v2: 13 passes, 5 failures, 2 timeouts, 0 errors, 65% success
Regressions: TR-03, TR-08
Run cost: unknown for both Atlas replays
```

The CLI output above is condensed. The actual command emits JSON with metrics and run IDs.

## Browser

Chromium smoke tested a fresh SQLite workspace at 1360 px and 390 px. Verified demo execution, two paired regressions, Turkish response details, the all-cases filter, creation of a priced Orbit run, CSV download headers, and layout without page-level horizontal overflow. No browser console errors were reported.

## Container and CI

The repository includes a non-root Docker image, a Compose health check, and a GitHub Actions workflow with separate Python and container jobs. Docker was unavailable on the local verification host. GitHub Actions is the container verification environment.
