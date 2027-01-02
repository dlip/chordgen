# Development

Contributing to chordgen, working on the codebase, or building the
docs site locally.

## Clone the repo

```sh
git clone https://github.com/dlip/chordgen.git
cd chordgen
```

## Project skills

The `dlip/blood` branch includes three optional skills in `.agents/skills/`.
Use `$team` for a development task or review. With no task, it reports
readiness without starting workers.

For design-driven work, start with the [product map](design/index.md).
It links each capability to its command guides and distinguishes intended
behaviour from known bugs in the baseline.
Use `$design` to draft a feature on a `wip/` branch. Publishing a reviewed
design with `$design ready` authorizes implementation by an Orca team.
Only the trusted publisher's ready branches qualify.

Use `$overseer status` to inspect progress or `$overseer run` to launch
eligible teams. Shipping requires an explicit `ship` request. See
`.agents/skills/team/SKILL.md` for the target, permissions and checks.

After verified integration, the overseer removes the feature's temporary
worktree, local implementation branch and matching local and remote ready
branches. Baseline shipping also retires `wip/baseline`. Ask to keep a
branch if you still need it. Cleanup skips unrelated drafts and stops if
a branch has moved or is still in use. The target history retains the
design and delivery commits for dependent work.

## Environment

### Nix

- Install [Nix](https://nixos.org/download/) or use NixOS.
- Add `devenv` to your packages.
- Run `devenv shell` or use the
  [shell hook](https://devenv.sh/auto-activation/).

### Non-nix

- Install [Python 3.11.14](https://www.python.org/downloads/release/python-31114/).
- Install `uv`:

  ```sh
  pip install uv
  ```

## Running

```sh
uv run chordgen --help
```

## Tests

```sh
uv sync --extra dev
uv run pytest
```

Fixed-time parity between the native Blood FSRS scheduler
(`blood/src/fsrs.blood`) and pinned Python `fsrs` 6.3.1 is verified by
`tests/test_blood_fsrs.py` against `tests/fixtures/fsrs_parity.json`
(including bidirectional `Card.from_dict` continuation).

## Docs

The site is built with
[MkDocs Material](https://squidfunk.github.io/mkdocs-material/):

```sh
uv sync --extra docs
uv run mkdocs serve     # live preview at http://localhost:8000
uv run mkdocs build     # build to ./site
```

The site is published to GitHub Pages from the `main` branch via
[`.github/workflows/docs.yml`](https://github.com/dlip/chordgen/blob/main/.github/workflows/docs.yml).

## Regenerating the config schema

`docs/schema.md` is auto-generated from the pydantic models in
`src/chordgen/config.py`. Whenever you add or change a config knob:

```sh
uv run chordgen schema
```

Commit the regenerated `docs/schema.md` alongside your code change.
