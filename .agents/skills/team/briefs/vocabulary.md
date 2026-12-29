# Vocabulary and inflection

Own source normalization and category selection in [vocab](../../../../src/chordgen/vocab/)
and [manual additions](../../../../src/chordgen/add.py), Python
[alt generation](../../../../src/chordgen/alt_generator.py), the native
[adapter](../../../../blood/src/english.blood) and [pattern-en](../../../../blood/pattern-en/README.md).
Work only on assigned paths.

Preserve user-edited rows, source-defined floating frequencies, contraction
handling, base-form checks and alt-slot order. Keep Python on PatternLite.
Keep general morphology separate from Chordgen overrides. Hand off the
input row, expected category, base and three slots to generation. Coordinate
changes to shared columns, config, generated tables or data licenses first.

Run `uv run --frozen --extra dev pytest -q tests/test_pipeline.py tests/test_add.py tests/test_alt_generator.py`
and the [native checks](../SKILL.md#verify-and-hand-off) when relevant.
Show a regular form, an exception, an unseen word and a preserved manual
slot. Escalate ambiguous source semantics or parity differences.
