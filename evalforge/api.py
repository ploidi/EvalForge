"""Local FastAPI application and dashboard."""

import json
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from evalforge.compare import compare_runs
from evalforge.reports import comparison_csv, csv_report
from evalforge.service import Service, settings

STATIC = Path(__file__).with_name("static")


class RunRequest(BaseModel):
    dataset: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=80)
    prompt: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=80)
    provider: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=80)



def download(report, kind, filename, to_csv):
    if kind == "json":
        content, media_type = json.dumps(report, ensure_ascii=False, indent=2), "application/json"
    elif kind == "csv":
        content, media_type = to_csv(report), "text/csv"
    else:
        raise HTTPException(404, "Export format not found.")
    return Response(content=content, media_type=media_type,
                    headers={"Content-Disposition": f'attachment; filename="{filename}.{kind}"'})


def create_app(db=None, catalog_root=None):
    default_db, default_catalog = settings()
    service = Service(db or default_db, catalog_root or default_catalog)
    app = FastAPI(title="EvalForge", version="0.1.0", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    def get_run(run_id):
        try:
            return service.store.get(str(run_id))
        except KeyError:
            raise HTTPException(404, "Run not found.") from None

    @app.get("/", include_in_schema=False)
    def dashboard():
        return FileResponse(STATIC / "index.html", headers={
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        })

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/catalog")
    def catalog():
        return service.catalog.options()

    @app.get("/api/runs")
    def list_runs(limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0)):
        return service.store.list(limit, offset)

    @app.post("/api/runs", status_code=201)
    async def new_run(request: RunRequest):
        try:
            return await service.execute(**request.model_dump())
        except KeyError:
            raise HTTPException(404, "Catalog entry not found.") from None
        except (ValueError, TypeError):
            raise HTTPException(422, "Invalid catalog configuration.") from None

    @app.get("/api/runs/{run_id}")
    def read_run(run_id: UUID):
        return get_run(run_id)

    @app.get("/api/compare")
    def compare(baseline: UUID, candidate: UUID):
        try:
            return compare_runs(get_run(baseline), get_run(candidate))
        except ValueError as error:
            raise HTTPException(409, str(error)) from None

    @app.get("/api/compare/export/{kind}")
    def export_comparison(kind: str, baseline: UUID, candidate: UUID):
        report = compare(baseline, candidate)
        return download(report, kind, f"evalforge-{baseline}-vs-{candidate}", comparison_csv)

    @app.get("/api/runs/{run_id}/export/{kind}")
    def export_run(run_id: UUID, kind: str):
        return download(get_run(run_id), kind, f"evalforge-{run_id}", csv_report)

    return app


app = create_app()
