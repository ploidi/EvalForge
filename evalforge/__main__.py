"""Reproduce the acceptance case without a web server."""

import argparse
import asyncio
import json

from evalforge.compare import compare_runs
from evalforge.service import Service, settings


async def demo(db):
    default_db, catalog = settings()
    service = Service(db or default_db, catalog)
    baseline = await service.execute("short-messages", "v1", "replay-atlas")
    candidate = await service.execute("short-messages", "v2", "replay-atlas")
    comparison = compare_runs(baseline, candidate)
    return {
        "provenance": baseline["provenance"],
        "baseline": baseline["metrics"],
        "candidate": candidate["metrics"],
        "regressions": [row["case_id"] for row in comparison["rows"] if row["change"] == "regression"],
        "run_ids": [baseline["id"], candidate["id"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["demo"])
    parser.add_argument("--db", help="Override the configured SQLite file")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(demo(args.db)), indent=2))


if __name__ == "__main__":
    main()
