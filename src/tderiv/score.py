"""Classify model outputs against the derived truth condition."""
from __future__ import annotations

import re
from pathlib import Path

from .language import ParseError, derive, parse_meta, parse_object
from .semantics import MAX_FACTS, FreeVariable, TooLarge, equivalent, equivalent_naive

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "outputs" / "tderiv_raw.jsonl"

_SHAPE = re.compile(r'^"(?P<lhs>[^"]*)"\s+is\s+true\s+iff\s+(?P<rhs>.+?)\s*\.?\s*$', re.IGNORECASE)


def _normalize(text: str) -> str:
    return " ".join(text.replace("“", '"').replace("”", '"').split())


def classify(output: str, sentence: str) -> dict:
    """Return {"class": correct|wrong|malformed, "derived_form": bool, "reason": str, "matcher_disagreement": bool}."""
    result = {"class": "malformed", "derived_form": False, "reason": "", "matcher_disagreement": False}
    lines = [line for line in output.splitlines() if line.strip()]
    if not lines:
        return result | {"reason": "empty"}
    match = _SHAPE.match(_normalize(lines[0]))
    if not match:
        return result | {"reason": "not a T-sentence"}
    if _normalize(match["lhs"]) != _normalize(sentence):
        return result | {"reason": "left-hand side is not the target sentence"}
    try:
        answer = parse_meta(match["rhs"])
    except ParseError as error:
        return result | {"reason": f"condition does not parse: {error}"}
    gold = derive(parse_object(sentence))
    try:
        same = equivalent(gold, answer)
    except FreeVariable:
        return result | {"class": "wrong", "reason": "free variable"}
    except TooLarge:
        return result | {"reason": f"condition mentions more than {MAX_FACTS} facts"}
    result["matcher_disagreement"] = equivalent_naive(gold, answer) != same
    if not same:
        return result | {"class": "wrong", "reason": "not equivalent"}
    return result | {"class": "correct", "derived_form": answer == gold}
