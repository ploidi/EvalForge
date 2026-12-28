"""Compare same-dataset runs using paired case outcomes."""


def compare_runs(baseline, candidate):
    for field in ("dataset_fingerprint", "rules_version"):
        if baseline[field] != candidate[field]:
            raise ValueError("Runs must share the same dataset snapshot and scoring rules.")
    before = {row["case_id"]: row for row in baseline["results"]}
    after = {row["case_id"]: row for row in candidate["results"]}
    rows = []
    for case in baseline["dataset"]["cases"]:
        case_id = case["id"]
        left, right = before[case_id], after[case_id]
        if left["status"] == "pass" and right["status"] != "pass":
            change = "regression"
        elif left["status"] != "pass" and right["status"] == "pass":
            change = "improvement"
        else:
            change = "unchanged" if left["status"] == right["status"] else "status_changed"
        rows.append({"case_id": case_id, "case": case, "baseline": left, "candidate": right, "change": change})
    return {
        "baseline": baseline,
        "candidate": candidate,
        "success_delta": candidate["metrics"]["success_rate"] - baseline["metrics"]["success_rate"],
        "regressions": sum(row["change"] == "regression" for row in rows),
        "improvements": sum(row["change"] == "improvement" for row in rows),
        "rows": rows,
    }
