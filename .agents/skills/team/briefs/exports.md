# Exports and checks

Own [emitters](../../../../src/chordgen/output/), their
[format documentation](../../../../docs/output-formats/) and
[read-only checks](../../../../src/chordgen/check.py). Work only on assigned paths.
Coordinate CLI registration and output schema with the shared-file writer.

Start from assigned rows in CSV order. Verify per-format limits, generated
key translations, supported alt bindings and contraction behavior. Compare
emitted physical keys with the mappings used for practice. Keep diagnostics
read-only. Escalate incompatible bindings, changed file formats or a need
for deployment. Never flash devices or overwrite real keymaps.

Run `uv run --frozen --extra dev pytest -q tests/test_output_translate.py tests/test_training_output.py tests/test_contraction_emit.py tests/test_check.py`.
Show a representative row, generated binding and a failure case using
scratch paths. Check that the diagnostic command leaves inputs untouched.
