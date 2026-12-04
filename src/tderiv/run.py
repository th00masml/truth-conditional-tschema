"""Greedy MLX evaluation of the preregistered roster. Needs Apple silicon."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import prereg
from .fixtures import OUT as FIXTURES
from .score import RAW


def encode(tokenizer, text: str) -> list[int]:
    if getattr(tokenizer, "has_chat_template", False):
        text = tokenizer.apply_chat_template(
            [{"role": "user", "content": text}], tokenize=False, add_generation_prompt=True
        )
        return tokenizer.encode(text, add_special_tokens=False)
    return tokenizer.encode(text)


def run_one(model, tokenizer, prompt: str) -> str:
    import mlx.core as mx
    from mlx_lm.generate import generate_step

    tokens: list[int] = []
    for token, _ in generate_step(mx.array(encode(tokenizer, prompt)), model, max_tokens=prereg.MAX_NEW_TOKENS):
        if token in tokenizer.eos_token_ids:
            break
        tokens.append(token)
        text = tokenizer.decode(tokens, skip_special_tokens=True)
        if "\n" in text.lstrip():
            break
    return tokenizer.decode(tokens, skip_special_tokens=True)


def existing_keys(path: Path) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    return {(row["model"], row["id"]) for row in map(json.loads, path.open())}


def main() -> None:
    from mlx_lm import load

    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default=",".join(prereg.MODEL_ROSTER), help="for smoke tests; the report only reads roster models")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    items = [json.loads(line) for line in FIXTURES.open()]
    if args.limit:
        items = items[: args.limit]
    RAW.parent.mkdir(parents=True, exist_ok=True)
    seen = set() if args.overwrite else existing_keys(RAW)
    with RAW.open("w" if args.overwrite else "a") as handle:
        for model_id in args.models.split(","):
            print(f"loading {model_id}", flush=True)
            model, tokenizer = load(model_id)
            for done, item in enumerate(items, 1):
                if (model_id, item["id"]) in seen:
                    continue
                output = run_one(model, tokenizer, item["prompt"])
                handle.write(json.dumps({"model": model_id, **item, "output": output}) + "\n")
                handle.flush()
                print(f"{model_id} {done}/{len(items)}", flush=True)


if __name__ == "__main__":
    main()
