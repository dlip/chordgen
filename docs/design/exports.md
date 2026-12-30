# Checks and exports

## Selecting bindings

Run [check](../commands/check.md) on the saved dictionary before [output](../commands/output.md).
Export reads current CSV values directly, including manually chosen chords.
It checks for duplicate sorted chords before writing any format.
It neither runs the full checker nor regenerates alts or reapplies key replacements.
The default order is QMK, ZMK, CharaChorder, Kanata, training.
The list in `output.formats` controls execution order and can be empty.
Each writer expects existing parent directories and replaces the configured contents of its output files.
An error stops the sequence and leaves earlier writes in place.
No command compiles firmware, inspects wiring or installs a keymap.

Select rows with a nonempty chord in CSV order, irrespective of pin and frequency.
For ZMK and Kanata apply the row limit after filtering and before expanding slots.
Zero means unlimited and a negative limit selects no rows.
Contractions consume a row like any other.
QMK, ZMK and Kanata visit the primary then slots 1 to 3, skipping empty text.
Each binding uses the chord plus the configured normal or shifted trigger list and the slot's modifier list.
An empty shifted list disables shifted variants.
Each string ends with a space.
For category exactly `contraction`, prepend backspace to consume the preceding space and suppress the shifted variant.
An ordinary apostrophe in a word like `o'clock` has no such effect.

## Standalone output

