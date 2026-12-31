#!/usr/bin/env python3
"""Parse the Johab ruby chapter into raw/poems-annotated.json.

Reads raw/1-poems-johab.tex so regenerating the typeset chapter cannot
destroy the reading source. Jyutping is decoded from the stored Johab.
Glosses and translations are left empty for the fill scripts.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from johab_decode import DecodeError, reading_for_honzi  # noqa: E402

RUBY_JC = re.compile(r"\\ruby\{([^}]+)\}\{\\jc\{([^}]*)\}\}")
RUBY_BARE = re.compile(r"\\ruby\{([^}]+)\}\{([^\\}][^}]*)\}")


def _read_braced(text: str, start: int) -> tuple[str, int]:
    if start >= len(text) or text[start] != "{":
        raise ValueError(f"expected '{{' at {start}: {text[start:start+40]!r}")
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
        i += 1
    raise ValueError(f"unclosed brace at {start}")


CLAUSE_SPLIT = re.compile(r"(?<=[，。！？；])")
HAN = re.compile(r"[\u3400-\u9fff]")
PUNCT = set("，。！？；、：")


def repair_ruby_field(tex: str) -> str:
    """Replace abandoned PUA ruby with Johab \\jc{...} using the repair table."""

    def repl(match: re.Match[str]) -> str:
        honzi, payload = match.group(1), match.group(2)
        johab, _jp = reading_for_honzi(honzi, payload, is_johab=False)
        return f"\\ruby{{{honzi}}}{{\\jc{{{johab}}}}}"

    return RUBY_BARE.sub(repl, tex)


def parse_ruby_stream(tex: str) -> list[dict]:
    """Tokenize a ruby field into honzi readings, punctuation, and notes."""
    tokens: list[dict] = []
    i = 0
    n = len(tex)
    while i < n:
        if tex.startswith(r"\ruby{", i):
            m_jc = RUBY_JC.match(tex, i)
            if m_jc:
                honzi, johab = m_jc.group(1), m_jc.group(2)
                johab, jp = reading_for_honzi(honzi, johab, is_johab=True)
                tokens.append(
                    {
                        "kind": "char",
                        "honzi": honzi,
                        "jcz": johab,
                        "jyutping": jp,
                        "gloss": "",
                    }
                )
                i = m_jc.end()
                continue
            m_bare = RUBY_BARE.match(tex, i)
            if m_bare:
                honzi, payload = m_bare.group(1), m_bare.group(2)
                johab, jp = reading_for_honzi(honzi, payload, is_johab=False)
                tokens.append(
                    {
                        "kind": "char",
                        "honzi": honzi,
                        "jcz": johab,
                        "jyutping": jp,
                        "gloss": "",
                    }
                )
                i = m_bare.end()
                continue
            raise ValueError(f"unparsed ruby at {tex[i:i+40]!r}")
        if tex.startswith(r"\par", i):
            i += 4
            continue
        ch = tex[i]
        if ch in "（(":
            close = "）" if ch == "（" else ")"
            end = tex.find(close, i)
            if end < 0:
                raise ValueError(f"unclosed note at {tex[i:i+40]!r}")
            note_tex = tex[i : end + 1]
            tokens.append({"kind": "note", "tex": repair_ruby_field(note_tex)})
            i = end + 1
            continue
        if ch in PUNCT or ch in "？?！!":
            tokens.append({"kind": "punct", "text": ch})
            i += 1
            continue
        if ch.isspace():
            i += 1
            continue
        # leftover honzi without ruby, keep as a note-like fragment
        tokens.append({"kind": "raw", "text": ch})
        i += 1
    return tokens


def tokens_to_lines(tokens: list[dict]) -> list[dict]:
    lines: list[dict] = []
    chars: list[dict] = []
    notes_after: dict[int, list[str]] = {}
    pending_notes: list[str] = []

    def flush(punct: str) -> None:
        nonlocal chars, pending_notes
        if not chars and not punct:
            return
        line_chars = []
        for idx, ch in enumerate(chars):
            item = {
                "honzi": ch["honzi"],
                "jcz": ch["jcz"],
                "jyutping": ch["jyutping"],
                "gloss": ch.get("gloss", ""),
            }
            extra = notes_after.get(idx)
            if extra:
                item["note"] = "".join(extra)
            line_chars.append(item)
        lines.append({"punct": punct, "chars": line_chars})
        chars = []
        notes_after.clear()
        pending_notes = []

    for tok in tokens:
        kind = tok["kind"]
        if kind == "char":
            chars.append(tok)
            if pending_notes:
                notes_after.setdefault(len(chars) - 1, []).extend(pending_notes)
                pending_notes = []
        elif kind == "note":
            if chars:
                notes_after.setdefault(len(chars) - 1, []).append(tok["tex"])
            else:
                pending_notes.append(tok["tex"])
        elif kind == "punct":
            flush(tok["text"])
        elif kind == "raw":
            pending_notes.append(tok["text"])
    flush("")
    return [line for line in lines if line["chars"]]


def parse_chapter(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    poems: list[dict] = []
    needle = r"\tangpoemheading{"
    pos = 0
    while True:
        found = text.find(needle, pos)
        if found < 0:
            break
        i = found + len(r"\tangpoemheading")
        pid_s, i = _read_braced(text, i)
        author, i = _read_braced(text, i)
        title, i = _read_braced(text, i)
        genre, i = _read_braced(text, i)
        body_cmd = text.find(r"\tangpoembody", i)
        if body_cmd < 0:
            raise ValueError(f"poem {pid_s} missing body")
        body, i = _read_braced(text, body_cmd + len(r"\tangpoembody"))
        tokens = parse_ruby_stream(body)
        poems.append(
            {
                "id": int(pid_s),
                "author_tex": repair_ruby_field(author),
                "title_tex": repair_ruby_field(title),
                "genre_tex": repair_ruby_field(genre),
                "translation": "",
                "lines": tokens_to_lines(tokens),
            }
        )
        pos = i
    poems.sort(key=lambda p: p["id"])
    return poems


def validate(poems: list[dict]) -> None:
    if [p["id"] for p in poems] != list(range(1, 322)):
        raise SystemExit(f"expected ids 1..321, got {len(poems)} poems")
    missing = []
    body_chars = 0
    for poem in poems:
        if not poem["lines"]:
            missing.append(f"poem {poem['id']} has no lines")
        for line in poem["lines"]:
            for ch in line["chars"]:
                body_chars += 1
                for key in ("honzi", "jcz", "jyutping"):
                    if not ch.get(key):
                        missing.append(f"poem {poem['id']} {ch.get('honzi')} missing {key}")
    if missing:
        raise SystemExit("validation failed:\n" + "\n".join(missing[:20]))
    print(f"parsed {len(poems)} poems, {body_chars} body characters", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--src",
        type=Path,
        default=BOOK / "raw" / "1-poems-johab.tex",
    )
    ap.add_argument(
        "--out",
        type=Path,
        default=BOOK / "raw" / "poems-annotated.json",
    )
    args = ap.parse_args()
    try:
        poems = parse_chapter(args.src)
    except DecodeError as exc:
        raise SystemExit(str(exc)) from exc
    validate(poems)
    args.out.write_text(
        json.dumps(poems, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
