"""Provider boundary and deterministic fixture replay."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class Request:
    dataset_id: str
    case_id: str
    dataset_fingerprint: str
    prompt_version: str
    prompt_fingerprint: str
    prompt: str


@dataclass(frozen=True)
class Call:
    status: Literal["ok", "timeout", "error"]
    response: str | None = None
    latency_ms: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    error_code: str | None = None


class Provider(Protocol):
    id: str
    label: str
    provenance: str
    pricing: dict | None

    async def complete(self, request: Request) -> Call: ...


class ReplayAdapter:
    provenance = "simulated"

    def __init__(self, replay):
        self.id = replay["id"]
        self.label = replay["label"]
        self.pricing = replay.get("pricing")
        self.fixtures = replay["fixtures"]

    async def complete(self, request: Request) -> Call:
        entry = self.fixtures.get(request.dataset_id, {}).get(request.prompt_version, {})
        if entry.get("dataset_fingerprint") != request.dataset_fingerprint:
            return Call("error", error_code="replay_dataset_mismatch")
        if entry.get("prompt_fingerprint") != request.prompt_fingerprint:
            return Call("error", error_code="replay_prompt_mismatch")
        record = entry["cases"].get(request.case_id)
        if record is None:
            return Call("error", error_code="replay_case_missing")
        return Call(**record)
