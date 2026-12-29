# Commands and shared files

## Command surface

The Python console script and `python -m chordgen.cli` use the same Typer app.
Put `-c PATH` or `--config PATH` before the command.
Root help lists the commands and invoking the root without arguments displays help.
Typer usage errors return 2 and an explicit abort returns 1.
Successful commands return 0.

| Command and arguments | Effect |
| --- | --- |
| `setup [--source subtlex-us] [--size 2000] [--min-frequency 3.0] [--force]` | Creates the default config if absent and seeds a CSV from US or UK vocabulary. An existing CSV wins unless forced. |
| `add [WORDS...] [-f FILE]` | Appends accepted pinned rows interactively. Requires at least one input word. |
| `gen [--dry-run] [--preserve-learned] [-y]` | Computes one proposal, previews or saves it and reconciles progress. |
| `check [--limit 10]` | Inspects files and selected exports without writes. |
| `output` | Writes the configured formats in order. |
| `learn [--recall]` | Reviews mappings in the terminal and saves FSRS state. |
| `drill [WORDS...] [-f FILE]` | Times a practice pool, defaulting to graduated mappings. |
| `book PATH [--restart]` | Types through a local text, Markdown or EPUB file with a resumable cursor. |
| `analyze TEXT [--limit 20] [--baseline-wpm FLOAT]` | Estimates coverage and prioritizes recommendations for a readable file. |
| `difficult [--limit 10]` | Reports lapses and slow recalls for current mappings. |
| `schema` | Overwrites `docs/schema.md` relative to the working directory with the generated config reference. |

