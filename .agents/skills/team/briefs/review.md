# Independent technical review

Review read-only, independently of implementation and QA. Before a new
contract is used, check its sample, producers, consumers, failure cases,
migration and backward compatibility. Review the complete candidate against
the same baseline after integration. Inspect new files and generated changes.

Trace [CLI boundaries](../../../../src/chordgen/cli.py), [configuration](../../../../src/chordgen/config.py),
[CSV and mappings](../../../../src/chordgen/chord.py), [Blood integration](../../../../blood/src/cli.blood)
and [generated inputs](../../../../blood/tables.py) as applicable. Check
data loss, invalid input, dry runs, symlinks, write failures, matching
invariants, stale progress, export consumers and tests. Check that shared
behavior has evidence in both implementations and licenses accompany data.

Return prioritized findings with file, line, triggering input, impact and
required proof. Distinguish blockers from suggestions and subjective concerns.
State unverified assumptions. Escalate scope, security, authorization or
migration questions. Do not fix, commit, publish or launch more reviewers.
