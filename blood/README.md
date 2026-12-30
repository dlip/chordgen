# chordgen-blood

`chordgen-blood gen` generates chords and English alt forms in a single
executable. On a 2,000-word dictionary it finished in **48.8 ms**, about
**263× faster than Python**. Both CLIs produced byte-identical
`chords.csv` and `progress.json` files.

## Build and run

Run these commands from the `blood/` directory. The first build fetches the
dependencies pinned in [package.lock](package.lock).

```sh
blood build --release -o chordgen-blood
./chordgen-blood gen --dry-run
./chordgen-blood gen --preserve-learned
```

The first command after the build previews changes without writing files.
The second updates the CSV while keeping learned chords and their alt slots.
If another row would take over a learned form or its mapping would change,
protection rejects the entire proposal without writing, even with
`--dry-run` or `--yes`. Resolve the reported CSV entries and retry.
Plain `gen` asks before replacing learned mappings. Use `--yes` or `-y` to
accept those changes automatically.

The CLI reads `~/.config/chordgen/config.yaml` and uses `gen.file` for the
dictionary. Select another config with `-c` or `--config`. **Progress always
comes from `~/.config/chordgen/progress.json`**, even with a custom config.

The CLI follows symlinks and preserves each file's Unix permission bits.
If progress changes, it stages both outputs before replacing either file.
If the progress rename fails, it restores the original CSV. If restoration
also fails, the error names the recovery copy. A crash between renames can
still interrupt the update.

Run `chordgen-blood analyze novel.epub --limit 10` to see
[coverage and learning suggestions](../docs/commands/analyze.md) for a
local text. Add `--baseline-wpm 60` to compare measured recall times with
typing at 60 WPM. The report leaves your progress and reading position intact.

Run `chordgen-blood difficult --limit 10` for a read-only report of
[lapses and recall times](../docs/commands/difficult.md). It uses the
same dictionary and progress paths as generation.

Run [`./chordgen-blood check --limit 10`](../docs/commands/check.md) to inspect
the saved dictionary, layout, export bindings and learning progress without
writing files. Errors return status 1. The limit caps examples per group.

Run `./chordgen-blood output` to export the saved dictionary in the
[configured formats](../docs/commands/output.md). It leaves progress alone.
Use the Python CLI for practice. See the [generation guide](../docs/commands/gen.md) for
configuration and assignment behavior.

## Create a dictionary

Run `chordgen-blood setup` to create a default config and seed the dictionary
from SUBTLEX-US. For British English, use `chordgen-blood setup --source subtlex-uk`.
Both commands reuse [cached archives](../docs/commands/setup.md) offline.
An existing dictionary is kept unless you pass `--force`. Back up hand edits
before replacing it. Run `gen` separately to assign chords.

## Performance

| Implementation | Median runtime | Peak memory | Installed size |
| --- | ---: | ---: | ---: |
| Python and SciPy | 12.84 s | 5,214 MiB | 297.88 MiB |
| Standalone Blood | 48.8 ms | 16.7 MiB | 2.21 MiB |

The standalone install was **99.3% smaller** than the Python install.

### How we measured

- **Environment** — Linux x86-64, Intel Core i7-12700H, CPython 3.11.14,
  Blood 0.0.25 release builds, and `OPENBLAS_NUM_THREADS=1`. The Python
  baseline was Chordgen 2.4.0 at `8ebcaf7`.
- **Runtime** — Median wall time of three fresh processes per implementation,
  rotating their order each round. Each run started from identical copies of
  the config, dictionary, and progress, with language data already downloaded.
  Timing included startup, generation, and writes via `gen --yes`. Builds
  and input restoration were excluded.
- **Memory** — Peak sampled proportional set size (PSS) across the process
  tree in a separate run. Sampling intervals were 50 ms for Python
  and 5 ms for standalone Blood. Short peaks may be missed.
- **Size** — File sizes in a fresh Python environment with production
  dependencies versus the standalone release executable. The Python
  interpreter, external language data, and system libraries were excluded.
  The Linux executable uses system glibc.

These results describe one workload. Word lengths, keyboard constraints,
assignment tiers, and Python worker startup can all affect the speedup.

## What changed

Blood prunes invalid chord prefixes during scoring and uses sparse
minimum-cost matching to assign chords. It pools frequency weights across
covered forms, respects priority tiers, and retries words whose base form
didn't receive a chord.

The standalone CLI reads the files, generates alt forms, and manages
learning progress in the same process. It runs without Python, SciPy,
NLTK, or a separate language data directory.

The local [pattern-en package](pattern-en/README.md) implements English
inflection in Blood. It includes PatternLite's ordered noun rules, verb
dictionary, fallback rules for unknown verbs, and adjective grading.
[Chordgen's adapter](src/english.blood) applies its own overrides and
selects which forms belong in the alt slots. Only the Blood CLI uses
this package. The Python CLI continues to use PatternLite.

## Compatibility and tests

The standalone and Python outputs also matched byte for byte after clearing
unpinned chords and alts, and on a directional keyboard with debug output
and `--preserve-learned`. A separate comparison with PatternLite 3.6
matched all 382,096 individual results across noun forms, adjective
grades, verb lemmas, and conjugations. This covers the tested inputs.
Preview unfamiliar dictionaries with `--dry-run`.

Run the same native checks as CI from this directory.

```sh
blood pkg fetch
blood --frozen lint
blood --frozen test --release
```

Run the [CLI comparison tests](../tests/test_blood.py) from the repository root.

```sh
uv run --extra dev pytest tests/test_blood.py
```

Run `uv run blood/tables.py` from the repository root after changing
Chordgen's keyboard layouts, defaults, or overrides. This refreshes the
[Chordgen tables](src/tables.blood) only. The grammar and verb lexicon
live in `pattern-en` and build directly from Blood source. Include
[NOTICE](NOTICE) when distributing the binary.
