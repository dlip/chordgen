# Chordgen product map

Chordgen turns a vocabulary into simultaneous key presses and teaches the resulting mappings.
The user owns the dictionary after setup.
Generation, firmware export and practice are separate operations that exchange files.
Changing a CSV does not update a device or prove that its installed bindings agree with practice.

This baseline describes [source revision 7dc193d](https://github.com/dlip/chordgen/tree/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8) on `dlip/blood` (2.4.0).
The [product overview](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/README.md), [home page](../index.md), [quickstart](../quickstart.md) and [chording guide](../concepts/chording.md) describe the user experience.
The capability pages specify the normal contract and call out observed limitations separately.
A limitation records what a user can encounter without prescribing that future versions repeat it.

## From words to practice

| Journey | Capability | User references |
| --- | --- | --- |
| Choose a layout, file and outputs | [Command and file boundaries](interfaces.md) | [Configuration](../configuration.md), [generated schema and defaults](../schema.md), [CSV contract](../concepts/chords-csv.md) |
| Seed, edit and extend a dictionary | [Vocabulary and inflection](vocabulary.md) | [Setup](../commands/setup.md), [add](../commands/add.md) |
| Preview, protect learned families and accept assignments | [Generation](generation.md), [saving a generation](interfaces.md#preview-and-acceptance) | [Gen](../commands/gen.md), [standalone CLI](runtime.md#native-installation) |
| Check mappings and prepare files for installation | [Checks and exports](exports.md) | [Check](../commands/check.md), [output](../commands/output.md) |
| Schedule reviews and try a text | [Practice and progress](practice.md) | [Learn](../commands/learn.md), [drill](../commands/drill.md), [book](../commands/book.md) |
| Decide what to practise next | [Practice and progress](practice.md) | [Analyze](../commands/analyze.md), [difficult](../commands/difficult.md) |
| Build, verify or distribute | [Runtime and distribution](runtime.md) | [Development](../development.md), [changelog](../changelog.md) |

## Standalone Blood workflows

One [Blood executable](runtime.md#native-installation) runs all ten end-user commands without Python or external helper commands.
The same files work with the Python CLI, which remains the reference implementation and provides developer tooling such as `schema`.
Use `chordgen-blood` in place of `chordgen` in the journeys below.

| Workflow | Standalone entry points | Contract |
| --- | --- | --- |
| Create or extend the dictionary | `setup`, `add` | [Sources, manual edits and inflection](vocabulary.md) |
| Assign and preserve mappings | `gen` | [Generation](generation.md) and [acceptance](interfaces.md#preview-and-acceptance) |
| Verify and export | `check`, `output` | [Diagnostics and all five formats](exports.md) |
| Schedule reviews and measure recall | `learn`, `learn --recall` | [Learning](practice.md#learning-queue) |
| Practise speed and prose | `drill`, `book` | [Drills](practice.md#speed-drills) and [text practice](practice.md#text-practice) |
| Evaluate progress | `analyze`, `difficult` | [Coverage](practice.md#text-analysis) and [difficulty](practice.md#difficulty-report) |

## First run and subsequent edits

Run `chordgen setup`, `chordgen gen`, `chordgen check` and `chordgen output` to [write all five default formats](exports.md#default-quickstart) without configuration edits.
Kanata uses matching letter keys on built-in standard QWERTY by default.
For other layouts, supply a [Kanata source key map](exports.md#kanata-source-keys) or omit Kanata from the enabled formats.
Use `chordgen learn` for reviews, then `chordgen drill` for speed or `chordgen book novel.epub` for context.

After editing the CSV, preview assignments with `chordgen gen --dry-run`.
To keep learned mappings, preview with `chordgen gen --preserve-learned --dry-run`, then omit `--dry-run` to save.
Both CLIs reject the whole proposal if a [learned mapping](interfaces.md#learned-mapping-guarantee) would change, even with `--yes`.
For [competing alt owners](interfaces.md#competing-alt-owners), use the reported CSV records to resolve the conflict and preview again.
Run `chordgen check` before `chordgen output` and inspect the generated bindings before installing them.

## Component inventory

Python modules below are relative to `src/chordgen/` and use the `.py` suffix unless shown.
Native modules are relative to `blood/src/` and use the `.blood` suffix.

| Boundary | Python | Blood |
| --- | --- | --- |
| Entry, paths and settings | Empty package marker `__init__`, `cli`, `constants`, `config`, path type in `pydantic` | `cli` owns main, `config` parses generation settings and constructs layouts, `tables` embeds data |
| Editable records and practice mappings | `chord` | `dictionary`, `progress` |
| Acquisition and editing | `vocab/__init__` registry, `vocab/base` source interface, `vocab/subtlex`, `vocab/pipeline`, `add` | Reads an existing CSV |
| English families | `alt_generator` | `english` adapter and local `pattern-en` library |
| Feasible keys and cost | `keyboards/__init__`, `keyboards/standard`, `keyboards/directional`, `utils`, `scorer` | `config`, `score` |
| Solve and publish files | `gen`, `assigner`, `cli`, `srs` | `pipeline`, `main` for tiers and recovery, `match`, `progress`, `save` |
| Export and inspection | `check`, `output/__init__`, `output/qmk`, `output/zmk`, `output/kanata`, `output/charachorder`, `output/training` | Uses Python for these commands |
| Practice, display and reports | `srs`, `keyboard_view`, `learn`, `learn.css`, `drill`, `book`, `analysis` | Only mapping identity and progress reconciliation during generation |

Under `blood/pattern-en/src/`, `english` exposes the library, `nouns` consumes `rules`, `verbs` consumes `lexicon`, `adjectives` grades adjectives and `english_tests` exercises the API.
The [library reference](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/pattern-en/README.md) defines its scope independently of Chordgen.
The [runtime inventory](runtime.md) includes generators, tests, packaging and repository tooling.
