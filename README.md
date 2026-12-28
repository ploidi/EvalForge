# EvalForge

[![CI](https://github.com/ploidi/EvalForge/actions/workflows/ci.yml/badge.svg)](https://github.com/ploidi/EvalForge/actions/workflows/ci.yml)

[Demo walkthrough](docs/demo.md) · [Verification](docs/verification.md) · [Architecture](docs/architecture.md)

Offline LLM evaluation and prompt regression testing. EvalForge pairs deterministic scoring with a FastAPI dashboard and SQLite experiment history so a developer can trace a metric change back to the exact response.

![EvalForge comparing Atlas Replay v1 and v2 with a latency histogram, outcome breakdown and two regressions](docs/media/comparison.png)

## Quick start

Install Python 3.14, then run these commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn evalforge.api:app --host 127.0.0.1 --port 8000
```

Open [the local dashboard](http://127.0.0.1:8000/) and select **Load demo**. Compare Atlas Replay's `v1` and `v2`, then open `TR-03` or `TR-08` in **Case explorer**. Download the comparison as JSON or CSV from the explorer, or export an individual run from **Run history**.

The initial dependency install uses PyPI. The CLI, runtime, dashboard, fixtures and [OpenAPI schema](http://127.0.0.1:8000/openapi.json) work offline after installation. The app serves its own charts and assets.

### Docker

```bash
docker compose up --build --wait
```

The service binds to localhost on port 8000 and preserves SQLite history in the `history` named volume. Build-time dependency installation requires access to the base image and PyPI.

### CLI

```bash
python -m evalforge demo --db instance/evalforge.sqlite3
```

The CLI prints both summaries, regression IDs and the new run IDs. Start the dashboard with the same database file to reopen those runs.

## Acceptance scenario

| Atlas Replay | Pass | Wrong or invalid output | Timeout | Call error | Task success |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline `v1` | 15 | 3 | 2 | 0 | **75%** |
| Candidate `v2` | 13 | 5 | 2 | 0 | **65%** |

All 20 scheduled cases count. The **10 percentage point** decline comes from `TR-03` (reservation intent) and `TR-08` (information intent). The candidate fixture deliberately replaces both answers with the wrong intent label. Identical inputs yield identical engine snapshots. Each stored execution has its own ID and timestamp.

## Dataset and telemetry

The catalog includes 10 Turkish intent-classification messages and 10 English JSON extraction tasks. All inputs are synthetic and contain no real conversations or personal data. Each case sets an expected value and a deterministic scoring rule.

Atlas and Orbit are fixture adapters. Every recorded latency, token count and priced amount is simulated. Atlas has no price table, so its cost displays as **Unknown**. Orbit uses fabricated rates to exercise the pricing path. A run cost requires both rates and complete token coverage. The metrics show coverage for latency and tokens.

## Architecture and configuration

The engine renders a versioned prompt, invokes an adapter, and scores each result. SQLite stores completed runs as immutable snapshots. Comparisons align cases by ID and require equal dataset and rule versions. The dashboard and CLI share the same execution service. [Architecture and development plan](docs/architecture.md)

To add a dataset, create a JSON file under `evalforge/catalog/datasets/` following the included example. Set `EVALFORGE_CATALOG` to point to an alternate directory with `datasets/`, `prompts/`, and `replays/`. Reusable fixture entries must carry the dataset fingerprint and prompt-template fingerprint produced by `evalforge.engine.fingerprint`. A mismatch produces a recorded call error. Dataset and prompt IDs match their filenames.

The default database is `instance/evalforge.sqlite3`. Override it with `EVALFORGE_DB` in the server environment. [.env.example](.env.example) lists the settings and placeholder key names for future providers. A local replay needs no secrets. Future OpenAI, Gemini and Claude adapters would obtain their credentials server-side and should be enabled only with explicit spend approval.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/catalog` | List datasets, prompts and replay adapters |
| POST | `/api/runs` | Execute a dataset, prompt and provider selection |
| GET | `/api/runs` | Browse stored runs with `limit` and `offset` |
| GET | `/api/runs/{id}` | Read a run snapshot |
| GET | `/api/compare?baseline=…&candidate=…` | Compare paired outcomes |
| GET | `/api/runs/{id}/export/{json or csv}` | Export one run |
| GET | `/api/compare/export/{json or csv}?baseline=…&candidate=…` | Export a comparison |

## Scope and limitations

EvalForge is a single-workspace local tool. Rules cover short labels and strict JSON objects. Synthetic fixtures validate evaluation logic and do not measure live model quality, latency, or cost. Holding the provider constant isolates the prompt version in a real experiment. The deliberate fixture edits here demonstrate detection only.

Promptfoo provides general-purpose prompt and model evaluation, assertions, and side-by-side comparisons. This project focuses on implementing and explaining an offline regression workflow for Turkish short messages with a Python engine and self-contained SQLite history. [Promptfoo documentation](https://www.promptfoo.dev/docs/intro/)

[90-second demo](docs/demo.md) · [Verification](docs/verification.md) · [Portfolio copy](docs/portfolio.md) · [Interview guide](docs/interview.md)