Both `add` and `drill` concatenate positional words with whitespace-split `-f/--words-file` contents and abort on a missing file.
All three report limits require at least one entry.
The standalone executable accepts only `chordgen-blood [-c PATH] gen [--dry-run] [--preserve-learned] [--yes|-y]`.
Its options can occur on either side of `gen`.
An empty argument list or `-h` or `--help` prints native usage and succeeds.
Otherwise it requires HOME, a config and exactly one `gen`.
Handled native argument, I/O, decoding, validation and rejection errors go to stderr with status 1.
Extreme numerical inputs can [abort the native solver](generation.md#observed-limitations).

## Configuration lifecycle

The root is `~/.config/chordgen/`, with `config.yaml`, `chords.csv` and `progress.json` by default.
Changing the config path selects settings, and `gen.file` selects the CSV.
Neither relocates progress, vocabulary caches or other home-relative defaults.
Relative paths resolve from the process working directory.
Python expands user paths for file fields and writes paths under home with a leading `~/`.
Blood expands a leading `~/` in config and dictionary paths.
Use a disposable HOME and explicit scratch destinations when exercising the commands.

Python validates the whole YAML mapping against the [schema](../schema.md) and fills missing settings.
Both Python loaders treat an empty document or explicit YAML `null` as defaults.
**Observed input discrepancy.** It also treats a false-valued YAML root such as `false` or `[]` as defaults.
Commands that write back can replace this invalid input even when setup keeps the existing dictionary.
The diagnostic loader rejects these roots with `config.invalid` and the standalone CLI requires a mapping.
Even an explicit `-c` file with this problem can direct `setup --force` to the default dictionary.
If only the legacy `train` key exists it becomes `learn` with a notice.
An explicit `learn` takes precedence.
Except for `setup`, the normal callback requires the config to exist and checks for the CSV after loading.
Only setup at the default path creates a missing config.
Setup with `--force` replaces the dictionary but retains validated settings.
The normal callback writes the expanded model back before running `setup`, `add`, `output`, `learn`, `drill`, `book` and even `schema`.
This can discard comments and unrecognized keys even if the command later fails.
The three practice apps also save theme changes when the choice differs.
`gen` and `analyze` suppress config write-back, though validating an explicit dictionary path can create its parent.
`check` and `difficult` use a separate read-only loader that suppresses that directory creation and validates input structure.
Blood reads only the `gen` section over embedded defaults and never rewrites YAML.
It checks mapping, sequence and scalar shapes, file path, replacement characters, supported alt forms, layout and numeric options as consumed.
A config accepted by one implementation can fail in the other.

## Dictionary contract

Use a comma-delimited header and one record per primary word.
A minimal example with a pinned family and an unassigned form is

```csv
word,chord,pinned,category,frequency,alt1,alt2,alt3,note
cat,ct,true,noun,5,cats,,,manual
cats,,false,noun,3,,,,plural
```

Use UTF-8, double quotes around fields containing commas, quotes or newlines and doubled embedded quotes.
The first eight columns above are canonical, in order.
A chord records letter keys in presentation order, without a trigger or slot modifier.
Sorted characters identify competing chords, so `tc` and `ct` collide.
Frequency is source-defined floating-point text and survives generation verbatim.
Empty alt cells have distinct positions.
A populated alt on an unassigned base defines a possible relationship without activating a practice mapping.
A pin protects an assigned chord and all three slots, including empty ones, subject to the ignore rule below.
Trim and lowercase explicit pin cells, retaining blank as blank.
Only `true` pins a row.
Without a pin column infer `true` exactly when the chord is nonempty and frequency empty, otherwise `false`.
Loading alone cannot recover deleted frequency values.

Accepted generation preserves record order, writes the canonical fields first, keeps extra named columns and omits internal `options`.
It uses LF record endings including a final newline.
Debug off drops any stale `debug` column.
Debug on places it last in Blood, while Python keeps an existing debug column in its relative position among extras or appends it if missing.
Both generators reject a dictionary with no data.
Python generation uses a permissive dictionary reader and assumes valid rows.
Blood skips a UTF-8 BOM, enforces strict quotes, requires a unique header with `word`, rejects surplus fields and fills missing cells with empty strings.
Use [check](exports.md) before generation for stricter validation, including case-insensitive primary uniqueness.
For duplicate primary spellings Python's prior-row lookup uses the last lowercased match, while Blood compares changes by position.

## Preview and acceptance

### Learned mapping guarantee

In both CLIs, `gen --preserve-learned` succeeds only if every [protected card](practice.md#protected-cards) keeps its effective practice mapping.
Before assignment, retain the exact prompt spelling and [fingerprint](practice.md#mapping-fingerprint) of each learned form after initial reconciliation.
Keep its owning CSV record, exact base, stored chord and slot for reporting.
Protection lasts for this run and uses the existing card and dictionary formats.

After [final assignment](generation.md#checking-the-final-assignment), look up each original protected spelling in the proposed repertoire by its exact progress key.
Every lookup must return the original fingerprint.
Changing the owner, promoting an alt to a primary, changing its slot or losing its exact spelling violates protection.
A different spelling that wins the same lowercase lookup identifies the competing row but cannot inherit the card.
A later duplicate alt, an unassigned competitor or a contraction causes no conflict if the winning mapping stays the same.
Reordering the same physical keys alone preserves identity.

### Protection conflicts

If any protected mapping is missing or changed, reject the entire proposal before reconciling progress against it.
This is a generation error in both preview and normal runs, including with `--yes` or `-y`.
Never ask for confirmation, offer to retire the cards or report a successful preview or save on this path.
Python's `generate(..., progress=..., preserve_learned=True)` raises `ValueError` without mutating the caller's progress.
The Python CLI exits with status 2 and Blood exits with status 1, as for an ignored protected base.
Neither CLI opens a destination for writing, stages replacements or creates a missing progress file.
The config, CSV and progress retain their original bytes, including unrelated edits, card identities, quotas and both speed histories.
Any provisional legacy bindings, migrations and stale-card removals remain unsaved.

Report every affected form once on stderr in ascending order of its original exact spelling.
Identify the original and proposed winners by one-based CSV data record (excluding the header), base word, chord and `primary` or `alt1` through `alt3`.
Count ignored and unassigned rows when numbering records.
If the winning spelling changes, include both spellings.
If there is no proposed winner, say the mapping is missing.
State that no files changed and advise resolving the conflicting entries before retrying.

Without `--preserve-learned`, learned changes still follow the ordinary preview, confirmation and acceptance rules below.

### Current generation sequence

1. Read the original CSV and progress and construct the current [practice repertoire](practice.md).
2. Reconcile existing cards against current fingerprints in memory before deciding which mappings are learned.
3. With `--preserve-learned`, capture the protected mappings and collect their lowercased bases for reservation.
4. Reject any intersection of protected bases with lowercased `gen.ignore_words` before writing, even with `--yes` or `--dry-run`.
5. Ignore other listed rows during [generation](generation.md), restoring them in place with empty chord, slots and debug, even if manually pinned.
6. Reserve assigned pins and protected bases by sorted keys and retain their complete slots for this run. Protection alone never changes a pin or frequency.
7. Compare the proposed repertoire with the original and stop on any [protection conflict](#protection-conflicts) when preservation is enabled.
8. Reconcile the new mappings, remove cards for words lost between repertoires and clear both global speed histories on any such loss. Cards absent from both repertoires escape this removal.
9. Report changed `chord`, `alt1`, `alt2`, `alt3` values in row and field order, then list changed or missing learned forms sorted by exact spelling. Metadata-only rewrites need no cell diff.
10. With `--dry-run`, print `Dry run: no files written.` and succeed without prompting or saving.
11. Otherwise, if learned mappings change, ask whether to replace and relearn them unless `--yes` or `-y` is present. A negative answer aborts without saving. Blood accepts trimmed case-insensitive `y` or `yes`.
12. On acceptance, write the CSV even if assignments are unchanged and save progress only when reconciliation changes state.

Python `gen` and `learn` share one progress writer.
When saving `progress.json`, serialize the whole object with `json.dumps(progress, indent=2)`, preserving insertion order, escaping non-ASCII characters and ending at the closing brace without a trailing newline.
This differs from the final LF on the CSV and from the compact JSON used to calculate [mapping fingerprints](practice.md#mapping-fingerprint).
On an unchanged progress object, keep the original file bytes, including any existing whitespace.

For the [dictionary example](#dictionary-contract), a Review card for `cats` protects `cat` and slot 1 even if the user unpins `cat`.
Ignoring `cat` while preserving that card is an error (Python status 2, Blood status 1).
Ignoring the standalone row `cats` alone does not target the protected base.
A pre-existing fingerprint mismatch retires the stale card during initial reconciliation, before the learned-change prompt.
Python's programmatic `gen(options)` omits progress and confirmation entirely.

### Competing alt owners

Consider a current Review card for `cats` on default QWERTY with the following dictionary.

```csv
word,chord,pinned,category,frequency,alt1,alt2,alt3
dog,,false,,5,cats,,
cat,ct,false,,4,cats,,
```

Initially only `cat` has a chord, so the learned hint is `ct1`.
The solver reserves record 2 unchanged and proposes `d` for record 1.
The first active alt for `cats` would then be `dog` slot 1 with hint `d1`.
Both `gen --preserve-learned --dry-run` and `gen --preserve-learned --yes` reject this proposal.
An example diagnostic is

```text
Cannot preserve learned mapping 'cats'
  Current   record 2  cat  ct  alt1
  Proposed  record 1  dog  d   alt1
No files changed. Resolve the conflicting entries and retry.
```

The saved `dog` chord remains blank and the `cats` card still belongs to `cat`.
Clearing the conflicting manual slot on `dog` and rerunning with protection lets `dog` receive `d` while `cats` retains `ct1`.
If the same two input rows start in reverse order, assigning `d` leaves `cat` first and both slots survive a successful protected run.
The same ownership rule applies if an earlier noun `cat` generates `cats` during the run and a later `kitty` already owns the learned alt.

## Save failures

Python opens the CSV directly for truncation and then writes changed progress separately.
A failed write can leave partial contents or a new CSV with old progress.
Blood resolves symlinks and stages output privately, restoring the target's low nine permission bits and syncing file data before rename.
For changed progress it stages both outputs and a copy of the original CSV before publishing the CSV, then progress.
A failed progress rename triggers CSV restoration and a failed restoration reports the recovery file.
Temporary file removal failures can also produce diagnostics.
A crash between renames can still leave mismatched files.
Neither path coordinates concurrent editors.
