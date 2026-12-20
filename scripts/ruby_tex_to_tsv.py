#!/usr/bin/env python3
"""
Convert raw-poem-with-latex.tex (tab-separated: author, title, genre, body with \\ruby{...}{...})
back to a TSV/CSV aligned with raw/smaller-set.csv: id, author, title, genre, body.

Handles multiline bodies when the body field opens with ASCII " and closes on a later line
with a trailing " (e.g. 杜甫《登岳陽樓》).
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def parse_ruby_tex_lines(lines: list[str]) -> list[tuple[str, str, str, str]]:
    records: list[tuple[str, str, str, str]] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        parts = line.split("\t", 3)
        if len(parts) != 4:
            raise ValueError(
                f"Line {i + 1}: expected 4 tab-separated fields, got {len(parts)}: {line[:120]!r}..."
            )
        author, title, genre, body = parts
        if body.startswith('"') and not body.endswith('"'):
            i += 1
            while i < n:
                body += "\n" + lines[i]
                if lines[i].endswith('"'):
                    break
                i += 1
        if body.startswith('"') and body.endswith('"') and len(body) >= 2:
            body = body[1:-1]
        records.append((author, title, genre, body))
        i += 1
    return records


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "input",
        nargs="?",
        default="raw/raw-poem-with-latex.tex",
        help="Path to tab-separated ruby .tex source",
    )
    p.add_argument(
        "-o",
        "--output",
        default="raw/smaller-set-with-ruby.tsv",
        help="Output path (.tsv or .csv)",
    )
    p.add_argument(
        "--format",
        choices=("tsv", "csv"),
        default="tsv",
        help="tsv: tab-separated like smaller-set.csv; csv: RFC4180 comma-separated",
    )
    args = p.parse_args()
    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"Not found: {in_path}", file=sys.stderr)
        return 1
    text = in_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    rows = parse_ruby_tex_lines(lines)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.format == "tsv":
        with out_path.open("w", encoding="utf-8", newline="") as f:
            for idx, (a, t, g, b) in enumerate(rows, start=1):
                f.write(
                    "\t".join(
                        [
                            str(idx),
                            a.replace("\t", " "),
                            t.replace("\t", " "),
                            g.replace("\t", " "),
                            b.replace("\t", " "),
                        ]
                    )
                    + "\n"
                )
    else:
        with out_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(
                f,
                dialect="excel",
                quoting=csv.QUOTE_MINIMAL,
                lineterminator="\n",
            )
            for idx, (a, t, g, b) in enumerate(rows, start=1):
                w.writerow([idx, a, t, g, b])

    print(f"Wrote {len(rows)} rows to {out_path} ({args.format})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
