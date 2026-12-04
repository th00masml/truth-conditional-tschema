"""Score raw outputs, apply the decision rule, write RESULTS.md."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from . import prereg
from .fixtures import OUT as FIXTURES, digest
from .rawfile import dump_rows, read_rows, write_atomically
from .score import RAW, classify
from .stats import model_verdict, thesis_verdict

ROOT = Path(__file__).resolve().parents[2]
SCORED = ROOT / "outputs" / "tderiv_scored.jsonl"
SUMMARY = ROOT / "outputs" / "tderiv_summary.json"
RESULTS = ROOT / "RESULTS.md"


def score_rows(rows: list[dict]) -> list[dict]:
    return [{k: v for k, v in row.items() if k != "prompt"} | classify(row["output"], row["sentence"]) for row in rows]


def summarize(rows: list[dict], fixtures_text: str, truncated: bool = False) -> dict:
    fixtures_sha = digest(fixtures_text)
    fixtures = {item["id"]: item for item in map(json.loads, fixtures_text.splitlines())}
    expected_ids = set(fixtures)
    by_model = defaultdict(list)
    for row in rows:
        by_model[row["model"]].append(row)
    problems = []
    if fixtures_sha != prereg.FIXTURES_SHA256:
        problems.append("the fixture file does not match the preregistered hash")
    if truncated:
        problems.append("the raw file ends in an incomplete record")
    models = {}
    for model in prereg.MODEL_ROSTER:
        mine = by_model.get(model, [])
        if {r["id"] for r in mine} != expected_ids or len(mine) != len(expected_ids):
            problems.append(f"{model}: expected {len(expected_ids)} items, found {len(mine)}")
            continue
        if any(r.get("fixtures_sha256") != fixtures_sha for r in mine) or any(
            r[field] != fixtures[r["id"]][field] for r in mine for field in ("sentence", "cell", "structure")
        ):
            problems.append(f"{model}: outputs were produced for different fixtures")
            continue
        digests = sorted({r.get("model_digest", "") for r in mine})
        if len(digests) != 1 or not digests[0]:
            problems.append(f"{model}: outputs do not come from one recorded model digest")
        cells = defaultdict(list)
        structures = defaultdict(list)
        for row in mine:
            cells[row["cell"]].append(row["class"] == "correct")
            structures[f"{row['cell']}/{row['structure']}"].append(row["class"] == "correct")
        scored = [r for r in mine if r["cell"] != "sanity"]
        disagreement = sum(r["matcher_disagreement"] for r in mine) / len(mine)
        if disagreement > prereg.MAX_MATCHER_DISAGREEMENT:
            problems.append(f"{model}: matcher disagreement {disagreement:.1%}")
        models[model] = model_verdict(cells["demonstrated"], cells["novel"], len(prereg.MODEL_ROSTER)) | {
            "sanity_accuracy": sum(cells["sanity"]) / len(cells["sanity"]),
            "classes": dict(Counter(r["class"] for r in scored)),
            "derived_form": sum(r["derived_form"] for r in scored),
            "matcher_disagreements": sum(r["matcher_disagreement"] for r in mine),
            "digests": digests,
            "by_structure": {name: sum(values) / len(values) for name, values in sorted(structures.items())},
        }
    extra = sorted(set(by_model) - set(prereg.MODEL_ROSTER))
    valid = not problems
    return {
        "fixtures_sha256": fixtures_sha,
        "valid": valid,
        "problems": problems,
        "off_roster_models_ignored": extra,
        "thesis": thesis_verdict([m["verdict"] for m in models.values()]) if valid else "invalid run",
        "models": models,
    }


def render(summary: dict) -> str:
    lines = ["# Results - compositional T-theorem derivation", ""]
    if not summary["valid"]:
        lines += ["> **Invalid run, do not cite.** " + "; ".join(summary["problems"]) + ".", ""]
    lines += [f"Thesis verdict: **{summary['thesis']}** (decision rule in PROBLEM.md, constants in PREREG.md).", ""]
    lines += [
        "| model | sanity | demonstrated | novel | d (pp) | adjusted CI | derived_form | verdict |",
        "| --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for name, m in summary["models"].items():
        interval = f"[{m['lower']:.1f}, {m['upper']:.1f}] at {m['level']:.4f}" if "lower" in m else "n/a"
        d = f"{m['d']:.1f}" if "d" in m else f"{100 * (m['demonstrated_accuracy'] - m['novel_accuracy']):.1f}"
        lines.append(
            f"| {name} | {m['sanity_accuracy']:.2f} | {m['demonstrated_accuracy']:.2f} | {m['novel_accuracy']:.2f} "
            f"| {d} | {interval} | {m['derived_form']} | {m['verdict']} |"
        )
    lines += ["", "## Accuracy by structure", ""]
    for name, m in summary["models"].items():
        lines.append(f"- {name}: " + ", ".join(f"{k} {v:.2f}" for k, v in m["by_structure"].items()))
    lines += ["", "## Model digests", ""]
    lines += [f"- {name}: {', '.join(d[:12] or 'unknown' for d in m['digests'])}" for name, m in summary["models"].items()]
    if summary["off_roster_models_ignored"]:
        lines += ["", "Off-roster models in the raw file were ignored: " + ", ".join(summary["off_roster_models_ignored"]) + "."]
    return "\n".join(lines) + "\n"


def main() -> None:
    if not RAW.exists():
        raise SystemExit("Run tderiv.run first.")
    rows, truncated = read_rows(RAW)
    scored = score_rows(rows)
    summary = summarize(scored, FIXTURES.read_text(), truncated)
    # Everything is computed from the raw file in one pass; the three outputs are replaced together at the end.
    write_atomically(SCORED, dump_rows(scored))
    write_atomically(SUMMARY, json.dumps(summary, indent=2) + "\n")
    write_atomically(RESULTS, render(summary))
    print(f"thesis: {summary['thesis']}")


if __name__ == "__main__":
    main()
