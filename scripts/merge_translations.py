#!/usr/bin/env python3
"""Merge translation JSON shards into raw/poems-annotated.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

BOOK = Path(__file__).resolve().parent.parent
SHARDS = [
    BOOK / "raw" / "translations-001-080.json",
    BOOK / "raw" / "translations-081-160.json",
    BOOK / "raw" / "translations-161-240.json",
    BOOK / "raw" / "translations-241-321.json",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=BOOK / "raw" / "poems-annotated.json")
    args = ap.parse_args()
    poems = json.loads(args.json.read_text(encoding="utf-8"))
    merged: dict[str, str] = {}
    for shard in SHARDS:
        if not shard.exists():
            raise SystemExit(f"missing {shard}")
        data = json.loads(shard.read_text(encoding="utf-8"))
        merged.update({str(k): str(v).strip() for k, v in data.items()})
    missing = []
    for poem in poems:
        text = merged.get(str(poem["id"]), "")
        if not text:
            missing.append(poem["id"])
        poem["translation"] = text
    if missing:
        raise SystemExit(f"missing translations for ids {missing[:20]}")
    args.json.write_text(json.dumps(poems, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"merged {len(poems)} translations into {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
