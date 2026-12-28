# Development log

## Project brief from Yiğit Bozbay

Build an offline-first portfolio project for comparing prompt versions. Use 20 or more synthetic cases with Turkish short messages, two replay providers, specific failure and timeout acceptance counts, and two planted regressions. Keep paid model calls outside the current scope.

## Codex-assisted implementation

1. Read the blueprint, recorded the architecture and wrote a failing acceptance test before implementing the scoring engine.
2. Implemented adapters, replay binding, deterministic scoring, SQLite snapshots, reports and FastAPI integration tests.
3. Built the English dashboard using native SVG charts and checked the offline user flow in Chromium at desktop and mobile widths.
4. Wrote the demo, setup, verification, portfolio and interview material.

## Implementation decisions for review

Canonical JSON digests bind replay files to the exact fixture inputs. Paired regressions are a baseline pass moving to any non-pass. Total cost requires complete usage coverage. The dashboard uses only locally served assets. These decisions originated during the implementation and can be explained or revised independently of the project brief.
