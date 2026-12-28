"""Render, execute, score and aggregate every selected case."""

import hashlib
import math
from collections import Counter
from decimal import Decimal
from string import Template

from evalforge.adapters import Call, Provider, Request
from evalforge.rules import VERSION, canonical, score

STATUSES = ("pass", "fail", "timeout", "error")


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def cost_of(call, pricing):
    if pricing is None or call.input_tokens is None or call.output_tokens is None:
        return None
    return sum(Decimal(str(pricing[f"{direction}_usd_per_million"])) * getattr(call, f"{direction}_tokens")
               for direction in ("input", "output")) / 1_000_000


def metrics(results, costs):
    total = len(results)
    counts = Counter(row["status"] for row in results)
    latency = sorted(row["latency_ms"] for row in results if row["latency_ms"] is not None)
    token_metrics = {}
    for direction in ("input", "output"):
        field = f"{direction}_tokens"
        measured = [row[field] for row in results if row[field] is not None]
        token_metrics[field] = sum(measured) if measured else None
        token_metrics[f"{field}_coverage"] = len(measured)
    return {
        "total": total,
        "counts": {status: counts[status] for status in STATUSES},
        "success_rate": counts["pass"] / total,
        "accuracy_rate": sum(row["correct"] for row in results) / total,
        "format_rate": sum(row["format_ok"] for row in results) / total,
        "error_rate": (counts["error"] + counts["timeout"]) / total,
        "latency_mean_ms": sum(latency) / len(latency) if latency else None,
        "latency_p95_ms": latency[math.ceil(0.95 * len(latency)) - 1] if latency else None,
        "latency_coverage": len(latency),
        **token_metrics,
        "cost_coverage": sum(cost is not None for cost in costs),
        "cost_usd": float(sum(costs)) if all(cost is not None for cost in costs) else None,
    }


async def record(adapter, request, expected):
    try:
        call = await adapter.complete(request)
    except TimeoutError:
        call = Call("timeout", error_code="provider_timeout")
    except Exception:
        call = Call("error", error_code="provider_failure")

    if call.status == "ok" and isinstance(call.response, str):
        correct, formatted, reasons = score(call.response, expected)
        status = "pass" if correct and formatted else "fail"
    else:
        status = call.status if call.status in ("timeout", "error") else "error"
        correct, formatted = False, False
        reasons = [call.error_code or ("provider_timeout" if status == "timeout" else "provider_failure")]

    cost = cost_of(call, adapter.pricing)
    return {
        "case_id": request.case_id,
        "status": status,
        "response": call.response,
        "correct": correct,
        "format_ok": formatted,
        "reasons": reasons,
        "latency_ms": call.latency_ms,
        "input_tokens": call.input_tokens,
        "output_tokens": call.output_tokens,
        "cost_usd": float(cost) if cost is not None else None,
    }, cost


async def evaluate(dataset, prompt, adapter: Provider):
    dataset_digest = fingerprint(dataset)
    prompt_digest = fingerprint(prompt["template"])
    results, costs = [], []
    for case in dataset["cases"]:
        rendered = Template(prompt["template"]).substitute(input=case["input"], task=case["task"])
        request = Request(dataset["id"], case["id"], dataset_digest, prompt["id"], prompt_digest, rendered)
        result, cost = await record(adapter, request, case["expected"])
        results.append(result)
        costs.append(cost)
    return {
        "dataset": dataset,
        "dataset_fingerprint": dataset_digest,
        "prompt": prompt,
        "prompt_fingerprint": prompt_digest,
        "rules_version": VERSION,
        "provider": {"id": adapter.id, "label": adapter.label, "pricing": adapter.pricing},
        "provenance": adapter.provenance,
        "metrics": metrics(results, costs),
        "results": results,
    }
