# EvalForge architecture

## Decisions

- The Python engine consumes a validated dataset, a versioned prompt, and a provider implementing one asynchronous protocol. It scores every case exactly once with deterministic rules. The CLI and FastAPI share the execution service.
- JSON datasets and replay files are version-controlled. Replay resolves a case against the selected prompt snapshot and records fixture latency and token counts as simulated. Baseline v1 and candidate v2 use the same dataset. Provider choice is independent of prompt choice.
- A run stores dataset and prompt snapshots, digests, provider identity, telemetry provenance, rule version, metrics, and individual outcomes. SQLite commits a completed run atomically. Each request uses its own connection.
- Comparison aligns cases by ID and rejects mismatched dataset fingerprints or scoring versions. A regression is a baseline pass that becomes a candidate non-pass. Improvements use the inverse transition. Provider and prompt changes are both visible because changing both confounds attribution.
- The English dashboard uses locally served HTML, CSS, and JavaScript, including a native SVG latency chart. It can open previous runs, launch replays, inspect responses, and download JSON or CSV without a CDN.

## Development plan

1. Write the acceptance tests for the small scoring contract and the 20-case replay. Implement the rules, adapters, aggregation, and regression detection, then run those tests.
2. Persist snapshot-backed runs in SQLite. Expose the catalog, history, execution, comparisons, and exports through FastAPI. Verify API and storage behavior with integration tests.
3. Build and verify the dashboard against the offline acceptance scenario.
4. Document setup and metrics, add container and CI configuration, and package the demo and portfolio materials.

## Execution flow

```mermaid
flowchart LR
    UI[Dashboard] --> API[FastAPI]
    CLI[CLI] --> Service
    API --> Service
    Catalog[Dataset, prompt and replay JSON] --> Service
    Service --> Engine
    Engine --> Adapter[Provider adapter]
    Engine --> Rules[Deterministic scoring]
    Service --> SQLite
    SQLite --> Reports[Comparison and exports]
```

## Measurement contract

| Metric | Definition |
| --- | --- |
| Task success | Passes divided by all requested cases. |
| Answer accuracy | Correct content divided by all requested cases. For JSON, selected field values can be correct even if extra keys cause a format failure. |
| Format compliance | Format-compliant responses divided by all requested cases. |
| Call error rate | Adapter errors and timeouts divided by all requested cases. Wrong answers are scoring failures. |
| Latency | Recorded simulated milliseconds for outcomes with telemetry, including timeout duration when supplied. Mean and nearest-rank p95 use this observed subset. |
| Tokens | Input/output subtotals for measured cases, with coverage. |
| Cost | Input/output tokens multiplied by their respective configured USD-per-million rates. Only a complete pricing and usage record yields a run total. |

Rules normalize text with Unicode NFKC, whitespace folding and Unicode case folding, including Turkish dotted/dotless I when the case locale is Turkish. JSON scoring requires a single object, rejects duplicate keys, checks exact key sets, and compares expected values without coercion. Rules are versioned. There is no LLM judge.

## Extending providers

Implement the adapter protocol and return a normalized call result. Map timeouts and SDK errors to stable error codes before crossing the adapter boundary. Use server-side environment variables for credentials, rate and concurrency limits, and explicit pricing metadata. A live provider also needs approval, a configured spend cap, and an adapter that enforces its own call deadline. The shipped registry only enables replays. Keep provider response handling and pricing tests offline with fakes.

Replay is sequential and stores a complete run at once. It targets local evaluation with small reviewed catalogs. The API is designed for local use and has no multi-user authentication or job queue. The dataset is synthetic and exact matching cannot measure nuanced semantic quality. A later study could use a fixed live budget and blinded human ratings.
