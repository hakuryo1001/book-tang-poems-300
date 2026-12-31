#!/usr/bin/env python3
"""Emit chapters/1-poems.tex from raw/poems-annotated.json."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent.parent
WRAP_AFTER = 8

SYLLABLE = re.compile(r"[A-Za-z]+[1-6]")
NAME_RUN = re.compile(r"[A-Za-z]+[1-6](?:[\s~]+[A-Za-z]+[1-6])*")

# English glosses that are capitalised but are not proper names.
NOT_NAME_GLOSS = {
    "I",
    "River",
    "Yellow",
    "Son",
    "Long",
    "Jade",
    "Gate",
    "Pass",
    "Dragon",
    "City",
    "Buddha",
    "Brahma",
}

# Translation readings that differ from the stack Jyutping.
# The value is the honzi span that carries that name.
HONZI_FOR_RUN = {
    ("lam4", "tou4"): ("臨洮",),
    ("ping4", "joeng4"): ("平陽",),
    ("wai6", "cing1"): ("衛青",),
    ("hok6", "laan4"): ("賀蘭",),
    ("soeng1", "sing4"): ("雙成",),
    ("kuk1", "lei5"): ("渠黎",),
    ("lo4", "fau4"): ("羅敷",),
    ("tong4", "tong4"): ("瞿唐", "瞿塘"),
    ("tin1", "mou5"): ("天姥",),
    ("sim3",): ("剡",),
    ("sam1",): ("參",),
    ("ging1",): ("井",),
    ("taai3", "hong4"): ("太行",),
    ("gaa2", "ji5"): ("賈生",),
    ("gwok3", "ngai6"): ("郭隗",),
    ("geoi1", "san1"): ("劇辛",),
    ("ngok6", "ji6"): ("樂毅",),
    ("ziu6",): ("昭",),
    ("ping4", "lok6"): ("平樂",),
    ("waai4", "ji3"): ("淮西",),
    ("tong1",): ("湯",),
    ("wong4",): ("望",),
    ("fung4", "loi4"): ("蓬山",),
    ("mou4", "zyu3"): ("烏珠",),
    ("gau1", "ci4"): ("龜茲",),
    ("gwik1",): ("郭",),
    ("ng4",): ("巫", "吳", "武"),
    ("lam4", "jing1"): ("臨潁",),
    ("jin1", "kau1"): ("延秋",),
    ("waa4", "mun4"): ("花門",),
    ("ze6", "on1"): ("謝傅",),
    ("zai2", "bak1"): ("薊北",),
    ("sung3", "jyu6"): ("宋玉",),
    ("ji1", "jan5"): ("伊",),
    ("leoi5", "soeng6"): ("呂",),
    ("siu1", "ho4"): ("蕭",),
    ("cai4",): ("岐",),
    ("zau1", "jyu6"): ("周郎",),
    ("mei6", "joeng1"): ("未央", "維揚"),
    ("jung4",): ("戎",),
    ("git3", "sek6"): ("碣石",),
    ("sin4", "jyu4"): ("單于",),
    ("wan5", "hei2"): ("令尹",),
    ("wang4", "tong4"): ("橫塘",),
    ("ngo6", "zau1"): ("沃洲",),
    ("wong4", "zeon3"): ("王濬",),
    ("zyu1", "coek3"): ("朱雀",),
    ("wong4", "hei1", "zi1"): ("羲之",),
    ("tou4", "jyun4", "ming4"): ("陶",),
}


def gloss_tex(text: str) -> str:
    escaped = latex_escape(text)
    if " " in text or "\\-" in escaped or len(text) < 11:
        return escaped
    # Single long glosses do not hyphenate under the Chinese line-breaking
    # rules, so give TeX a discretionary break near the middle.
    preferred = {
        "chrysanthemum": r"chrys\-anthemum",
        "thoroughfare": r"thorough\-fare",
        "platanifolia": r"platani\-folia",
    }
    if text in preferred:
        return preferred[text]
    mid = max(4, len(escaped) // 2)
    return escaped[:mid] + r"\-" + escaped[mid:]


def latex_escape(text: str) -> str:
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("#", r"\#")
        .replace("_", r"\_")
    )


def bare_syllable(token: str) -> str:
    return re.sub(r"[1-6]$", "", token.lower())


def join_name(run: str) -> str:
    return "".join(bare_syllable(part) for part in SYLLABLE.findall(run))


def rewrite_names(text: str) -> str:
    return NAME_RUN.sub(lambda match: join_name(match.group(0)), text)


def name_runs(text: str) -> list[tuple[str, ...]]:
    runs: list[tuple[str, ...]] = []
    buf: list[str] = []
    for part in re.split(r"([A-Za-z]+[1-6])", text or ""):
        if SYLLABLE.fullmatch(part or ""):
            buf.append(part.lower())
        elif buf and re.fullmatch(r"[\s~]+", part or ""):
            continue
        else:
            if buf:
                runs.append(tuple(buf))
                buf = []
    if buf:
        runs.append(tuple(buf))
    return runs


def name_gloss(gloss: str) -> bool:
    return bool(gloss) and gloss[:1].isupper() and gloss not in NOT_NAME_GLOSS


def gloss_covers(span: list[dict]) -> bool:
    glosses = [ch["gloss"] for ch in span]
    if len(span) == 1:
        return name_gloss(glosses[0])
    return len(set(glosses)) == 1 and name_gloss(glosses[0])


def verse_line(text: str) -> str:
    text = " ".join(str(text).split())
    text = text.replace(" -- ", " --- ").replace("--", "---")
    glued = re.sub(r"([A-Za-z]+[1-6]) (?=[A-Za-z]+[1-6])", r"\1~", text)
    while glued != text:
        text = glued
        glued = re.sub(r"([A-Za-z]+[1-6]) (?=[A-Za-z]+[1-6])", r"\1~", text)
    for i, ch in enumerate(text):
        if ch.isalpha():
            text = text[:i] + ch.upper() + text[i + 1 :]
            break
    return rewrite_names(text)


def column_width(n: int) -> str:
    n = max(1, min(n, WRAP_AFTER))
    # Guide centres: 52 pt for five characters, 40 pt for seven.
    if n <= 5:
        return "52pt"
    if n == 6:
        return "46pt"
    if n == 7:
        return "40pt"
    return "34pt"


def find_honzi(chars: list[dict], honzi: str, claimed: set[int]) -> int | None:
    line = "".join(ch["honzi"] for ch in chars)
    start = 0
    while True:
        i = line.find(honzi, start)
        if i < 0:
            return None
        if not any(j in claimed for j in range(i, i + len(honzi))):
            return i
        start = i + 1


def match_run(
    chars: list[dict],
    run: tuple[str, ...],
    claimed: set[int],
    lexicon: dict[tuple[str, ...], set[str]],
) -> tuple[int, int] | None:
    n = len(run)
    toned: list[tuple[int, int]] = []
    toneless: list[tuple[int, int]] = []
    glossed: list[tuple[int, int]] = []
    for i in range(len(chars) - n + 1):
        if any(j in claimed for j in range(i, i + n)):
            continue
        span = chars[i : i + n]
        readings = [ch["jyutping"].lower() for ch in span]
        if readings == list(run):
            toned.append((i, n))
        elif [bare_syllable(item) for item in readings] == [
            bare_syllable(item) for item in run
        ]:
            toneless.append((i, n))
        elif gloss_covers(span):
            glossed.append((i, n))
    if toned:
        return toned[0]
    if toneless:
        return toneless[0]
    if glossed:
        return glossed[0]
    for honzi in HONZI_FOR_RUN.get(run, ()):
        found = find_honzi(chars, honzi, claimed)
        if found is not None:
            return found, len(honzi)
    return None


def mark_line(
    chars: list[dict],
    text: str,
    lexicon: dict[tuple[str, ...], set[str]],
) -> dict[int, tuple[int, str, bool]]:
    """Map span start to (length, joined stack Jyutping, gloss is the name)."""
    claimed: set[int] = set()
    marked: dict[int, tuple[int, str, bool]] = {}
    runs = name_runs(text)
    order = sorted(range(len(runs)), key=lambda k: -len(runs[k]))
    for k in order:
        hit = match_run(chars, runs[k], claimed, lexicon)
        if hit is None:
            continue
        start, length = hit
        label = "".join(
            bare_syllable(chars[start + i]["jyutping"]) for i in range(length)
        )
        marked[start] = (length, label, gloss_covers(chars[start : start + length]))
        claimed.update(range(start, start + length))

    i = 0
    while i < len(chars):
        if i in claimed or not name_gloss(chars[i]["gloss"]):
            i += 1
            continue
        j = i + 1
        while (
            j < len(chars)
            and j not in claimed
            and chars[j]["gloss"] == chars[i]["gloss"]
            and name_gloss(chars[j]["gloss"])
        ):
            j += 1
        label = "".join(bare_syllable(chars[k]["jyutping"]) for k in range(i, j))
        marked[i] = (j - i, label, True)
        claimed.update(range(i, j))
        i = j
    return marked


def emit_char(ch: dict, jyutping: str, gloss: str) -> str:
    note = ch.get("note") or ""
    return (
        f"\\tangstack{{\\jc{{{ch['jcz']}}}}}{{{ch['honzi']}}}"
        f"{{{latex_escape(jyutping)}}}{{{gloss_tex(gloss)}}}{{{note}}}"
    )


def emit_piece(
    chars: list[dict], marked: dict[int, tuple[int, str, bool]], offset: int
) -> str:
    parts: list[str] = []
    i = 0
    while i < len(chars):
        abs_i = offset + i
        if abs_i in marked:
            length, label, _name_gloss_span = marked[abs_i]
            for k in range(length):
                ch = chars[i + k]
                # Jyutping stays syllabic and toned: mou2 ling4.
                # The joined toneless name belongs on the gloss line.
                gloss = label if length == 1 else ""
                parts.append(emit_char(ch, ch["jyutping"], gloss))
            if length > 1:
                parts.append(
                    f"\\tangnamespan{{{length}}}{{{latex_escape(label)}}}"
                )
            i += length
            continue
        ch = chars[i]
        gloss = (
            bare_syllable(ch["jyutping"])
            if name_gloss(ch["gloss"])
            else ch["gloss"]
        )
        parts.append(emit_char(ch, ch["jyutping"], gloss))
        i += 1
    return "".join(parts)


def require_char(poem_id: int, ch: dict) -> None:
    for key in ("honzi", "jcz", "jyutping", "gloss"):
        if not ch.get(key):
            raise SystemExit(f"poem {poem_id} {ch.get('honzi')} missing {key}")


def wrap_cuts(n: int, marked: dict[int, tuple[int, str, bool]]) -> list[int]:
    cuts = [0]
    while cuts[-1] < n:
        start = cuts[-1]
        end = min(start + WRAP_AFTER, n)
        for span_start, (length, _label, _gloss) in marked.items():
            span_end = span_start + length
            if span_start < end < span_end:
                end = span_start
        if end <= start:
            end = min(start + max(WRAP_AFTER, 1), n)
        cuts.append(end)
    return cuts


def emit_body(poem: dict, lexicon: dict[tuple[str, ...], set[str]]) -> str:
    pid = poem["id"]
    lines = poem["lines"]
    translations = poem.get("translation_lines") or []
    if len(translations) != len(lines):
        raise SystemExit(
            f"poem {pid} has {len(translations)} translation lines "
            f"for {len(lines)} clauses"
        )
    rows: list[str] = []
    for line, text in zip(lines, translations):
        cleaned = latex_escape(verse_line(text))
        if not cleaned:
            raise SystemExit(f"poem {pid} has an empty translation line")
        chars = line["chars"]
        for ch in chars:
            require_char(pid, ch)
        marked = mark_line(chars, text, lexicon)
        punct = line.get("punct") or ""
        cuts = wrap_cuts(len(chars), marked)
        for index in range(len(cuts) - 1):
            start, end = cuts[index], cuts[index + 1]
            piece = chars[start:end]
            last = index == len(cuts) - 2
            width = column_width(
                min(len(chars), WRAP_AFTER) if len(chars) > WRAP_AFTER else len(chars)
            )
            stacks = emit_piece(piece, marked, start)
            if last:
                rows.append(
                    f"\\tangpoemline{{{width}}}{{{stacks}}}{{{punct}}}{{{cleaned}}}"
                )
            else:
                rows.append(f"\\tangpoemrow{{{width}}}{{{stacks}}}{{}}")
    return "\n".join(rows)


def jyutping_tex(text: str) -> str:
    return latex_escape(rewrite_names(text)).replace(" ", "~")


def emit_poem(poem: dict, lexicon: dict[tuple[str, ...], set[str]]) -> str:
    pid = poem["id"]
    title = rewrite_names(poem.get("title_en") or "")
    author = poem.get("author_jyutping") or ""
    if not title or not author:
        raise SystemExit(f"poem {pid} missing English title or author Jyutping")
    body = emit_body(poem, lexicon)
    return (
        f"% tang-poem id={pid}\n"
        f"\\tangpoemheading{{{pid}}}{{{poem['author_tex']}}}"
        f"{{{poem['title_tex']}}}{{{poem['genre_tex']}}}"
        f"{{{latex_escape(title)}}}{{{jyutping_tex(author)}}}\n"
        f"\\tangpoembody{{\n{body}\n}}\n"
        f"\\tangpoemend\n\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=BOOK / "raw" / "poems-annotated.json")
    ap.add_argument("--out", type=Path, default=BOOK / "chapters" / "1-poems.tex")
    args = ap.parse_args()
    poems = json.loads(args.json.read_text(encoding="utf-8"))
    if [p["id"] for p in poems] != list(range(1, 322)):
        raise SystemExit("JSON must contain poems 1..321 in order")
    lexicon: dict[tuple[str, ...], set[str]] = {}
    header = (
        "% Auto-generated by scripts/annotated_to_1_poems_tex.py — do not edit by hand.\n"
        "% Source: raw/poems-annotated.json\n"
        "% Headings keep ruby; each Chinese line carries its English line beneath it.\n\n"
        "% 唐詩三百首 is not a chapter - do not add it you dumbfuck\n"
    )
    args.out.write_text(
        header + "".join(emit_poem(p, lexicon) for p in poems),
        encoding="utf-8",
    )
    print(f"wrote {len(poems)} poems to {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
