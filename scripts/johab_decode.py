#!/usr/bin/env python3
"""Decode Jyutcitzi Johab clusters back to Jyutping.

The anthology stores seated Johab as seat + combining tone. A reverse
table is built by encoding every attested and generated Jyutping syllable.
"""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

JCZ_ROOT = Path("/Users/bon/Documents/jcz/jcz-grand-migration")
if str(JCZ_ROOT) not in sys.path:
    sys.path.insert(0, str(JCZ_ROOT))

from jczspec.inventory import FINALS, ONSETS  # noqa: E402
from jczspec.johab import to_johab  # noqa: E402
from jczspec.parse import parse_syllable  # noqa: E402
from jczspec.syllable_seat import compose, to_johab_commit  # noqa: E402

# Abandoned PUA readings that never migrated to Johab.
PUA_JYUTPING: dict[str, str] = {
    "出": "ceot1",
    "術": "seot6",
    "述": "seot6",
    "卹": "seot1",
    "律": "leot6",
    "栗": "leot6",
    "慄": "leot6",
}


class DecodeError(ValueError):
    pass


def encode_syllable(jyutping: str) -> str:
    parses = parse_syllable(jyutping)
    if not parses:
        raise DecodeError(f"cannot parse {jyutping}")
    parse = parses[0]
    if compose(parse) is not None:
        return to_johab_commit(parse)
    spelled = to_johab(parse)
    if not spelled:
        raise DecodeError(f"empty johab for {jyutping}")
    return spelled


def _candidate_syllables() -> list[str]:
    onsets = [""] + list(ONSETS)
    finals = list(FINALS)
    tones = ["", "1", "2", "3", "4", "5", "6"]
    out: list[str] = []
    for onset in onsets:
        for final in finals:
            for tone in tones:
                out.append(f"{onset}{final}{tone}")
    for stem in ("m", "ng", "hng"):
        for tone in tones:
            out.append(f"{stem}{tone}")
    try:
        import pycantonese
        from pycantonese.data.rime_cantonese import CHARS_TO_JYUTPING

        for readings in CHARS_TO_JYUTPING.values():
            out.extend(readings.split())
    except Exception:
        pass
    # Preserve first spelling if two candidates encode alike.
    seen: set[str] = set()
    unique: list[str] = []
    for syl in out:
        if syl not in seen:
            seen.add(syl)
            unique.append(syl)
    return unique


@lru_cache(maxsize=1)
def johab_to_jyutping_table() -> dict[str, str]:
    table: dict[str, str] = {}
    for syl in _candidate_syllables():
        try:
            johab = encode_syllable(syl)
        except DecodeError:
            continue
        table.setdefault(johab, syl)
    return table


def decode_johab(johab: str) -> str:
    table = johab_to_jyutping_table()
    jp = table.get(johab)
    if not jp:
        raise DecodeError(f"cannot decode johab {[hex(ord(c)) for c in johab]}")
    return jp


def reading_for_honzi(honzi: str, payload: str, *, is_johab: bool) -> tuple[str, str]:
    """Return (johab, jyutping), repairing abandoned PUA when needed."""
    if is_johab:
        return payload, decode_johab(payload)
    jp = PUA_JYUTPING.get(honzi)
    if not jp:
        raise DecodeError(f"no PUA repair for {honzi!r} payload {[hex(ord(c)) for c in payload]}")
    return encode_syllable(jp), jp
