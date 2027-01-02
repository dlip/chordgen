# Changelog

## v2.4.0

- Add an explicit `pinned` column to `chords.csv`, keeping manual chord
  reservations independent from source frequency. Legacy blank-frequency
  pins remain compatible and migrate to explicit values on the next write.
- Recover orphaned alt forms when their base receives no chord; retain
  alt definitions across reruns and report only actual reachable coverage.
- Correct the standard keyboard's sixth column to the left hand so scissor
  scoring agrees with finger assignments and the displayed hand split.
- Measure learn timing from prompt activation, add isolated `learn --recall`
  practice with separate unassisted latency/speed histories, and migrate
  legacy progress without losing cards or daily quotas.
- Track learned mapping identity, preview generation with `--dry-run`, reserve
  learned mappings with `--preserve-learned`, and confirm intentional changes
  before retiring affected cards. Legacy cards bind once to current mappings.
- Weight chord assignments by uniquely served word families, summing each
  represented form's existing utility without changing source frequencies.
- Teach alt forms after their bases with independent FSRS cards and explicit
  modifier hints; drill/book now require each form's own demonstrated mastery.
- Add local, read-only `analyze` reports for personal-text coverage, family-aware
  learning recommendations, and observed recall versus an optional typing-speed
  estimate; document a separate manual mixed-typing passage comparison.
- Add read-only `check` diagnostics for dictionary/layout conflicts, configured
  export coverage and bindings, stale learning identities, and chord comfort.
- Add read-only `difficult` reports for lapses, longest unassisted recalls,
  and alt-slot evidence on verified current mappings. Diagnostic config
  validation no longer creates a missing dictionary directory.
- Removed dead `find_all_combinations` helper from `utils.py` and
  corrected the `find_combinations` docstring (results are ordered
  longest-first, not shortest-first).
- Cleaned up a variable-shadowing bug and an unused loop index in the
  Kanata output emitter.
- Added unit tests for `find_combinations`, `validate_chords`,
  `TrainingOutput`, the QMK/Kanata key-translation error paths, and the
  assigner's `_split_into_tiers` / `_parse_freq` helpers.
- Added `gen.ignore_words` config option. Words in this list stay in
  `chords.csv` but are skipped during `chordgen gen` scoring and chord
  assignment, so they won't consume chord keys or produce "unable to
  find options" warnings. Matching is case-insensitive.
