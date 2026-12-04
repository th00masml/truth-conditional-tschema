# Truth-Conditional T-Schema Benchmark

## Current benchmark: compositional T-theorem derivation

The research question is in PROBLEM.md and the preregistered design in PREREG.md. Code is in `src/tderiv/`.

    PYTHONPATH=src python -m tderiv.fixtures   # regenerate data/tderiv_fixtures.jsonl (must match PREREG.md)
    python tests/test_tderiv.py                # no MLX needed
    PYTHONPATH=src python -m tderiv.run        # Apple silicon; runs the preregistered roster
    PYTHONPATH=src python -m tderiv.score
    PYTHONPATH=src python -m tderiv.report     # writes outputs/tderiv_summary.json and RESULTS.md

For a smoke test use `python -m tderiv.run --limit 5 --models <any mlx model>`; the report ignores off-roster models and marks an incomplete run invalid. Delete `outputs/tderiv_raw.jsonl` afterwards or pass `--overwrite` on the real run.

## First benchmark (superseded)

The rest of this file and the flat modules in `src/` describe the first benchmark. RESULTS.md still holds its invalid run until `tderiv.report` overwrites it.

This project evaluates whether local LLMs generate canonical T-sentences:

"P" is true iff P.

Framing: this is a Davidson-inspired operational test. In truth-conditional semantics, T-sentences play a central role in stating truth conditions compositionally; here we test whether models can produce the right canonical schema, not just schema-like text.

It measures both:

- structural validity under a closed schema set
- proposition-level correctness

## Quickstart

1. Create environment

python3.13 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

2. Run full pipeline

bash progress.sh

3. Main outputs

- outputs/raw.jsonl
- outputs/scored.jsonl
- outputs/summary.json
- RESULTS.md

## Notes

- The constrained arms permit only canonical schemas from the supported proposition inventory plus empty output.
- Empty output is legal in all arms.
