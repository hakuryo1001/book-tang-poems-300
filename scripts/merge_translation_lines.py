#!/usr/bin/env python3
"""Merge clause-lineated translation shards into raw/poems-annotated.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

BOOK = Path(__file__).resolve().parent.parent
SHARDS = [
    BOOK / "raw" / "translation-lines-001-080.json",
    BOOK / "raw" / "translation-lines-081-160.json",
    BOOK / "raw" / "translation-lines-161-240.json",
    BOOK / "raw" / "translation-lines-241-321.json",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=BOOK / "raw" / "poems-annotated.json")
    args = ap.parse_args()
    poems = json.loads(args.json.read_text(encoding="utf-8"))
    merged: dict[str, list[str]] = {}
    for shard in SHARDS:
        if not shard.exists():
            raise SystemExit(f"missing {shard}")
        data = json.loads(shard.read_text(encoding="utf-8"))
        for key, lines in data.items():
            if not isinstance(lines, list):
                raise SystemExit(f"{shard} id {key} is not a list")
            merged[str(key)] = [str(line).strip() for line in lines]
    missing = []
    bad = []
    for poem in poems:
        lines = merged.get(str(poem["id"]), [])
        if len(lines) != len(poem["lines"]) or any(not line for line in lines):
            bad.append(poem["id"])
        if not lines:
            missing.append(poem["id"])
        poem["translation_lines"] = lines
    if missing:
        raise SystemExit(f"missing translation lines for ids {missing[:20]}")
    if bad:
        raise SystemExit(f"clause/line mismatch or empty lines for ids {bad[:20]}")
    args.json.write_text(json.dumps(poems, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"merged {len(poems)} lineated translations into {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
