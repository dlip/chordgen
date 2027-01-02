# Runtime and distribution

## Python installation

The installable package is `chordgen` from `src/chordgen` with console entry `chordgen.cli:app`.
[pyproject.toml](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/pyproject.toml) specifies Python 3.11+, the uv_build backend, dependencies and extras.
`uv.lock` resolves them for frozen runs.
`.python-version` and the Nix environment (`devenv.nix`, `devenv.yaml` and lock) select 3.11.14 for development.
Use a Python and C++ runtime compatible with the SciPy and NumPy binaries on the host.

Typer and Rich provide the command surface, Pydantic and PyYAML load settings, and jsonschema2md renders the schema.
The vocabulary path uses openpyxl and English morphology uses PatternLite.
Install NLTK corpora `wordnet`, `wordnet_ic` and `sentiwordnet` for parity with CI.
Python generation uses process pools, tqdm and SciPy.
Textual, Rich and the packaged stylesheet drive the terminal apps, fsrs schedules cards, and EbookLib and Beautiful Soup extract EPUB text.
The CLI defaults `TEXTUAL_SMOOTH_SCROLL` to `0` before importing the apps, respecting an explicit environment override.
Worker processes and timers belong to the invoking command.
No resident service coordinates the files.

## Generated inputs

The [schema](../schema.md) includes the default YAML structures and the nested settings for both keyboard families, inflection, assignment, exports and practice.
Run `uv run chordgen schema` from the repository root with a valid disposable config and CSV.
The generator renders the model's JSON schema, substitutes `~/` for ordinary `/home/USER/` and `/Users/USER/` prefixes and formats nonempty object defaults or lists containing objects as YAML.
Other home paths can leak into scalar defaults, so inspect the result before sharing it.

Run `uv run blood/tables.py` from the root when configuration defaults, layouts, forms or overrides change.
The [checked-in tables](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/src/tables.blood) contain reusable JSON literals in functions named `<name>_data`.
The `defaults` object omits the home-dependent file path.
`layouts`, `fingers`, `bans`, `switches` and `directions` provide keyboard data.
`forms`, `verb_overrides`, `non_pluralizable`, `non_pluralizable_suffixes`, `analytic`, `pronouns`, `numbers` and `modals` provide Chordgen's English policy.
The standalone build consumes these directly.
Native command defaults also include the remaining sections of the Python config model, including all exporter settings, practice settings and theme.
Home-relative paths use portable placeholders without embedding the build user's directory.
The build uses checked-in, reproducible data, so invoking a command never runs the generator.
The frozen comparison suite checks those defaults against a fresh Python config in a disposable home.
The [English library](https://github.com/dlip/chordgen/tree/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/pattern-en) maintains grammar and the ordered verb lexicon separately.

## Native installation

`blood/workspace.blood` contains the executable and `pattern-en` packages, each with a `package.blood` manifest.
The executable enters `chordgen.main` and depends on the local library, CSV and YAML.
The library uses regex.
`blood/package.lock` pins external packages.
From `blood/`, run `blood pkg fetch` and `blood build --release -o chordgen-blood`.
The resulting generation executable runs without Python or downloaded language corpora.
Keep the [binary notice](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/NOTICE) and the library's `pattern-en/NOTICE` with their respective distributions.
The repository also includes a top-level `LICENSE`.

## Verification and release

The [development guide](../development.md) covers local setup and documentation.
Run `uv run --frozen --extra dev pytest -q` from the root with an isolated HOME, cached language data and disposable output paths.
Tests under `tests/test_*.py` cover the following boundaries.

| Area | Test module suffixes |
| --- | --- |
| Word sources, additions, morphology | `pipeline`, `add`, `alt_generator` |
| Models, scoring and matching | `chord`, `utils`, `keyboards`, `key_replacement`, `assigner`, `gen` |
| Practice, state and reporting | `srs`, `keyboard_view`, `learn_logic`, `drill_pool`, `drill_scores`, `book`, `analysis`, `difficult` |
| Emission and diagnostics | `output_translate`, `training_output`, `contraction_emit`, `check` |
| Cross-CLI fixtures | `blood` builds a release executable if Blood is available and otherwise skips |

Under `.github/workflows/`, `blood.yml` runs on push and pull request on Ubuntu 24.04 with a checksum-pinned Blood 0.0.25 Linux x86-64 toolchain.
It fetches packages, runs `blood --frozen lint` and `blood --frozen test --release` in `blood/`, downloads the three NLTK corpora and runs `uv run --frozen --extra dev pytest -q tests/test_blood.py` at the root.
`docs.yml` builds the Material site from `mkdocs.yml` with the docs extra and strict MkDocs, then deploys the site artifact to Pages on main pushes or manual dispatch.
`workflow.yml` runs `uv build` and `uv publish` to PyPI on published releases.
Repository guidance lives in `AGENTS.md` and the design, team and overseer skills.
The team briefs, feature delivery guide and `.agents/skills/team/scripts/features.py` support development coordination and remote design inspection outside the installed CLI.