- Add [`chordgen-blood gen`](commands/gen.md#standalone-blood-cli), a standalone
  generator that uses the existing config, dictionary, and learning progress
  without requiring Python at runtime. It supports both keyboard types,
  dry runs, and preserving learned mappings.
- Preserve symlinks and Unix file permissions in the Blood CLI. Stage both
  outputs before saving and restore the CSV if replacing progress fails.
- Add [project skills](development.md#project-skills) for coordinating
  Chordgen work, reviewing designs and supervising Orca feature teams.
- Document the [Chordgen product baseline](design/index.md), including
  Python and Blood generation, dictionary edits, exports and practice.
  Explain the default Kanata export failure and how competing alt owners
  can affect learned mappings.
- Both generators now reject a `gen --preserve-learned` proposal if it
  would change a learned mapping. They report the conflicting CSV records
  and leave files untouched, even with `--yes` or `--dry-run`.
- Fix the default Kanata export so the quickstart writes all five formats.
  On built-in standard QWERTY, an empty key map uses matching lowercase
  ASCII letters. Both `check` and `output` now identify missing source keys
  and point to `output.kanata.key_mapping`.
- Retire matching local and remote ready branches and `wip/baseline` by
  default after [verified integration](development.md#project-skills).
- Add standalone command help with file destinations and validate arguments
  before opening files. Embed portable configuration defaults and preserve
  explicit empty lists and key maps.
- Add `chordgen-blood difficult` to rank lapses and recall times from saved
  practice history without changing the dictionary or progress.
- Export QMK, ZMK, CharaChorder, Kanata and training files directly with
  [`chordgen-blood output`](commands/output.md) from the saved dictionary.
- Add [standalone setup](commands/setup.md) for SUBTLEX-US and SUBTLEX-UK,
  including offline use of the same cached archives as Python.
- Add [`chordgen-blood analyze`](commands/analyze.md) to measure coverage,
  suggest forms to learn and compare recall times for local prose and EPUBs.
- Add [`chordgen-blood check`](commands/check.md) for read-only dictionary,
  keyboard, binding and progress diagnostics. Standalone commands reject
  CSV records whose cell count differs from the header.
- Add a pure native FSRS 6.3.1 scheduling and retrievability module in Blood
  (`blood/src/fsrs.blood`) using the host C math library `pow` for exact
  rounding parity, with strict card/setting/timestamp validation, large
  integer `card_id` (up to Python's 4,300-digit JSON limit) and unknown-field
  preservation, deterministic UTC epoch-millisecond IDs for new cards, and
  fixed-time parity tests proving bidirectional `Card.from_dict`
  interoperability with Python. Interactive `learn` continues to run through
  Python.

## v2.3.0

A focused release that brings alt-chord training to drill and book
modes, adds an interactive `chordgen add` command for one-off word
additions, and ships a long list of alt-generation cleanups so the
default `chords.csv` is noticeably less noisy.

### Highlights

- **Alt chords show up everywhere.** Drill and book modes now
  surface `alt1`/`alt2`/`alt3` inflections (e.g. `sets`, `setting`,
  `settings` for `set`) — they inherit their base row's FSRS
  mastery, get the slot-suffixed chord display (`au` → `au1`), and
  light up the `alt1 alt2 alt3` indicator below the keyboard.
  Disable via `drill.include_alts: false`.
- **`chordgen add WORDS...`** — interactive one-off additions to
  `chords.csv` with a live red/green chord prompt, inline
  rejection reasons, auto-detected category, and reserved-row
  pinning so future `chordgen gen` runs leave the chosen chord
  alone.
- **`always_show_chords` for drill and book.** Reveal chords
  beneath every word from the start, not just on a stumble. Off
  by default in both modes.
- **Cleaner alt generation by default.** Six families of bogus
  alts (contraction-stem residue, subtitle artefacts, mis-tagged
  interjections, non-gradable adjectives, double-pluralised
  rows, irregular-verb conjugations) no longer leak into
  `chords.csv` from `chordgen setup` / `chordgen gen`.
- **README + docs revamp.** README is now targeted at first-time
  visitors with a one-paragraph value pitch, highlights, and
  quickstart. Development instructions moved to a new
  [Development](development.md) page. Docs site published to
  GitHub Pages.

### Detailed changes

- **New `chordgen add` command** for interactively adding words
  to `chords.csv` one at a time. Skips words that already exist,
  auto-detects category (with override), shows collision-free
  chord options ranked by score (or accepts a custom chord
  validated through the same scorer the assigner uses),
  generates alts, and writes the row with the chord pinned so
  future `chordgen gen` runs leave it alone. The CSV is
  rewritten atomically after every accepted word. The chord
  prompt is live: as you type, the buffer turns red until it
  becomes a valid choice (then green), with the rejection reason
  shown inline next to the buffer.
- **Renamed `docs/images/training.png` to `learn.png`** to match
  the renamed `learn` command. README and learn-mode docs updated
  to point at the new asset path.
- **Alt chords surface in drill and book modes.** Alt-slot
  inflections (`alt1`/`alt2`/`alt3` columns of `chords.csv`)
  inherit their base row's FSRS mastery, so graduating `set` also
  drills `sets`/`setting`/`settings` and highlights them in book
  prose. The chord shown beneath a stumbled word is suffixed with
  the slot digit (`au` becomes `au1` for `alt1`) and an
  `alt1 alt2 alt3` indicator below the keyboard always shows the
  firmware modifier names — the active slot is highlighted in
  yellow when the current word is an alt form. Disable via
  `drill.include_alts: false`.
- **`drill.always_show_chords`** (default `false`). When enabled,
  drill mode reveals chords below every word in the row from the
  start, not just on a stumble. Useful while you're still
  building muscle memory.
- **`book.always_show_chords`** (default `false`). When enabled,
  book mode renders a chord row beneath every text line, with
  each learned word's chord aligned under its first letter.
  Mirrors the drill-mode option.
- **Cleaner alt generation.** Closed off five families of bogus
  alts that surfaced in `chords.csv`:
  - SUBTLEX contraction-stem residue (`ca`/`wo`/`ai` from
    `can't`/`won't`/`ain't`) is dropped at ingest, so the pipeline
    no longer imports them as bogus verbs with garbage
    conjugations.
  - Other SUBTLEX subtitle artefacts that aren't real standalone
    words (`co` as a hyphenation prefix, colloquial residue `na`
    and `da`) are dropped via the same `_non_word` sentinel.
  - The interjection `eh`, which SUBTLEX mis-tags as `verb`, is
    retagged to no category at ingest so it stops generating
    `ehs`/`ehed`/`ehing` alts.
  - Non-gradable adjectives (`other`, `whole`, `welcome`,
    `chinese`, `important`, `available`, …) now get
    `more X`/`most X` instead of `wholer`/`importanter`. A
    length-based fallback also catches long adjectives where
    `pattern.en` produced a naive `Xer`/`Xest` suffix.
  - Plurals are suppressed for `-thing`/`-one`/`-body`/`-where`
    compounds, mass-noun pseudo-words (`gonna`, `wanna`, `gotta`,
    `huh`, `hm`, …), and rows that are already plural — `mps` no
    longer pluralises to `mpss`, `ears` no longer becomes `earss`.
  - Irregular verbs use a small override table so `pay` →
    `paid` (not `payed`), `feed` → `fed` (not `feed`), `escape`
    → `escaped` (not `scaped`), and `bear` → `bore`/`born`.
    Pseudo-verbs like `wanna`/`gotta`/`gonna`/`born` and the
    contraction stems silence all four conjugation forms.
  - `is_base_form` for nouns now also rejects rows where
    `pluralize(w)` is exactly `w + "s"`, catching the double-`s`
    artefacts above.
  Existing rows in your `chords.csv` keep their stale alts unless
  you re-run `chordgen gen` with `gen.alts.overwrite: true` or
  blank out the affected alt columns. Existing `ca`/`wo`/`ai`
  rows need to be deleted by hand — the SUBTLEX fix only stops
  future `chordgen setup` runs from re-importing them.
- **Pronoun alts category.** SUBTLEX rows tagged `pronoun` now feed
  a built-in lookup-table inflector covering personal pronouns
  (I/you/he/she/it/we/they) with five forms each (nominative,
  objective, possessive determiner, possessive pronoun, reflexive).
  Default `gen.alts.pronoun.forms` is `[objective, possessive_det,
  reflexive]`. Re-run `chordgen setup` to refresh categories, then
  `chordgen gen` to populate alt slots.
- **Casing preserved on import.** `chords.csv` now stores SUBTLEX
  surface forms verbatim (so `"I"`, not `"i"`); dedup is
  case-insensitive (`"The"` and `"the"` collapse to the
  higher-frequency entry). Drill and learn comparisons are strictly
  case-sensitive — chords output the correct casing, so typing
  lowercase `i` against `"I"` is treated as a mistake. Existing user
  CSVs are unaffected; `setup --force` rewrites them.
- **Drill on arbitrary words, with learned-word highlighting.** The
  default pool is still your FSRS-graduated words. When you pass an
  explicit list (positional `WORDS` or `--words-file`) drill now
  uses every word from that list with a chord assigned — graduated
  words are highlighted in yellow, the rest are shown dim, and
  reveal-on-stumble still works.
- **Import SUBTLEX-split contraction tails as apostrophe-prefixed
  forms.** SUBTLEX tokenises on whitespace, so `he's`/`we'll`/`I'm`
  etc. surface as bogus high-frequency `s`/`ll`/`m` rows. These are
  now rewritten to `'s`, `'re`, `'m`, `'ve`, `'ll`, `'d` under
  a new `contraction` category (no alts generated). The
  kept-intact contraction `n't` (don't/can't/won't/...) is also
  retagged into the same category. The qmk/zmk/kanata/charachorder
  emitters prepend a backspace before all `contraction` rows so the
  apostrophe attaches cleanly to the previously-typed word. Genuine
  apostrophe words like `o'clock` flow through untouched. Learn mode
  excludes the `contraction` category since those forms aren't typed
  standalone. Re-run `chordgen setup --force` to pick up the new
  rows.
- **`gen.key_replacement` accepts punctuation keys.** Source-side
  keys are no longer restricted to alphabetic letters, so you can
  remap characters like `'` (e.g. ``"'": x``) to a real keyboard
  letter for chord scoring. The typed word is unaffected — only the
  chord string changes. Replacement values still must be single
  lowercase letters present on your keyboard. Recommended for users
  who don't keep `'` on a comfortable chord position: without a
  remap, contraction rows like `'s`/`n't` and apostrophe words like
  `o'clock` will fail to score (the keyboard scorer rejects `'`)
  and won't get chords assigned.
- **Drop lone-letter subtitle artefacts on import.** SUBTLEX-UK
  surfaces single letters like `e` (used as grades / spelling
  letters) tagged ``unclassified``. Only `a` and `I`/`i` are real
  English single-letter words, so the pipeline now drops every
  other lone letter at ingest. Re-run `chordgen setup --force` to
  refresh.
- **Demonstrative, modal, and number alt categories.** Three new
  closed-class lookup-table inflectors join `pronoun`:
  - `demonstrative` (`this`/`that`/`these`/`those`) with axes
    `singular`/`plural`/`proximal`/`distal`. Default forms:
    `[plural, distal]` so `this` -> `these`, `that`.
  - `modal` (`can`/`could`, `will`/`would`, `shall`/`should`,
    `may`/`might`, `must`) paired present <-> past. Default forms:
    `[past]`. Also fixes the long-standing bug where SUBTLEX tagged
    these as `verb` and `pattern.en` produced nonsense like
    `canned`/`canning`.
  - `number` (one..million + ordinals) with `cardinal`/`ordinal`
    pairs. Default forms: `[ordinal]` so `one` -> `first`.
  Affected words are retagged at ingest so the proper inflector
  runs. Re-run `chordgen setup --force` then `chordgen gen` to
  refresh.
- **Bug fixes.**
  - Directional change penalty (`directional_change_penalty`) was
    always 0 regardless of config — `get_directional_changes`
    returned the wrong variable. It now counts real per-hand
    direction changes, and `-1` correctly rejects such chords.
  - Identity self-alts (past of "hurt" → "hurt", plural of
    "series" → "series") now skip the alt slot instead of wasting
    it.
  - Same-finger middle+bottom row pairs (e.g. qwerty `a`+`z`)
    now receive the `same_column_chord_penalty` — previously only
    top+middle was penalised and top+bottom rejected.
  - `frequency_exponent` config docstring now correctly says the
    default is 3.0 (not 1.0).
  - Contractions (`'s`, `'m`, …) are now exempt from
    `min_word_length` in the assigner pool filter, matching the
    scorer — previously they were scored but then silently
    dropped from the chord pool.

## v2.2.0

A focused release that tightens the training loop, sharpens chord
assignment defaults, and introduces book mode and drill
improvements.

### Renamed `train` → `learn`

The interactive spaced-repetition command is now `chordgen learn`,
the matching `config.yaml` section is `learn`, and the TUI title
reads "chordgen learn". The old `train` config key is silently
ignored.

### Learn mode

- **Two-phase chord reveal during initial learning.** Brand-new
  cards show their chord for the first `learn.show_chord_steps`
  (default 3) consecutive correct reps, then hide it for the
  remaining `learn.learning_steps - show_chord_steps` (2) reps
  before graduating. An error resets the FSRS step counter to
  zero, which brings the chord back — guided reps first, then
  recall from memory.
- **Separate learning vs. relearning step counts.**
  `make_scheduler` now takes distinct `learning_steps` (new cards,
  default 5) and `relearn_steps` (lapsed cards, default 2), so a
  longer initial staircase no longer drags out lapsed-card
  re-graduation.
- **Calendar-date overdue check.** Overdue cards are matched by
  calendar date (Anki-style) instead of wall-clock time, so cards
  due later today appear in the review queue immediately.
- **Chord stays hidden during relearning.** When a mastered word
  lapses and returns to Relearning, the chord no longer reappears
  by default — it only shows on a current-word error, same as
  mastered words.
- **Red flash no longer blocks keystrokes.** The red flash on
  mistype is purely visual — backspace, correct letters, and
  space-to-complete all work during the flash instead of being
  silently dropped for 400–500 ms.

### Book mode

- **New `chordgen book PATH` command.** Type your way through an
  arbitrary book (`.txt`, `.md`, or `.epub`). The TUI shows a
  window of the text centred on the cursor, your keyboard layout
  pinned to the bottom, and a sliding-window WPM (default last 30
  seconds, configurable via `book.wpm_window_seconds`). Words
  you've already learned (FSRS Review state) are highlighted in
  yellow — including the current word — and mistyping a learned
  word reveals its chord and lights up the chord keys on the
  keyboard view. Cursor position is auto-saved per-book to
  `~/.config/chordgen/books.json` so re-running `chordgen book
  <path>` resumes where you left off (`--restart` to start over).
  Navigation: `←`/`→` by word, `↑`/`↓` by paragraph, `PgUp`/`PgDn`
  by half a screen-page.
- **Line-based rendering with max width.** The book view scrolls
  by line rather than by word. The cursor's line stays vertically
  centred with as many previous and following lines as fit on
  screen, and text wraps to `book.max_width` (default 80
  columns). The view fills the available height immediately on
  launch — a second render is scheduled after the initial layout
  pass so the text window uses the widget's full height from the
  start.
- **Typeable-character normalisation.** Smart quotes, em/en
  dashes, ligatures, accented Latin (à, é, ñ, ç, æ, œ, ß, …) and
  miscellaneous symbols (™, …, •, ©, ®, °, ×, ÷) are folded to
  plain ASCII on load so a basic QWERTY layout never gets stuck
  on an untypeable glyph.
- **Resume uses file content hash.** Progress is keyed by SHA-1
  of the file's bytes instead of its absolute path, so renamed or
  moved books still pick up where you left off.

### Drill mode

- **Arbitrary word lists.** Pass words as positional arguments
  (`chordgen drill the quick brown fox`) or point at a file with
  `--words-file/-f`. In this mode the FSRS graduated pool is
  bypassed and `progress.json` is left untouched. Words without a
  chord in `chords.csv` are silently dropped.
- **Personal-best leaderboard.** Each completed drill records its
  WPM into a per-keyboard-layout leaderboard at
  `~/.config/chordgen/scores.json`, stored separately from
  `progress.json` so high-scores survive FSRS schema migrations.
  Only scores that beat the current #1 are recorded; every PB
  milestone is kept on disk and the summary screen shows the top
  5 with dates. The leaderboard is keyed by
  `<keyboard-type>:<layout>`; custom layouts use the new
  `gen.keyboard.<type>.custom_layout_name` field (default
  `custom`) so multiple custom layouts can keep separate
  scoreboards.
- **Failed words captured at first mistype.** A word is recorded
  as failed the moment you mistype it, rather than when the word
  completes, so words you were stuck on when the timer expires
  now correctly appear in the failed-words list.

### Chord assignment

- **Default `frequency_exponent` raised to 3.0.** Cubic frequency
  weighting ensures short chords go to common words. A word at
  Zipf 6.0 is now weighted 216× more than one at 1.0. Previously
  1.0 (linear) let rare words compete too aggressively.
- **Key replacement for missing layout keys.** If your keyboard
  lacks certain letters (e.g. `q` or `z`), set
  `gen.key_replacement` in `config.yaml` to substitute them in
  chord candidates — chords use `k` for `q`, `s` for `z`, while
  the typed word stays unchanged.
- **Faster re-runs.** When `alts.overwrite` is `false` and all
  three alt slots are already populated, the expensive `pattern`
  library import is skipped entirely, making `chordgen gen` much
  faster on iterations.

### TUI / general

- **Layout refresh.** Learn and drill modes render session stats
  above the word stream, with the current word horizontally
  centred on screen. The underline cursor between the word and
  its chord has been removed so the chord sits directly beneath
  the word. The keyboard view stays at the bottom.

### New config keys

| Key | Default | Section | Purpose |
| --- | ------- | ------- | ------- |
| `learn.learning_steps` | 5 | learn | Consecutive corrects before a new card graduates |
| `learn.show_chord_steps` | 3 | learn | How many learning steps show the chord |
| `book.wpm_window_seconds` | 30 | book | Sliding window for running WPM |
| `book.max_width` | 80 | book | Max width of rendered text block |
| `gen.key_replacement` | `{}` | gen | Map missing layout keys to replacements |
| `gen.keyboard.<type>.custom_layout_name` | `"custom"` | gen.keyboard | Leaderboard label for the custom layout |

### Changed defaults

| Key | Old | New |
| --- | --- | --- |
| `learn.relearn_steps` | 3 | 2 |
| `gen.assignment.frequency_exponent` | 1.0 | 3.0 |

## v2.0.0

A major release that overhauls the chord-generation pipeline and
introduces interactive practice. Highlights:

- **Train mode** — a Textual TUI backed by the FSRS spaced-repetition
  algorithm, with Anki-style daily quotas, per-word speed grading,
  leech detection, and an ASCII keyboard view that highlights chord
  keys.
- **Drill mode** — a read-only speed-drill TUI for words you've
  already graduated, with timer or word-count sessions and live WPM.
- **Vocabulary pipeline** — on-demand SUBTLEX downloads at `setup`
  time, with explicit `frequency` (Zipf) and `category` columns;
  reserve a chord by leaving its `frequency` cell empty.
- **Optimal chord assignment** — replaces the old greedy + 2-swap
  passes with a sparse minimum-cost bipartite matcher, plus
  alt-coverage filtering and optional frequency tiers.
- **Redesigned alt generator** — category/inflector registry instead
  of hard-coded UD POS tags, fully configurable from `config.yaml`.

### Upgrading

The vocabulary pipeline and chords.csv schema have changed. Existing users must
recreate their chords.csv:

```sh
chordgen setup --force
```

This will re-download the frequency list and regenerate `chords.csv` with the
new columns. Any manual edits to the previous `chords.csv` will be lost — back
it up first if you want to preserve them.

### Train mode

- New `chordgen train` command — an interactive Textual-based TUI that
  drills your chords with spaced repetition. Words flow horizontally
  across the screen; type each word followed by a space and the next
  one is appended.
- Long-term scheduling is backed by [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs)
  (the FSRS algorithm). Per-word state — FSRS card, cumulative
  review count, lapse count, last-seen date, and per-word WPM EWMA —
  persists to `~/.config/chordgen/progress.json` after every word
  commit, so quitting mid-session never loses progress.
- Anki-style daily quotas: each calendar day has a budget of
  `new_words_per_day` brand-new words and `reviews_per_day` overdue
  reviews. Once both budgets are spent and any in-flight learning
  words have graduated, you land on a "No more words due today!"
  screen instead of a per-session summary.
- Anki-style queue counts under the chord row show the on-screen
  composition at a glance: blue = new, red = learning / relearning,
  green = graduated.
- New / learning words show their chord directly under the word.
  Once a word has graduated to FSRS Review state and accumulated
  `mastery_threshold` total reviews, the chord is hidden until you
  lapse on it.
- Any mistake during a word grades the review as `Again`, sending the
  card back into the learning queue. An `Again` on a card already in
  Review counts as a *lapse*; words that accumulate `leech_threshold`
  lapses are flagged as **leeches** so you can re-pin or revise the
  chord in `chords.csv`.
- Per-word speed grading: each clean word's WPM is compared to a
  rolling median of recent samples. Words below `slow_wpm_fraction`
  of the median are graded `Hard` (instead of `Good`) so FSRS
  schedules them sooner. The first word and any word that flashed
  red are excluded from speed grading.
- Words rescheduled mid-session are appended to the tail of the
  visible queue rather than inserted right after the current word,
  so the next word doesn't flip under your fingers.
- An ASCII representation of the configured keyboard renders below
  the word list, with the chord keys for the current word highlighted.
  Both `standard` and `directional` keyboard types are supported.
- The active Textual theme is persisted to `config.yaml` whenever
  you change it from the in-app command palette (`Ctrl+P`).
- New `train` block in `config.yaml`: `show_words` (default 10),
  `new_words_per_day` (default 20), `reviews_per_day` (default 200),
  `leech_threshold` (default 8), `mastery_threshold` (default 3),
  `relearn_steps` (default 3), `target_retention` (default 0.9),
  `slow_wpm_fraction` (default 0.7), `slow_min_samples` (default 20).
- New top-level `theme` field in `config.yaml`
  (default `"textual-dark"`).

### Drill mode

- New `chordgen drill` command — a read-only speed-drill TUI for
  words you've already learned. Drill mode does **not** touch FSRS
  state, lapse counters, or daily quotas; use it to warm up or
  benchmark WPM against the chords you already know.
- Word pool is restricted to cards in FSRS Review state; if no
  graduated words exist yet, drill prompts you to run
  `chordgen train` first. Words are sampled by random shuffle.
- A drill ends after a fixed word count (`drill.mode = count`,
  using `drill.count`) or a fixed timer (`drill.mode = time`, using
  `drill.time_seconds`). Default is a 30-second timed drill.
- Live WPM is displayed during the run. Chords stay hidden unless
  you make a mistake, mirroring the mastered-word behaviour in
  train mode.
- Summary screen reports WPM, accuracy, and any failed words
  (de-duplicated). Press `Tab` to start another drill (Tab also
  restarts mid-drill), or `Esc` / `Ctrl+C` to quit.
- New `drill` block in `config.yaml`: `show_words` (default 10),
  `mode` (default `"time"`), `count` (default 25),
  `time_seconds` (default 30).

### Vocabulary pipeline

- Replaced the bundled word list with on-demand downloads from
  [SUBTLEX](https://www.ugent.be/pp/experimentele-psychologie/en/research/documents/subtlexus)
  during `chordgen setup`.
- Added `--source` flag to choose between `subtlex-us` and `subtlex-uk`.
- Added explicit `frequency` column to `chords.csv` (Zipf scale 0–7 for SUBTLEX
  sources). Replaces the implicit row-order frequency assumption.
- Removed the `reserved_chord` column. To reserve a chord, set the `chord`
  column on a row with an empty `frequency` cell — that combination is the
  new signal for "user-pinned, leave alone". See the README for details.
- Renamed CLI flag `--min-zipf` → `--min-frequency`.
- Renamed `pos` column → `category` to match the alt-generator config naming.

### Alt generation

- Redesigned the alt-generator around a category/inflector registry instead of
  hard-coded UD POS tags.
- Added `alts` block to `config.yaml` schema with per-category options (all
  enabled by default).

### Chord assignment

- New optimal assignment algorithm in `assigner.py`:
  - Reduces the problem to a sparse minimum-weight bipartite matching solved
    exactly with `scipy.sparse.csgraph.min_weight_full_bipartite_matching`.
    Replaces the previous greedy + 2-swap + eviction passes with a single
    globally-optimal solve.
  - Cost model: `option.score * weight(word)`, where weight is the row's
    `frequency` floored at `min_frequency_weight`. Frequent words attract
    low-score (short / fast) chords.
  - Slack edges with cost `unmatched_penalty * weight` keep the matching
    feasible; words for which leaving them unmatched is cheaper than the best
    available chord are reported in diagnostics with the words holding their
    top candidates.
  - Runs in well under a second for ~2000 words.
- Alt-coverage filter: words already reachable as another row's alt (e.g.
  `made` is `make`'s past tense) no longer get their own primary chord. Cycles
  in the alt graph (e.g. `could ↔ can`) are broken by keeping the
  higher-frequency word.
- `assignment` block in `config.yaml` exposes `min_frequency_weight`,
  `unmatched_penalty`, `frequency_exponent` (raise the cost weight of
  frequent words so they aren't out-bid by rare ones), and
  `priority_tiers` (split the pool into frequency tiers and solve
  each in order, reserving previous-tier chords). The previous
  `top_k` and `max_swap_passes` knobs were removed; the matcher
  considers every viable option per word.
