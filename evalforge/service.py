"""Shared CLI and API entry point for executing a configured run."""

from pathlib import Path
import os

from starlette.concurrency import run_in_threadpool

from evalforge.adapters import ReplayAdapter
from evalforge.catalog import Catalog, DEFAULT_ROOT
from evalforge.engine import evaluate
from evalforge.storage import Store


def settings():
    return (
        Path(os.environ.get("EVALFORGE_DB", "instance/evalforge.sqlite3")),
        Path(os.environ.get("EVALFORGE_CATALOG", DEFAULT_ROOT)),
    )


class Service:
    def __init__(self, db, catalog_root):
        self.store = Store(db)
        self.catalog = Catalog(catalog_root)

    async def execute(self, dataset, prompt, provider):
        def load():
            return self.catalog.dataset(dataset), self.catalog.prompt(prompt), ReplayAdapter(self.catalog.replay(provider))

        dataset_config, prompt_config, adapter = await run_in_threadpool(load)
        result = await evaluate(dataset_config, prompt_config, adapter)
        return await run_in_threadpool(self.store.save, result)
