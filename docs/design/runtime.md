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

Run `uv run blood/tables.py` from the root when generation defaults, layouts, forms or overrides change.
The [checked-in tables](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/src/tables.blood) contain reusable JSON literals in functions named `<name>_data`.
The `defaults` object omits the home-dependent file path.
`layouts`, `fingers`, `bans`, `switches` and `directions` provide keyboard data.
`forms`, `verb_overrides`, `non_pluralizable`, `non_pluralizable_suffixes`, `analytic`, `pronouns`, `numbers` and `modals` provide Chordgen's English policy.
The standalone build consumes these directly.
The [English library](https://github.com/dlip/chordgen/tree/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/pattern-en) maintains grammar and the ordered verb lexicon separately.

## Native installation

`blood/workspace.blood` contains the executable and `pattern-en` packages, each with a `package.blood` manifest.
The executable enters `chordgen.main` and depends on the local library, CSV and YAML.
The library uses regex.
`blood/package.lock` pins external packages.
From `blood/`, run `blood pkg fetch` and `blood build --release -o chordgen-blood`.
The resulting `chordgen-blood` binary is the only application file required at runtime.
The release includes compiled English policy and lexical data, settings, scheduler, translations, document readers, terminal resources and themes.
It runs with an empty executable search path and no Python installation, downloaded language corpus, source checkout or separate helper commands.
The native package manifests and lock cover the in-process dependencies needed to build it.
Ordinary operating system services, platform libraries, terminal and system certificate trust remain available.
Only an uncached vocabulary download requires network access.
Runtime-created dictionaries, configuration, caches, practice history and exports belong to the user and stay outside the installation.
The executable keeps its own name alongside the Python entry point.
Installation and upgrades never replace the Python command or initialize or reset a user's data.
Keep the [binary notice](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/NOTICE) and the library's `pattern-en/NOTICE` with their respective distributions.
The repository also includes a top-level `LICENSE`.

### Standalone compatibility

The release build on the existing Linux x86-64 CI target exercises all ten commands from a separate working directory with only the executable on hand.
The distribution contains the binary and applicable notices, with provenance for embedded data and any additional native libraries.
Build and comparison tools can use Python, including the developer-only schema command.
The existing Python package and publication workflow remain available independently.

A clean-home run uses a synthetic cached vocabulary, previews and accepts assignments, adds a word, checks the result and writes all five formats.
A second run opens existing Python data and exercises generation, editing, checking and export on a directional keyboard with matching export settings.
Use identical copied inputs for each implementation and compare CSV cells, export bytes, report values, documented exit statuses and exact identities.
Check native preservation of extra columns separately from Python's lossy add rewrite.
Exercise a rejected learned-owner change, a declined write, malformed input and an unwritable destination.
Verify that a rejected generation or a read-only command leaves every input and destination untouched.
Run both practice directions with fixed UTC times and terminal input, including an interrupted session, a graduated alt, an unassisted recall, a drill record and an EPUB resume.
Opening a native save in Python and a Python save in Blood preserves scheduling state, learned identity, scores and cursors.
Compare terminal events and visible state independently of escape sequences.
The native comparison suite requires an actual release build and treats a skipped native run as missing evidence.
A cold-cache download is checked separately from the reproducible offline journey.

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
