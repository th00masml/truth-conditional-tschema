"""Deterministic items for the compositional T-theorem benchmark."""
from __future__ import annotations

import hashlib
import json
import random
import re
from itertools import permutations, product
from pathlib import Path

from . import prereg
from .language import DOMAIN, NAMES, PREDICATES, VARIABLES, parse_object, show_object, t_theorem

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "tderiv_fixtures.jsonl"

DEMO_ORDER = [("sanity", name) for name in prereg.SANITY] + [("demonstrated", name) for name in prereg.DEMONSTRATED]
TEMPLATES = {**prereg.SANITY, **prereg.DEMONSTRATED, **prereg.NOVEL}


def fill(template: str, slots: dict[str, str]) -> str:
    sentence = re.sub(r"\b[PQabv]\b", lambda m: slots[m.group()], template)
    return show_object(parse_object(sentence))


def instantiations(template: str, names: list[str], predicates: list[str]) -> list[dict[str, str]]:
    """All slot assignments for a template, in a fixed order."""
    pred_slots = [s for s in "PQ" if re.search(rf"\b{s}\b", template)]
    name_slots = [s for s in "ab" if re.search(rf"\b{s}\b", template)]
    variables = VARIABLES if re.search(r"\bv\b", template) else (None,)
    rows = []
    for preds, nms, var in product(
        permutations(predicates, len(pred_slots)), permutations(names, len(name_slots)), variables
    ):
        slots = dict(zip(pred_slots, preds)) | dict(zip(name_slots, nms))
        if var:
            slots["v"] = var
        rows.append(slots)
    return rows


def preamble() -> str:
    lines = ["THEORY OF TRUTH FOR LANGUAGE L", "", "Things: " + ", ".join(DOMAIN) + ".", "", "Reference axioms:"]
    lines += [f'  Ref("{name}") = {thing}' for name, thing in NAMES.items()]
    lines += ["", "Satisfaction axioms (t is a name or a variable, s is a sequence assigning a thing to each variable;",
              "val(t, s) is Ref(t) if t is a name and s(t) if t is a variable):"]
    lines += [f'  s satisfies "{pred}(t)" iff val(t, s) is {adj}' for pred, adj in PREDICATES.items()]
    lines += [
        "",
        "Composition axioms (A and B are formulas, v is a variable):",
        '  s satisfies "ne A" iff s does not satisfy A',
        '  s satisfies "A ka B" iff s satisfies A and s satisfies B',
        '  s satisfies "pantu v A" iff every sequence that differs from s at most at v satisfies A',
        "",
        "Truth: a sentence is true iff every sequence satisfies it.",
        "",
        'Grouping in L: "ne" and "pantu v" apply to the atomic formula or parenthesised group that',
        "immediately follows them.",
        "",
        "TASK",
        "Write the T-theorem that the axioms entail for the sentence, on one line, in the form",
        '  "<sentence>" is true iff <condition>.',
        "The condition is plain English built from: <thing> is <adjective>, it is not the case that ..., ... and ...,",
        "... or ..., for every <variable>, ..., for some <variable>, ..., and parentheses for grouping. As in L, a negation or",
        "quantifier applies to the clause or parenthesised group that immediately follows it.",
        "No artificial words in the condition. No commentary.",
    ]
    return "\n".join(lines)


def build_prompt(sentence: str, demos: list[str]) -> str:
    parts = [preamble(), "", "EXAMPLES"]
    for demo in demos:
        parts += [f"Sentence: {demo}", f"T-theorem: {t_theorem(demo)}", ""]
    parts += [f"Sentence: {sentence}", "T-theorem:"]
    return "\n".join(parts)


def make_item(index: int, cell: str, structure: str, slots: dict[str, str], rng: random.Random) -> dict:
    sentence = fill(TEMPLATES[structure], slots)
    used = set(slots.values())
    free_names = [n for n in NAMES if n not in used]
    free_preds = [p for p in PREDICATES if p not in used]
    demos = []
    for _, name in DEMO_ORDER:
        choices = instantiations(TEMPLATES[name], free_names, free_preds)
        demos.append(fill(TEMPLATES[name], rng.choice(choices)))
    return {
        "id": f"tderiv_{index:04d}",
        "cell": cell,
        "structure": structure,
        "sentence": sentence,
        "gold": t_theorem(sentence),
        "demos": demos,
        "prompt": build_prompt(sentence, demos),
    }


def generate() -> list[dict]:
    rng = random.Random(prereg.SEED)
    items = []
    plan = (
        [("sanity", name, prereg.SANITY_ITEMS_PER_STRUCTURE) for name in prereg.SANITY]
        + [("demonstrated", name, prereg.ITEMS_PER_STRUCTURE) for name in prereg.DEMONSTRATED]
        + [("novel", name, prereg.ITEMS_PER_STRUCTURE) for name in prereg.NOVEL]
    )
    for cell, structure, count in plan:
        pool = instantiations(TEMPLATES[structure], list(NAMES), list(PREDICATES))
        if len(pool) < count:
            raise ValueError(f"{structure}: only {len(pool)} distinct sentences, need {count}")
        for slots in rng.sample(pool, count):
            items.append(make_item(len(items) + 1, cell, structure, slots, rng))
    return items


def serialize(items: list[dict]) -> str:
    return "".join(json.dumps(item, sort_keys=True) + "\n" for item in items)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def main() -> None:
    text = serialize(generate())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {text.count(chr(10))} items, sha256 {digest(text)}")


if __name__ == "__main__":
    main()
