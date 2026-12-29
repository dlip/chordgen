# Generation

Own [generation](../../../../src/chordgen/gen.py), [scoring](../../../../src/chordgen/scorer.py),
[keyboards](../../../../src/chordgen/keyboards/), [assignment](../../../../src/chordgen/assigner.py)
and the corresponding [Blood pipeline](../../../../blood/src/pipeline.blood),
[scoring](../../../../blood/src/score.blood), [tiers](../../../../blood/src/main.blood)
and [matching](../../../../blood/src/match.blood). Work only on assigned paths.

Trace prefix-preserving candidates through replacements, effort and penalties.
Use the actual sparse minimum-cost implementation. Generate alts before
assignment, count covered utility once, and retry orphaned forms. Preserve
sorted-key uniqueness, pins, learned reservations, row order and extra columns.
Escalate tie changes, new configuration or changes to practice identity.

Run `uv run --frozen --extra dev pytest -q tests/test_assigner.py tests/test_gen.py tests/test_keyboards.py tests/test_key_replacement.py`
and the [native and parity checks](../SKILL.md#verify-and-hand-off). Show
the input, selected chords, recovery or blocked rows, debug costs and a
second run on the same data. Use both keyboard types for shared changes.
