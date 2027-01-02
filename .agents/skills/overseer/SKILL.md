---
name: overseer
description: "Use $overseer run to supervise Chordgen feature teams in Orca and retire shipped branches and worktrees. Use $overseer status for read-only progress."
---

# Launch and clean up feature teams

Operate from the trusted controlling checkout in Chordgen's primary Orca
chat. Apply the [team policy](../team/SKILL.md#project-policy) and
[Orca dispatch rules](../team/SKILL.md#schedule-and-dispatch) for actor
verification, local agent selection, setup, limits and cleanup. Use Git,
Python 3.8+ and local Orca. Check `git --version`, `python3 --version` and
`orca --version`. Load `orca skills get orchestration` once per session
before dispatch. If prerequisites or authority are missing, report it and
retain workspaces. Follow [baseline onboarding](../design/SKILL.md#design-baseline)
before feature launches. `$overseer status` uses known state only.

Your responsibilities end at launch and cleanup. Leave priorities,
prerequisites, implementation decisions, fixes, review and merges to
the user and the relevant skills. Relay questions and blockers. Never
make product decisions for a team. Status requests have no side effects.

## $overseer run

1. Resume one coordinator for this project. Inspect existing runs, tasks,
   dispatches and Orca worktrees before starting anything. Reuse the same
   run when possible. Never take over a live or unverifiable coordinator.
   Match by repository, feature slug, published revision and actual Orca
   identity. Reconcile finished tasks and pending cleanup first.
2. Check the trusted remote URLs and fetch `origin`. Confirm both the
   skills and reviewed baseline are on `origin/dlip/blood`. From the trusted
   checkout use the [inspection script](../team/scripts/features.py) with
   `python3 .agents/skills/team/scripts/features.py origin dlip/blood`.
   Only consider the returned published designs from authorized publishers
   under the project's policy. The script checks Git structure only.
   Verify the user's publication of each exact tip separately before
   starting any worker or setup hooks. Require a reviewed docs-only diff
   and explicit matching design trailers. Never treat Git author text as authorization. Ignore drafts,
   local-only branches, unrelated refs and merged tips. Report inspection
   errors. Reconcile already implemented branches with their original run.
   The priority prefix is only a namespace filter. Never rank branches,
   read dependency graphs or choose a base from a prerequisite.
3. Fill up to two active feature teams in discovery order. Each uses
   the regular worker limit from the [team policy](../team/SKILL.md#project-policy).
   A team includes its specialists. Count existing starts and uncertain launches against
   capacity. Skip assigned slugs, duplicate refs and unresolved ownership.
   Use one named Orca task per feature. Record the branch, expected tip,
   repository and design commit in the task brief. Keep the run, task,
   dispatch, host and actual worktree identity from the receipt.
4. Use `orca orchestration worker-start --environment local` with the
   task, the team's verified [development model flags](../team/SKILL.md#development-model),
   the team's setup policy,
   `--worktree new-child --name <slug>` and
   `--base-branch <published-ref>` pointing at the fetched design branch.
   Give the worker the expected commit and require it to verify HEAD
   before any edits. Check the receipt and actual checkout. Orca can
   create a differently named local branch. The published ref is the
   design source. Only the existing team ship target receives implementation.
   Never create a second checkout of an assigned feature.
   For a proven existing managed workspace use its exact selector without
   creation flags. Follow the installed parallel-start and recovery guides.
5. Explicitly assign the worker as feature coordinator. Request
   `$team implement <published-branch>` in that workspace, with the
   expected revision, project policy and completion evidence described
   in [feature delivery](../team/feature.md). Allow it to coordinate its own specialists.
   Do not pass broader privileges. Follow receipt instructions and yield
   for Orca wake-ups. Never poll or inspect worker terminals.

On a user request or wake, reconcile and fill free slots again. A blocked
team reports its state, settles its assignment and keeps its workspace.
Relay an integration event to waiting teams via their original dispatch
within capacity. They decide whether to resume. Avoid repeated retries
on unchanged inputs. For other failures preserve the assignment and
report the blocker. Use `$overseer run` to resume after interruption or
discover new pushes when idle. No background watcher is installed.

## Cleanup after verified delivery

A finished dispatch may have failed or be awaiting explicit ship. Leave the
team and worktree intact until the coordinator reports verified integration.
The overseer never ships or merges. Follow the [shipping boundary](../team/SKILL.md#ship).

1. Under the shared lock, fetch the trusted remote. Match the exact
   workspace, host, run, slug, approved design, delivered commit and
   integration ID to the recorded handoff. Verify the delivery trailers
   and actual implementation diff. In a branch-only delivery the ready
   branch stays at the design commit. Use
   `python3 .agents/skills/team/scripts/features.py origin dlip/blood BRANCH --verify-merge DESIGN INTEGRATION`
   with full IDs. Here the helper's first commit is the expected **published
   ref tip**, so it must be the design ID. Separately require
   `git merge-base --is-ancestor "$delivered" "$integration"` and that the
   verified integration is in the freshly fetched target. Require the
   exact recorded tip if the ready ref still exists. An absent ref alone
   proves nothing. Stop on drift, ambiguous trailers, squash without
   ancestry, dirty checkout, failed checks or missing approvals.
2. Verify no live or stacked work depends on this workspace. Check users,
   terminals, helpers and other runs. Preserve shared, adopted, root and
   ambiguous workspaces, valuable ignored files, untracked or modified
   files, submodule changes and any unmerged local commits. Release only
   settled owned workers according to Orca recovery guidance.
3. From outside the child, use
   `orca worktree rm --environment local --worktree "$selector" --json`
   with the recorded exact selector. Follow the team's existing hook
   policy. Never force, bypass a failed hook or run broad cleanup. Check
   the removal receipt and actual worktree list. Delete only a recorded,
   integrated temporary local branch with safe Git deletion after checking
   its current tip.
4. By default [retire the shipped design branch](../team/SKILL.md#retire-shipped-branches)
   locally and on `origin` under the same lock. Use the approved **design**
   ID for the lease. The implementation commit is on `dlip/blood`.
   This also applies when resuming verified delivery after the child
   worktree is already gone. Never recreate a workspace for cleanup.
5. Record delivery separately from cleanup. Stop on uncertainty, preserve
   the remainder and report blockers. Retry only unverified steps. Never
   restart implementation because cleanup failed.
