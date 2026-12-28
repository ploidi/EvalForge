"""Load version-controlled inputs from the configured local catalog."""

import json
import math
import re
from pathlib import Path
from string import Template

from evalforge.rules import finite_float, reject_constant, strict_object

DEFAULT_ROOT = Path(__file__).with_name("catalog")
KEY = re.compile(r"[a-z0-9][a-z0-9-]*")


class Catalog:
    def __init__(self, root=DEFAULT_ROOT):
        self.root = Path(root)

    def read(self, directory, key):
        if not KEY.fullmatch(key):
            raise KeyError(key)
        try:
            source = (self.root / directory / f"{key}.json").read_text(encoding="utf-8")
            return json.loads(source, object_pairs_hook=strict_object,
                              parse_constant=reject_constant, parse_float=finite_float)
        except FileNotFoundError:
            raise KeyError(key) from None

    def dataset(self, key):
        dataset = self.read("datasets", key)
        cases = dataset["cases"]
        if not cases or dataset["id"] != key or len({case["id"] for case in cases}) != len(cases):
            raise ValueError("Dataset must have a matching ID and non-empty, uniquely identified cases.")
        for case in cases:
            for field in ("id", "input", "task"):
                if not isinstance(case[field], str) or not case[field].strip():
                    raise ValueError(f"Case requires a non-empty {field}.")
            expected = case["expected"]
            kind = expected["kind"]
            value = expected["value"]
            if not ((kind == "text" and isinstance(value, str) and value.strip())
                    or (kind == "json" and isinstance(value, dict) and value)):
                raise ValueError(f"Invalid scoring rule for {case['id']}.")
        return dataset

    def prompt(self, key):
        prompt = self.read("prompts", key)
        template = Template(prompt["template"])
        if prompt["id"] != key or not template.is_valid() or set(template.get_identifiers()) != {"input", "task"}:
            raise ValueError("Prompt requires a matching ID and template with input and task placeholders.")
        return prompt

    def replay(self, key):
        replay = self.read("replays", key)
        if replay["id"] != key:
            raise ValueError("Replay ID must match its filename.")
        pricing = replay.get("pricing")
        if pricing is not None:
            for direction in ("input", "output"):
                rate = pricing[f"{direction}_usd_per_million"]
                if type(rate) not in (int, float) or not math.isfinite(rate) or rate < 0:
                    raise ValueError("Pricing rates must be finite and non-negative.")
        return replay

    def options(self):
        return {
            group: [{field: data[field] for field in ("id", "label")}
                    for path in sorted((self.root / directory).glob("*.json"))
                    for data in [loader(path.stem)]]
            for group, directory, loader in (
                ("datasets", "datasets", self.dataset),
                ("prompts", "prompts", self.prompt),
                ("providers", "replays", self.replay),
            )
        }
