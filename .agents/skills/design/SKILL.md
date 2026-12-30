---
name: design
description: "Use $design baseline to document Chordgen, $design to draft a capability, or $design ready to publish a reviewed Chordgen design for implementation."
---

# Design Chordgen

Follow the [team policy](../team/SKILL.md#project-policy) for trust, target,
local Orca setup, delegation, concurrency, protection, integration and cleanup.
Check [project rules](../../../AGENTS.md). Run Git from the repository root.
Only the authorized publisher can approve and publish a ready design.
A ready ref authorizes implementation. Only [explicit ship](../team/SKILL.md#ship)
can publish implementation.
Protect unrelated work. Reuse the right draft checkout or start from a
clean checkout. Never reset, stash or overwrite someone else's work.

## Writing a specification

Keep `docs/design/index.md` as a map of the product. Organize the linked
documents by enduring capability. Explain user journeys, domain rules,
data and state transitions, architecture, interfaces, dependencies, build
and operational constraints. Include examples, defaults, failure behaviour,
compatibility and enough detail to reconstruct an equivalent product.
Link authoritative schemas and reusable inputs. Make the specification
understandable without reading the implementation or earlier conversations.

Write in the present tense, as if the product already works this way.
Keep headings stable and put one behaviour per line. Use Git for change
history and keep implementation plans, assignments and progress out of
the product description. For removal, describe the resulting behaviour
where silence could mean either deletion or omission.

## Design baseline

Invoke `$design baseline` separately after installing these skills on the target.

1. Fetch the trusted remote and start or resume `wip/baseline` from the
   latest `origin/dlip/blood`. Record the source revision and inventory every entry point, module and existing
   specification. Include background work, configuration and migrations.
2. Use the [team roster](../team/SKILL.md#route-the-work) and
   [dispatch rules](../team/SKILL.md#schedule-and-dispatch). Parallelize
   independent areas with one writer per document. Start from the
   [product overview](../../../README.md), [configuration schema](../../../docs/schema.md),
   [CSV contract](../../../docs/concepts/chords-csv.md) and
   [development guide](../../../docs/development.md). Link existing sources
   from the index and close gaps with observed behavior.
   - Trace setup and add through normalization, category selection, alts
     and hand edits. Compare [Python generation](../../../src/chordgen/gen.py)
     with [Blood generation](../../../blood/src/pipeline.blood), including
     keyboard constraints, family weighting, matching and recovery.
   - Follow saved rows into [outputs](../../../src/chordgen/output/),
     check diagnostics, learned identity, FSRS cards, practice and analysis.
     Inventory every [Typer command](../../../src/chordgen/cli.py), the
     [standalone CLI](../../../blood/README.md), generated inputs, docs,
     CI and packaging. Use the [team checks](../team/SKILL.md#verify-and-hand-off).
     Preserve user files by isolating HOME and all configured destinations.
3. Distinguish observed behaviour from intentional requirements. Ask the
   user about meaningful ambiguities. Report confirmed bugs separately.
   Leave production code unchanged.
4. Have fresh reviewers check both directions. Map the product inventory
   to the docs for omissions and check each documented contract against
   the running product, tests or source. Resolve unexplained mismatches.
5. Pick a representative journey across a real boundary with a failure
   case. Have independent QA prepare identical black-box checks for the
   original and a reconstruction. Give a fresh agent an isolated scratch
   workspace with only the design, declared dependencies and required
   non-code inputs. Withhold original code, history and evaluation tests.
   Compare results and refine the documents until the sample passes.
   Report coverage, gaps and any unavailable isolation or review. A sample
   only demonstrates the tested slice. One useful sample runs a tiny
   dictionary with a pinned base and a learned alt through preview and
   accepted generation. Also check a rejected conflict. Compare CSV,
   progress and exit status. Use synthetic fixtures and withhold expected
   outputs from the reconstruction agent.
6. Present the baseline for human review. Wait for explicit
   [ship](../team/SKILL.md#ship) to deliver the approved documentation to
   the existing target. The shipping coordinator [retires `wip/baseline`](../team/SKILL.md#retire-shipped-branches)
   by default after verified delivery. Never promote the baseline to a
   feature branch. Begin feature work once the complete reviewed baseline
   and local skills are present on the target.

## Draft a feature

Invoke `$design <feature>` after the reviewed baseline and skills reach the target.

- Choose a stable, unique lowercase slug such as `layout-preview`. Reserve
  `baseline` for onboarding. Check existing local and remote branches before
  creating `wip/<slug>`. Resume a matching draft without losing edits.
- Start at the latest target commit. For a stacked design, start at the
  parent's exact published **design commit** from the inspection command
  below. Record its full ID as the design base. For multiple dependencies,
  stack on one parent and record all direct prerequisites. Inspect the
  others for context. Keep their changes out of the child's diff.
- Identify dependencies by stable slug. Reject missing prerequisites,
  self-dependencies and cycles. A merged prerequisite can be identified
  from its integration history even after its branch disappears.
- Clarify behaviour with the user, edit the canonical documents directly
  and review additions, changes and removals against the recorded base.
  Include staged, unstaged and new files. Check for ignored documents.
  Keep the draft under `wip/` even when the user asks to save or push it.
  A draft push needs explicit authorization separate from `ship`. It never
  starts implementation.
- Put these Git trailers on the last design commit, replacing the example
  values. Repeat `Depends-On` for each direct prerequisite or omit it.
  Preserve the original design base across draft revisions.

```text
Feature-Id: layout-preview
Depends-On: layout-import
Design-Base: <full starting commit ID>
```

## Publish a ready design

Invoke `$design ready <feature> [p0-p3]`.

The user requests publication here. Use p0 for urgent, p1 for high, p2
for normal (default) and p3 for low. Reprioritization changes the prefix
and preserves the slug, commit and dependencies.

1. Confirm the intended draft and reviewed diff. Commit only authorized
   design files with the trailers above. Check `git diff <design-base> HEAD`
   for unrelated files and a real design change. Never rewrite a published
   draft to add metadata.
2. Verify the repository and publisher per [project policy](../team/SKILL.md#project-policy).
   Check that push credentials belong to the approved publisher. Fetch `origin`. Inspect the local draft or a published parent from the
   project root with
   `python3 .agents/skills/team/scripts/features.py origin dlip/blood BRANCH`.
   Check the reported base, design revision and dependencies. Require
   the draft tip to equal the reviewed design commit. Resolve drift
   before promotion.
3. Hold the shared lock in the team policy. Recheck the design, target
   and draft tips. Publish exactly that tip as `pN/<slug>` on `origin`. Require a new
   destination. For a published draft, verify its tip is included in the
   reviewed result. Atomically create the new ref and retire the old ref
   using expected-tip leases. For example, with a published draft, set
   `old` and `new` to full refs such as `refs/heads/wip/exports` and
   `refs/heads/p2/exports`, `prior` to the fetched draft ID and `design`
   to the reviewed tip. Set `remote=origin`. The old-ref deletion requires
   authorization to retire that specific draft during promotion. If that
   authorization is missing, preserve it and request clarification.

   ```sh
   git push --atomic --no-follow-tags \
     "--force-with-lease=${new}:" "--force-with-lease=${old}:${prior}" \
     "$remote" "${design}:${new}" ":${old}"
   ```

   For a local-only draft omit the old ref's lease and deletion. Never
   overwrite the destination. Stop on collisions, unsupported atomic pushes
   or active writers. Do not disturb an open review or assigned team.
4. Verify remote refs and publisher activity before renaming the matching
   local branch and setting its upstream. Return the clean authoring checkout to its previous branch
   so it does not hold the feature open during cleanup. On uncertain results
   inspect before retrying. Report the branch and design commit. Leave team launch
   to [`$overseer run`](../overseer/SKILL.md). Never launch from this skill.

For a design correction requested by an active team, pause that assignment.
Draft from its published design, retaining the same slug and original base.
After human review, allow an update to that same ready ref only if it still
points at the expected design and the update fast-forwards it. If code has
already been published, reconcile with the team before changing the ref.
Resume the original assignment on the new design.
