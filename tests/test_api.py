import csv
import io

import httpx
import pytest

from evalforge.api import create_app
from evalforge.reports import safe_cell


@pytest.fixture
def anyio_backend():
    return "asyncio"


def api_client(db):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app(db)), base_url="http://test")


@pytest.mark.anyio
async def test_history_comparison_and_exports(tmp_path):
    db = tmp_path / "evaluation.sqlite3"
    async with api_client(db) as client:
        assert (await client.get("/")).status_code == 200
        assert len((await client.get("/api/catalog")).json()["providers"]) == 2
        results = []
        for prompt in ("v1", "v2"):
            response = await client.post("/api/runs", json={
                "prompt": prompt, "dataset": "short-messages", "provider": "replay-atlas"
            })
            assert response.status_code == 201
            results.append(response.json()["id"])

    baseline, candidate = results
    async with api_client(db) as client:
        assert [run["id"] for run in (await client.get("/api/runs")).json()] == [candidate, baseline]
        response = await client.get("/api/compare", params={"baseline": baseline, "candidate": candidate})
        assert response.status_code == 200
        assert response.json()["regressions"] == 2
        assert len(response.json()["rows"]) == 20
        export = await client.get(f"/api/runs/{baseline}/export/json")
        assert export.json()["metrics"]["cost_usd"] is None
        export = await client.get(f"/api/runs/{baseline}/export/csv")
        assert "attachment" in export.headers["Content-Disposition"]
        rows = list(csv.DictReader(io.StringIO(export.text)))
        assert len(rows) == 20
        assert rows[0]["provenance"] == "simulated"
        assert rows[0]["cost_usd"] == ""
        compared = await client.get("/api/compare/export/csv", params={"baseline": baseline, "candidate": candidate})
        rows = list(csv.DictReader(io.StringIO(compared.text)))
        assert [row["case_id"] for row in rows if row["change"] == "regression"] == ["TR-03", "TR-08"]
        assert rows[2]["baseline_response"] == "rezervasyon"
        assert rows[2]["candidate_response"] == "değişiklik"


@pytest.mark.anyio
async def test_invalid_inputs(tmp_path):
    async with api_client(tmp_path / "db.sqlite3") as client:
        assert (await client.get("/api/runs/not-a-uuid")).status_code == 422
        assert (await client.get("/api/runs/12345678-1234-1234-1234-123456789012")).status_code == 404
        request = {"dataset": "missing", "prompt": "v1", "provider": "replay-atlas"}
        assert (await client.post("/api/runs", json=request)).status_code == 404
        assert (await client.post("/api/runs", json={**request, "dataset": "../outside"})).status_code == 422


def test_csv_formula_protection():
    assert safe_cell("  =SUM(1,2)") == "'  =SUM(1,2)"
    assert safe_cell("iptal") == "iptal"
    assert safe_cell(-1) == -1
