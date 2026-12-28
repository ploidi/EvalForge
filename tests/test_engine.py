import asyncio
from pathlib import Path

from evalforge.compare import compare_runs
from evalforge.engine import evaluate
from evalforge.catalog import Catalog
from evalforge.rules import score
from evalforge.adapters import ReplayAdapter

CATALOG = Path(__file__).parents[1] / "evalforge" / "catalog"


def test_small_turkish_example():
    assert score("  İPTAL  ", {"kind": "text", "value": "iptal", "locale": "tr"}) == (True, True, [])


def test_replay_denominator_and_regressions():
    catalog = Catalog(CATALOG)
    dataset = catalog.dataset("short-messages")
    v1, v2 = (catalog.prompt(version) for version in ("v1", "v2"))
    adapter = ReplayAdapter(catalog.replay("replay-atlas"))

    def run(prompt):
        return asyncio.run(evaluate(dataset, prompt, adapter))

    baseline, candidate = run(v1), run(v2)
    assert baseline == run(v1)
    assert baseline["metrics"]["counts"] == {"pass": 15, "fail": 3, "timeout": 2, "error": 0}
    assert baseline["metrics"]["success_rate"] == 0.75
    assert candidate["metrics"]["success_rate"] == 0.65
    comparison = compare_runs(baseline, candidate)
    assert [row["case_id"] for row in comparison["rows"] if row["change"] == "regression"] == ["TR-03", "TR-08"]


def test_strict_json_and_independent_format_checks():
    expected = {"kind": "json", "value": {"quantity": 2}}
    assert score('{"quantity": 2, "extra": null}', expected)[:2] == (True, False)
    assert score('{"quantity": "2"}', expected)[:2] == (False, True)
    assert score('{"quantity": 2, "quantity": 2}', expected)[:2] == (False, False)
    assert score('{"quantity": 1e400}', expected)[:2] == (False, False)


def test_priced_provider_and_unknown_usage():
    from evalforge.engine import cost_of
    from evalforge.adapters import Call

    catalog = Catalog(CATALOG)
    adapter = ReplayAdapter(catalog.replay("replay-orbit"))
    run = asyncio.run(evaluate(catalog.dataset("short-messages"), catalog.prompt("v1"), adapter))
    metrics = run["metrics"]
    assert metrics["cost_coverage"] == 20
    assert metrics["cost_usd"] == (
        metrics["input_tokens"] * 0.4 + metrics["output_tokens"] * 1.6
    ) / 1_000_000
    assert metrics["error_rate"] == 0.15
    assert cost_of(Call("timeout"), adapter.pricing) is None
    assert cost_of(Call("ok", input_tokens=5, output_tokens=5), None) is None


def test_replay_rejects_modified_prompt_and_comparison_rejects_modified_data():
    import pytest

    catalog = Catalog(CATALOG)
    adapter = ReplayAdapter(catalog.replay("replay-atlas"))
    dataset = catalog.dataset("short-messages")
    prompt = catalog.prompt("v1")
    baseline = asyncio.run(evaluate(dataset, prompt, adapter))
    other_prompt = {**prompt, "template": prompt["template"] + "!"}
    candidate = asyncio.run(evaluate(dataset, other_prompt, adapter))
    assert candidate["metrics"]["counts"]["error"] == 20
    assert candidate["results"][0]["reasons"] == ["replay_prompt_mismatch"]

    changed = {**dataset, "cases": [{**dataset["cases"][0], "input": "Yeni girdi"}]}
    different = asyncio.run(evaluate(changed, prompt, adapter))
    assert different["results"][0]["reasons"] == ["replay_dataset_mismatch"]
    with pytest.raises(ValueError, match="same dataset"):
        compare_runs(baseline, different)
