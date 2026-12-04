"""Bootstrap interval and the preregistered decision rule."""
from __future__ import annotations

import random

from . import prereg


def accuracy(values: list[bool]) -> float:
    return sum(values) / len(values)


def bootstrap_drop(
    demonstrated: list[bool],
    novel: list[bool],
    level: float,
    resamples: int = prereg.BOOTSTRAP_RESAMPLES,
    seed: int = prereg.SEED,
) -> dict:
    """d = accuracy(demonstrated) - accuracy(novel) in percentage points, with an
    unpaired percentile bootstrap interval: each cell is resampled independently."""
    rng = random.Random(seed)
    draws = sorted(
        100 * (accuracy(rng.choices(demonstrated, k=len(demonstrated))) - accuracy(rng.choices(novel, k=len(novel))))
        for _ in range(resamples)
    )
    tail = (1 - level) / 2
    return {
        "d": 100 * (accuracy(demonstrated) - accuracy(novel)),
        "lower": draws[int(tail * resamples)],
        "upper": draws[min(resamples - 1, int((1 - tail) * resamples))],
        "level": level,
    }


def model_verdict(demonstrated: list[bool], novel: list[bool], roster_size: int) -> dict:
    result = {"demonstrated_accuracy": accuracy(demonstrated), "novel_accuracy": accuracy(novel)}
    if result["demonstrated_accuracy"] < prereg.FLOOR:
        return result | {"verdict": "excluded"}
    result |= bootstrap_drop(demonstrated, novel, level=1 - prereg.FAMILY_ALPHA / roster_size)
    if result["lower"] >= prereg.SUPPORT_LOWER_PP:
        verdict = "supported"
    elif result["d"] < prereg.REFUTE_POINT_PP and result["upper"] < prereg.REFUTE_UPPER_PP:
        verdict = "refuted"
    else:
        verdict = "inconclusive"
    return result | {"verdict": verdict}


def thesis_verdict(verdicts: list[str]) -> str:
    eligible = [v for v in verdicts if v != "excluded"]
    if len(eligible) < 2:
        return "inconclusive"
    if "refuted" in eligible:
        return "refuted"
    if all(v == "supported" for v in eligible):
        return "supported"
    return "inconclusive"
