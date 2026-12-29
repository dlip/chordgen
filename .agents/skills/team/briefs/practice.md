# Practice and progress

Own [FSRS state](../../../../src/chordgen/srs.py), [keyboard display](../../../../src/chordgen/keyboard_view.py),
[learn](../../../../src/chordgen/learn.py), [drill](../../../../src/chordgen/drill.py),
[book](../../../../src/chordgen/book.py), [analysis](../../../../src/chordgen/analysis.py)
and native [progress](../../../../blood/src/progress.blood) and
[save handling](../../../../blood/src/save.blood). Work only on assigned paths.

Agree on repertoire and fingerprint semantics with the shared-file writer.
Distinguish case-insensitive deduplication from exact progress keys. Check
primary precedence, physical layout, sorted keys, base, alt slot, legacy
migration, separate recall and speed samples and learned protection.
Escalate any destructive migration, new persistence format or unclear ownership.

Run `uv run --frozen --extra dev pytest -q tests/test_srs.py tests/test_learn_logic.py tests/test_drill_pool.py tests/test_drill_scores.py tests/test_book.py tests/test_analysis.py tests/test_difficult.py tests/test_keyboard_view.py`.
Use [parity checks](../SKILL.md#verify-and-hand-off) for persistence. Show
before and after records for a learned alt, a changed mapping, an unaffected
card and a declined write. Use synthetic progress and an isolated home.
