"""Greedy evaluation of the preregistered roster through a local Ollama server."""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path

from . import prereg
from .fixtures import OUT as FIXTURES, digest
from .rawfile import dump_rows, read_rows, write_atomically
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


def resume_state(path: Path, fixtures_sha: str, digests: dict[str, str]) -> set[tuple[str, str]]:
    """Keys already answered. Refuses to continue a file written for other fixtures
    or other model weights, and removes a half-written final line."""
    if not path.exists():
        return set()
    rows, truncated = read_rows(path)
    for row in rows:
        if row.get("fixtures_sha256") != fixtures_sha:
            raise SystemExit(f"{path} was written for different fixtures; rerun with --overwrite")
        if row["model"] in digests and row.get("model_digest") != digests[row["model"]]:
            raise SystemExit(f"{path} holds {row['model']} outputs from a different digest; rerun with --overwrite")
    if truncated:
        write_atomically(path, dump_rows(rows))
    return {(row["model"], row["id"]) for row in rows}


def run(
    models: list[str], items: list[dict], out: Path, fixtures_sha: str, host: str = HOST, overwrite: bool = False
) -> None:
    digests = model_digests(host)
    missing = [m for m in models if m not in digests]
    if missing:
        raise SystemExit("not pulled in Ollama: " + ", ".join(missing) + " (ollama pull <model>)")
    out.parent.mkdir(parents=True, exist_ok=True)
    seen = set() if overwrite else resume_state(out, fixtures_sha, digests)
    with out.open("w" if overwrite else "a") as handle:
        for model in models:
            for done, item in enumerate(items, 1):
                if (model, item["id"]) in seen:
                    continue
                output = generate(host, model, item["prompt"])
                row = {
                    "model": model, "model_digest": digests[model], "fixtures_sha256": fixtures_sha,
                    **item, "output": output,
                }
                handle.write(json.dumps(row) + "\n")
                handle.flush()
                seen.add((model, item["id"]))
                print(f"{model} {done}/{len(items)}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default=",".join(prereg.MODEL_ROSTER), help="for smoke tests; the report only reads roster models")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    text = FIXTURES.read_text()
    if digest(text) != prereg.FIXTURES_SHA256:
        raise SystemExit(f"{FIXTURES} does not match the preregistered hash")
    items = [json.loads(line) for line in text.splitlines()]
    run(args.models.split(","), items[: args.limit] if args.limit else items, RAW, digest(text), overwrite=args.overwrite)


if __name__ == "__main__":
    main()
