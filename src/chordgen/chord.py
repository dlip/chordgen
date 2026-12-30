from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import NotRequired, TypedDict
import csv
import hashlib
import json


class Option(TypedDict):
    chord: str
    score: int


class Chord(TypedDict):
    word: str
    chord: str
    pinned: str
    category: str
    frequency: str
    alt1: str
    alt2: str
    alt3: str
    debug: NotRequired[str]
    options: list[Option] | None


CSV_FIELDS = (
    "word",
    "chord",
    "pinned",
    "category",
    "frequency",
    "alt1",
    "alt2",
    "alt3",
)

PINNED_VALUES = frozenset({"", "false", "true"})


def is_pinned(chord: Chord) -> bool:
    """Return whether a row's assigned chord is explicitly pinned.

    Rows loaded from current CSVs always have a ``pinned`` value. The
    missing-key fallback preserves the pre-column convention for callers
    constructing legacy rows directly.
    """
    if "pinned" not in chord:
        return bool(chord.get("chord")) and not chord.get("frequency")
    return (chord.get("pinned") or "").strip().lower() == "true"


def normalize_pinned(chord: Chord, *, legacy: bool) -> Chord:
    """Add a canonical pin value, inferring it for a legacy CSV row."""
    if legacy:
        chord["pinned"] = (
            "true" if chord.get("chord") and not chord.get("frequency") else "false"
        )
    else:
        chord["pinned"] = (chord.get("pinned") or "").strip().lower()
    return chord


def load_file(file: Path) -> list[Chord]:
    with open(file) as f:
        reader = csv.DictReader(f)
        legacy = "pinned" not in (reader.fieldnames or [])
        chords: list[Chord] = [
            normalize_pinned(line, legacy=legacy) for line in reader
        ]
        return chords


def _active_alts(row: Chord) -> Iterator[tuple[str, int]]:
    if row.get("chord"):
        for slot in (1, 2, 3):
            alt = (row.get(f"alt{slot}") or "").strip()
            if alt and alt != row["word"]:
                yield alt, slot


def build_alt_index(chords: list[Chord]) -> dict[str, tuple[str, int, str]]:
    """Map every non-empty alt form to ``(base_word, slot, chord)``.

    Used by drill and book modes to surface alt-slot words alongside
    their base. Collisions keep the first occurrence to mirror the
    duplicate-chord policy in :func:`validate_chords`.
    """
    out: dict[str, tuple[str, int, str]] = {}
    for c in chords:
        for alt, slot in _active_alts(c):
            out.setdefault(alt, (c["word"], slot, c["chord"]))
    return out


@dataclass(frozen=True)
class PracticeMapping:
    word: str
    base: str
    chord: str
    slot: int = 0
    frequency: str = ""
    record: int = field(default=0, compare=False)

    @property
    def hint(self) -> str:
        return self.chord + (str(self.slot) if self.slot else "")

    def fingerprint(self, keyboard_kind: str, layout: list[list[str]] | None) -> str:
        payload = [self.word, self.base, sorted(self.chord), self.slot,
                   keyboard_kind, layout]
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()


def build_repertoire(chords: list[Chord]) -> dict[str, PracticeMapping]:
    """Assigned standalone forms, with primary precedence and first alt owner.

    Lookup keys are case-insensitive; prompts preserve the CSV spelling.
    """
    rows: dict[str, Chord] = {}
    out: dict[str, PracticeMapping] = {}
    standalone = [(i, c) for i, c in enumerate(chords, 1) if c.get("category") != "contraction"]
    for record, c in standalone:
        word = c["word"]
        rows.setdefault(word.lower(), c)
        if c.get("chord"):
            out.setdefault(word.lower(), PracticeMapping(
                word, word, c["chord"], frequency=c.get("frequency", ""), record=record,
            ))
    for record, owner in standalone:
        for word, slot in _active_alts(owner):
            row = rows.get(word.lower(), {})
            out.setdefault(word.lower(), PracticeMapping(
                word, owner["word"], owner["chord"], slot, row.get("frequency", ""), record,
            ))
    return out


def mapping_fingerprints(
    repertoire: dict[str, PracticeMapping],
    keyboard_kind: str,
    layout: list[list[str]] | None,
) -> dict[str, str]:
    return {m.word: m.fingerprint(keyboard_kind, layout) for m in repertoire.values()}


def validate_chords(chords: list[Chord]):
    used = {}

    for chord in chords:
        c = chord["chord"]
        if c:
            sorted_chord = "".join(sorted(c))
            if sorted_chord in used:
                raise Exception(
                    f"Error: chord '{c}' for word {chord['word']} already used by {used[sorted_chord]}"
                )

            used[sorted_chord] = chord["word"]
