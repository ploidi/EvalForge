"""JSON and spreadsheet-safe CSV reports."""

import csv
import io

from evalforge.rules import canonical


def safe_cell(value):
    if isinstance(value, str) and (value[:1] in ("\t", "\r", "\n") or value.lstrip().startswith(("=", "+", "-", "@"))):
        return "'" + value
    return value


def write_csv(fields, records):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    for record in records:
        writer.writerow({field: safe_cell(record[field]) for field in fields})
    return buffer.getvalue()


def csv_report(run):
    fields = ("run_id", "dataset", "prompt", "provider", "provenance", "case_id", "status", "correct", "format_ok",
              "latency_ms", "input_tokens", "output_tokens", "cost_usd", "response", "reasons")
    records = []
    for result in run["results"]:
        record = {
            **result, "run_id": run["id"], "dataset": run["dataset"]["id"], "prompt": run["prompt"]["id"],
            "provider": run["provider"]["id"], "provenance": run["provenance"], "reasons": " | ".join(result["reasons"]),
        }
        records.append(record)
    return write_csv(fields, records)


def comparison_csv(comparison):
    sides = ("baseline", "candidate")
    result_fields = ("status", "response", "reasons", "latency_ms", "input_tokens", "output_tokens", "cost_usd")
    fields = ("case_id", "input", "expected", "change", "baseline_id", "candidate_id", "baseline_provenance",
              "candidate_provenance", *(f"{side}_{field}" for side in sides for field in result_fields))
    records = []
    for row in comparison["rows"]:
        record = {"case_id": row["case_id"], "input": row["case"]["input"], "change": row["change"],
                  "expected": canonical(row["case"]["expected"]["value"])}
        for side in sides:
            record[f"{side}_id"] = comparison[side]["id"]
            record[f"{side}_provenance"] = comparison[side]["provenance"]
            for field in result_fields:
                value = row[side][field]
                record[f"{side}_{field}"] = " | ".join(value) if field == "reasons" else value
        records.append(record)
    return write_csv(fields, records)
