"""Versioned deterministic scoring rules."""

import json
import math
import unicodedata

VERSION = "1"


def normalized(value, locale):
    value = unicodedata.normalize("NFKC", value)
    if locale == "tr":
        value = value.translate(str.maketrans({"I": "ı", "İ": "i"}))
    return " ".join(value.casefold().split())


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        reject_constant(value)
    return parsed


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def score(response, expected):
    if expected["kind"] == "text":
        formatted = bool(response.strip()) and len(response.splitlines()) == 1
        correct = normalized(response, expected.get("locale")) == normalized(expected["value"], expected.get("locale"))
        reasons = []
        if not formatted:
            reasons.append("Expected a non-empty single line.")
        if not correct:
            reasons.append("Text differs from the expected answer after normalization.")
        return correct, formatted, reasons

    try:
        actual = json.loads(response, object_pairs_hook=strict_object, parse_constant=reject_constant, parse_float=finite_float)
    except ValueError:
        return False, False, ["Response is not valid strict JSON."]
    if not isinstance(actual, dict):
        return False, False, ["Expected a JSON object."]
    reference = expected["value"]
    missing = sorted(reference.keys() - actual.keys())
    extra = sorted(actual.keys() - reference.keys())
    mismatched = sorted(key for key in reference.keys() & actual.keys()
                        if canonical(actual[key]) != canonical(reference[key]))
    reasons = [f"{label}: {', '.join(keys)}." for label, keys in
               (("Missing keys", missing), ("Extra keys", extra), ("Mismatched values", mismatched)) if keys]
    return not (missing or mismatched), not (missing or extra), reasons
