"""Greedy evaluation of the preregistered roster through a local Ollama server."""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path

from . import prereg
from .fixtures import OUT as FIXTURES
from .score import RAW

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")


def _call(host: str, path: str, payload: dict | None = None) -> dict:
    if not host.startswith("http"):
        host = "http://" + host
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(host.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


def model_digests(host: str) -> dict[str, str]:
    return {entry["name"]: entry.get("digest", "") for entry in _call(host, "/api/tags")["models"]}


def generate(host: str, model: str, prompt: str) -> str:
    reply = _call(host, "/api/chat", {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0, "seed": prereg.SEED, "num_predict": prereg.MAX_NEW_TOKENS},
    })
    return reply["message"]["content"]


def existing_keys(path: Path) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    return {(row["model"], row["id"]) for row in map(json.loads, path.open())}


def run(models: list[str], items: list[dict], out: Path, host: str = HOST, overwrite: bool = False) -> None:
    digests = model_digests(host)
    missing = [m for m in models if m not in digests]
    if missing:
        raise SystemExit("not pulled in Ollama: " + ", ".join(missing) + " (ollama pull <model>)")
    out.parent.mkdir(parents=True, exist_ok=True)
    seen = set() if overwrite else existing_keys(out)
    with out.open("w" if overwrite else "a") as handle:
        for model in models:
            for done, item in enumerate(items, 1):
                if (model, item["id"]) in seen:
                    continue
                output = generate(host, model, item["prompt"])
                row = {"model": model, "model_digest": digests[model], **item, "output": output}
                handle.write(json.dumps(row) + "\n")
                handle.flush()
                print(f"{model} {done}/{len(items)}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default=",".join(prereg.MODEL_ROSTER), help="for smoke tests; the report only reads roster models")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    items = [json.loads(line) for line in FIXTURES.open()]
    run(args.models.split(","), items[: args.limit] if args.limit else items, RAW, overwrite=args.overwrite)


if __name__ == "__main__":
    main()
