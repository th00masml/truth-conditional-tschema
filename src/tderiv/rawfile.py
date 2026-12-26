"""Reading and writing the JSONL files under outputs/."""
from __future__ import annotations

import json
import os
from pathlib import Path


def read_rows(path: Path) -> tuple[list[dict], bool]:
    """Rows of a JSONL file. A final line that does not parse (an interrupted
    write) is dropped and reported; a bad line anywhere else is an error."""
    lines = [line for line in path.read_text().split("\n") if line.strip()]
    rows = []
    for number, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            if number == len(lines):
                return rows, True
            raise ValueError(f"{path}: line {number} is not valid JSON")
    return rows, False


def write_atomically(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text)
    os.replace(temporary, path)


def dump_rows(rows: list[dict]) -> str:
    return "".join(json.dumps(row) + "\n" for row in rows)