`chordgen-blood output` reads the selected config and CSV and emits all enabled [formats](#formats) with the same defaults, ordering and file contents as Python.
It requires neither a progress file nor a local device or firmware installation.
It leaves YAML, CSV, progress and disabled destinations untouched.
An empty formats list produces no files.
A sorted chord collision stops the command before any writer runs.

For each format, a native binding description records the source row, slot, emitted text, shifted state, trigger keys and target-specific names.
Build descriptions from the selected rows and configured translations before rendering that format.
The selection and trigger resolution are available without opening destinations, including ZMK punctuation and the [Kanata source key rules](#kanata-source-keys).
Trigger translation never changes the original macro text.
Use the same names, whitespace, escaping and line endings as the Python writers for the same valid input.
This includes both ZMK files, CharaChorder's JSON structure and omission of the incomplete training block.

With `output: {formats: [kanata, training]}` and the single assigned `cat` example below, standard QWERTY writes four Kanata bindings followed by an empty training file.
With an explicit map containing only `c`, the missing `t` fails before either file is opened for writing.
Report the format and problematic key or destination on stderr and exit 1.
A later failure leaves already completed files in place.
Never invoke a compiler, flasher, remapper or Python process.

## Formats

The [schema](../schema.md) supplies file paths, triggers and user-configurable translation defaults.
The examples use chord `ct` for `cat` with `cats` in slot 1.

- [QMK](../output-formats/qmk.md) writes one `SUBS` line per binding to `qmk_chords.def`.
  Identifiers use `c_`, the chord with apostrophes and hyphens replaced by underscores, the numeric slot starting at 0 and an optional shifted suffix `s`.
  Uppercase each key and consult configured codes over built-ins for semicolon, comma, period, apostrophe and hyphen.
  Remaining alphanumerics use `KC_` plus the key and other unmapped keys raise an error.
  Shifted text uses Python capitalization and contractions use the literal C escape `\b`.
  An example is `SUBS(c_ct1, "cats ", KC_C, KC_T, KC_CHORD, KC_CHORD_ALT1)`.
- [ZMK](../output-formats/zmk.md) defaults to 200 rows and writes `zmk_macros.dtsi` before `zmk_chords.dtsi`.
  Concatenate `key_positions` without spaces and index from zero, counting placeholders and retaining the last position for repeated labels.
  Missing labels fail translation.
  Each `MACRO` uses zero wait, 10 ms taps and one `&kp` per character, uppercased with special codes for punctuation, space and backspace.
  The shifted variant wraps only the first stroke in `LS(...)`.
  Each layer-0 `CHORD` references its macro with a default 100 ms timeout.
  Use `c_` plus the chord with apostrophes replaced by underscores and one trailing underscore per slot number, with a further `s_` prefix for shifted forms.
  For example, `CHORD(c_ct_, &macro_c_ct_, 27 5 40 37)` selects the first alt.
  Present semicolon, comma and period keys also get built-in backspace, punctuation and space macros before the limited rows.
- [Kanata](../output-formats/kanata.md) defaults to unlimited and writes `(defchordsv2 ...)` to `kanata_chords.kbd`.
  Resolve stored chord characters to [Kanata source keys](#kanata-source-keys) in their original order.
  Trigger keys precede slot modifiers and translated letter keys.
  Use `spc`, `bspc`, `S-` plus lowercase for uppercase characters and literal tokens otherwise.
  Shifted strings use Python capitalization.
  Identity mappings for c and t produce `(prtsc lalt c t) (macro c a t s spc) 100 first-release ()`.
- [CharaChorder](../output-formats/charachorder.md) writes `charachorder_chords.json` with `charaVersion` 1, `type` equal to `chords` and a `chords` array.
  Each pair contains Unicode integer values of the chord and primary text in order, for example `[[99,116],[99,97,116]]`.
  Contractions prepend 8 to the text codes.
  There are no alt bindings, shifted variants or added spaces.
- [Training](../output-formats/training.md) writes `training.txt` in blocks of ten assigned primaries.
  Each block contains one space-separated word line and one chord line with each chord padded to its word length plus one, trimming trailing whitespace on both lines.
  Contraction text stays literal.
  Incomplete final groups are omitted, so nine assigned rows produce an empty file.

### Default quickstart

On a fresh installation, `chordgen setup` and `chordgen gen` produce a dictionary for the built-in standard QWERTY layout.
The [quickstart](../quickstart.md) needs no configuration edits or extra setup for Kanata.
With these defaults, `chordgen check` resolves the assigned letters and reports Kanata coverage without a translation error.
`chordgen output` writes all five enabled formats in order and exits successfully, including `kanata_chords.kbd` and the final `training.txt`.
For ten assigned primaries, training contains one complete block.

### Kanata source keys

`check` and `output` use the same translation for the rows selected by the Kanata limit.
The inputs are the active [keyboard type and layout](generation.md#keyboard-geometry), `output.kanata.key_mapping` and each stored chord.

| Key map | Active layout | Source keys |
| --- | --- | --- |
| Omitted or `{}` | `gen.keyboard.type: standard` and `gen.keyboard.standard.layout: qwerty` | Each lowercase ASCII letter `a` through `z` maps to itself. All other keys require an explicit map. |
| Omitted or `{}` | Any other standard layout, custom layout or directional keyboard | Every selected chord key requires an explicit map. |
| Nonempty | Any | Use only the supplied entries. Every selected chord key must appear exactly as stored. |

Omitted keyboard settings use the [schema defaults](../schema.md).
An inactive QWERTY preset or a custom layout with the same name or rows does not qualify.
Resolve the map in memory on each run so existing configs with `key_mapping: {}` work without migration.
Normal [config write-back](interfaces.md#configuration-lifecycle) keeps an empty map empty, so changing layouts cannot carry an inferred mapping forward.
The translation applies only to chord keys, leaving triggers, slot modifiers and macro text unchanged.
Chordgen assumes matching Kanata `defsrc` letters for the default and does not inspect the installed keymap.

For the `cat` example, the default and an explicit `{c: c, t: t}` produce identical bindings.
With `{c: x, t: y}`, the first alt becomes `(prtsc lalt x y) (macro c a t s spc) 100 first-release ()`.
With `{c: x}`, the same chord fails on `t` even on QWERTY.
A hand-edited `c;` with an empty map fails on `;` even though the layout contains that key.

### Kanata translation failures

An unmapped key never disappears from a trigger or silently falls back to a different key.
Both commands identify the missing key and direct the user to `output.kanata.key_mapping`.
`check` reports `export.kanata.translation`, marks Kanata blocked and exits with status 1 without writing files.
`output` exits with status 1 before creating or truncating the Kanata file.
Earlier outputs remain in place and later formats do not run.
Disabled Kanata exports, unassigned rows and rows beyond the limit require no translation.
The checker still tests the resolved triggers for repeated keys and collisions.

### Built-in translations

QMK translates the stored chord characters below before adding any trigger or slot keys.
Configured key codes take precedence, so the default semicolon alias is `KC_SFT_SEMI`.
ZMK uses the text column for **macro output** and looks up triggers separately by position.

| Character | QMK fallback | ZMK text |
| --- | --- | --- |
| `;` | `KC_SCLN` | `SEMI` |
| `,` | `KC_COMMA` | `COMMA` |
| `.` | `KC_DOT` | `DOT` |
| `'` | `KC_QUOT` | `QUOT` |
| `-` | `KC_MINUS` | `MINUS` |
| space | — | `SPC` |
| `@` | — | `AT` |
| `?` | — | `QUESTION` |
| `←` | — | `BSPC` |

ZMK names the built-in punctuation bindings `c_SEMI`, `c_COMMA` and `c_DOT` in that order.
For example, a contraction `'s` on `s` produces `MACRO(c_s, &kp BSPC &kp QUOT &kp S &kp SPC)`.
Both ZMK and Kanata also interpret a literal `←` in the text as backspace outside contractions.

## Diagnostic contract

The checker groups findings by severity and stable code, sorted within errors, warnings and information.
It reports summary counts, then up to `--limit` examples per group with a count of omitted examples.
Record 1 is the first data row.
Errors give status 1 and warnings or information alone give 0.
A missing config or unreadable dictionary prevents dependent analysis while independent progress checks still run.
No files or directories are created and migrations stay in memory.

- Require a YAML mapping (empty is allowed), unique nonblank CSV headers including all seven legacy fields, strict quoting and complete records of matching width.
  Allow named extras and report legacy pin inference.
  Reject blank or whitespace-containing primary words and pin values outside blank, true and false.
  These invalid cells suppress practice and export comparisons.
- Report duplicate lowercased primaries, repeated letters, underscores, whitespace, missing layout keys and duplicate sorted key sets as errors.
  Report length counts excluding modifiers and flag four or more keys for inspection.
- Check geometry, effort dimensions and repeated meaningful labels before comfort analysis.
  A negative keyboard score warns of constraints and same-finger use (positive finger IDs only) or standard scissors are informational.
- Inspect active non-contraction alts for surrounding whitespace, self references, shared ownership and shadowing by a primary.
  Show the chosen practice mapping where applicable.
- Compare each distinct enabled export against the [repertoire](practice.md) by exact word, base, sorted chord and slot.
  Count selected matches excluding contractions, report omissions and distinguish formats limited to primaries.
  Resolve normal, shifted, slot and built-in punctuation triggers where supported.
  Translation errors, duplicate ZMK positions, empty or repeated trigger elements and collisions of sorted resolved triggers block that format.
  Duplicate ZMK label checks exclude spaces and underscore placeholders.
  A blocked count measures selection only.
  Aliases are opaque and this check cannot establish device compatibility.
- Missing progress is informational.
  Reject malformed JSON, unsupported versions, invalid words containers, invalid daily counters or sample containers and undecodable card records.
  For valid cards count matching, unknown legacy, changed and unavailable identities.
  The last two warn without retiring cards.
  An invalid dictionary or unresolved layout can prevent comparison.

### Standalone check

`chordgen-blood check [--limit N]` runs the full diagnostic contract above against the selected YAML, its CSV and home-relative progress file.
Use the native read-only history view and validate physical bindings using the same row selection, limits and source translations as [output](#selecting-bindings).
Inspection stops before rendering or opening any export destination.
A nonexistent output directory does not prevent a binding comparison.
Reading the inputs creates no directories, cache entries, temporary files, migrations or new identities.

Validate CSV record width before padding missing cells for any consumer.
A malformed record makes the dictionary unavailable for coverage, so removing it cannot shift a limit boundary.
Continue independent progress checks if the dictionary or layout is invalid.
Preserve diagnostic codes, severity, record numbers, mapping counts, example limits and order for the same inputs.
Print findings and summaries on stdout and return 1 for any error, including an invalid limit.
A positive limit caps only displayed examples.
A valid warning-only report succeeds.

For example, an assigned `ct` for `cat` with `cats` in slot 1 selects both practice mappings for default Kanata.
A partial map `{c: x}` gives `export.kanata.translation` for the missing `t` and the selected count remains two with a blocked marker.
Adding another assigned row with `tc` produces `chord.duplicate` regardless of order.
A primary that shadows a shared alt produces the same ownership warning and selected hint as the [practice repertoire](practice.md#practice-repertoire).
The native checker never invokes a firmware tool or the Python checker.

### Diagnostic codes

In export codes, replace `FORMAT` with the configured lowercase format name.
An omitted row or missing mapping can produce a warning alongside a blocking error.

| Severity | Area | Codes |
| --- | --- | --- |
| Error | Files and rows | `config.invalid`, `csv.headers`, `csv.row`, `csv.invalid`, `pinned.invalid`, `word.invalid`, `word.duplicate` |
| Error | Keyboard | `layout.duplicate`, `layout.shape`, `chord.repeated-key`, `chord.placeholder`, `chord.duplicate`, `chord.missing-key` |
| Error | Bindings | `export.zmk.positions`, `export.FORMAT.binding`, `export.FORMAT.collision`, `export.FORMAT.translation` |
| Error | History | `progress.invalid`, `progress.version`, `progress.daily`, `progress.samples`, `progress.card` |
| Warning | Dictionary | `chord.constraints`, `alt.whitespace`, `alt.self`, `alt.shared`, `alt.shadowed` |
| Warning | Coverage | `export.FORMAT.omitted`, `export.FORMAT.coverage`, `progress.unavailable`, `progress.changed` |
| Information | Compatibility | `config.legacy`, `csv.legacy-pins`, `progress.absent`, `progress.legacy` |
| Information | Comfort and format scope | `comfort.long`, `comfort.same-finger`, `comfort.scissor`, `export.none`, `export.FORMAT.primary-only` |
