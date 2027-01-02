# Practice and progress

[Learn](../commands/learn.md) schedules individual forms, [drill](../commands/drill.md) times a pool and [book](../commands/book.md) follows a passage.
All three Python apps consume the configured dictionary and the same home-relative learning history.
Only learn grades answers.
The standalone Blood generator shares mapping identity and reconciles history during [preview and acceptance](interfaces.md#preview-and-acceptance).

## Practice repertoire

Exclude rows with category exactly `contraction` from the repertoire, including their slots.
Index forms by lowercase spelling while preserving the winning spelling for prompts and exact progress keys.
Visit assigned primaries in CSV order first, keeping the first assigned row for each lookup key.
A primary owns itself and uses slot 0.
Visit assigned bases again in CSV order, considering slots 1, 2 and 3 in order.
Trim each alt and skip empty forms or keys already taken.
An unassigned row contributes no mappings and cannot displace an assigned alt.
An alt uses its owner's chord and its own first matching non-contraction row's frequency if available.
A primary uses its assigned row's frequency.
Hints retain CSV chord order and append the slot digit only for alts.
For example, `cat,ct` with `cats` in alt1 gives hints `ct` and `ct1` until an assigned primary for `cats` takes precedence.
A multiword alt remains one literal prompt even though book and analysis split on whitespace.

### Mapping fingerprint

Resolve the configured keyboard kind and built-in or custom rows using the [layout inputs](runtime.md#generated-inputs).
The default is `standard` with QWERTY, including the empty thumb row.
Split each row into individual characters, preserving order, punctuation and all underscore placeholders.
The following expression computes the exact default identity for the example alt.

```python
import hashlib
import json

rows = ["_qwertyuiop_", "_asdfghjkl;_", "_zxcvbnm,./_", "____"]
payload = ["cats", "cat", sorted("ct"), 1, "standard", [list(row) for row in rows]]
mapping = hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode("utf-8")).hexdigest()
```

The six values are exact form, exact base, sorted chord character array with duplicates retained, integer slot, kind and nested physical layout.
Use JSON strings with non-ASCII characters intact, a comma and one space between elements at every depth, no indentation or final newline and lowercase hexadecimal output.
Blood assembles the same array from JSON-encoded strings and validated layout rows.
Python generation, the apps and analyze fall back to kind `standard` and JSON `null` layout if resolution fails.
Changing chord order, frequency, pin, effort or layout name alone preserves the hash.
Changing the physical rows, even on an unused key, changes every identity on that board.
Changing `Cats` to `cats` also changes the progress key, so the old entry cannot supply the new card.

## Saved learning state

The [shared paths](interfaces.md#configuration-lifecycle) put all three JSON files in `~/.config/chordgen/` even with a custom config.
A fresh `progress.json` has the following shape with the current UTC date.

```json
{
  "version": 4,
  "speed_samples": [],
  "recall_speed_samples": [],
  "daily": {"date": "2026-12-30", "new_count": 0, "review_count": 0},
  "words": {}
}
```

Each `words` property name is the exact prompt spelling, including uppercase `I`.
Each value holds the following fields.

| Field | Meaning |
| --- | --- |
| `card` | The complete FSRS `Card.to_dict()` object |
| `mapping` | Fingerprint string, possibly absent on a legacy entry |
| `reps`, `lapses` | Total committed attempts and Review-to-Again events for this card |
| `last_seen_date` | UTC calendar date as YYYY-MM-DD or null |
| `wpm_ewma` | Smoothed throughput WPM or null |
| `recall_wpm_ewma` | Optional smoothed recall WPM or null |
| `recall_seconds` | Optional chronological array of unassisted recall durations |

The locked Python fsrs 6.3.1 card contains integer `card_id` (normally epoch milliseconds), integer `state` (1 Learning, 2 Review, 3 Relearning), integer or null `step`, nullable numeric `stability` and `difficulty`, ISO datetime `due` and nullable ISO datetime `last_review`.
Python restores a card with `Card.from_dict` and saves the updated card without the separate review log.
An available form counts as learned in learn's family gate, drill, book, analyze and generation when its own matching or provisionally unidentified card is in Review.
The hint mastery threshold has no bearing on that decision.

### Loading and migration

Both loaders supply missing top-level `words`, `daily` and speed histories in memory.
Neither fills missing counters inside an existing `daily` object.
For example, a record containing only today's date can break the Python budget lookup at `new_count` and triggers `progress.daily` in check.
Versions 2 and 3 become 4 in memory, clearing throughput `speed_samples`, setting every `wpm_ewma` to null and filling absent `lapses` with 0 and `last_seen_date` with null.
Cards, repetition counts, existing quotas and any supplied recall fields survive this conversion.
Loading or upgrading the version alone never triggers a save.
Python's ordinary loader starts empty for missing files, JSON syntax errors, caught OS read errors, non-object roots or unsupported versions.
**Observed risk.** The next learn commit can overwrite an unreadable or unsupported history with this fresh state.
Invalid text encoding or malformed nested data can still cause exceptions because ordinary loading performs little validation.
Blood starts empty for a missing file and fails generation on unreadable or undecodable progress, unsupported versions or invalid word maps.
Blood generation checks surviving available cards by `card.state` alone, accepting 1–3 as unsigned numbers or trimmed integer strings.
A minimal `{"card":{"state":2}}` can therefore pass native reconciliation while Python needs the complete card.
Blood generation treats a non-string mapping as missing, whereas a truthy non-string fails Python's ordinary fingerprint comparison.
The [diagnostic loader](exports.md) reads original records for check and difficult without migrating them.

### Native history readers

Blood builds one ordered view of the [practice repertoire](#practice-repertoire) and saved entries for reports and practice.
Each mapping retains exact spelling, lowercased lookup key, base, chord, slot, source frequency, record number and the existing fingerprint.
Match progress by exact spelling before any case-insensitive text lookup.
The view distinguishes current, legacy, changed, unavailable and invalid entries without modifying the source.
A Review card for an alt confers no mastery on its base or siblings.
For example, a matching Review card for `cat` with no card for `cats` gives one learned primary and zero learned alts.

Read versions 2, 3 and 4, preserving the original data for diagnostics and using the [in-memory migration](#loading-and-migration) for scheduling.
Validate card structure, state, dates, counters and sample containers for reports and practice separately from the lighter existing `gen` reconciliation.
Missing progress means an empty history.
Unreadable, malformed or unsupported history produces a diagnostic and cannot be overwritten by a fresh practice session.
Keep unknown fields on accepted round trips.
The native read-only path never binds a legacy identity, retires a stale card or resets daily counts on disk.

### Reconciliation and generation

Learn reconciles on opening, on session reload and for the committed form before grading.
Generation first reconciles against the dictionary as loaded, using the selected layout for both the original and proposed mappings.
It reconciles against the proposed dictionary only after any [learned mapping protection](interfaces.md#learned-mapping-guarantee) succeeds.
An absent or empty identity binds to the current exact form with a warning because the original mapping is unknown.
A mismatched identity removes the whole entry and clears both global WPM histories whose samples carry no word identifiers.
Matching entries retain their own timing histories and daily counts survive reconciliation.
Simple reconciliation leaves entries outside the supplied repertoire alone.
Generation additionally removes entries for forms lost between dictionaries and clears both histories even if a lost form lacks a card.
Drill, book and analyze can read a legacy Review card provisionally without writing an identity.
Difficult excludes unknown identities from its rankings.

For example, let `H1` denote the fingerprint above and let `B` denote the unchanged primary card for `cat`.
Start with the following rows on QWERTY and use `gen: {alts: {overwrite: true, noun: {forms: [singular, plural]}}}`.

```csv
word,chord,pinned,category,frequency,alt1,alt2,alt3
cat,ct,false,noun,5,cats,,
cap,c,true,,3,,,
car,ca,true,,3,,,
```

The two pins reserve the cheaper choices `c` and `ca`, so automatic assignment keeps `ct`.
Initially `words.cat = B`, `words.cats` has state 2 and mapping `H1`, and the global histories are `[50]` and `[35]`.
With `--preserve-learned`, the learned alt reserves the entire `cat` row including empty slots, even if the primary has yet to graduate.
Without protection, a proposal moving `cats` to slot 2 changes its identity and lists `cats` for confirmation.
A preview or declined write leaves both files byte-for-byte unchanged.
Acceptance leaves `words.cat = B`, removes `words.cats` and writes two empty histories.
The next eligible attempt on `cats` starts a fresh card with the slot 2 fingerprint.
See [save failures](interfaces.md#save-failures) for native staging, rollback and Python write ordering.

### Protected cards

With `--preserve-learned`, each available Review card protects its own exact form and fingerprint for this run.
This includes a legacy Review card bound in memory to its current mapping.
An unavailable form, a card already stale on input, or a card in Learning or Relearning adds no protection.
An alt can protect its owner even if the base has no card.
Protecting the row preserves all its slots, but only learned forms have an independent guarantee about which mapping wins in the repertoire.

Successful protected generation retains each protected card's schedule, repetitions, lapses and individual timing data under the same progress key, subject to the usual [version migration](#loading-and-migration).
Changes to unprotected forms still follow normal reconciliation, including any reset of global speed histories.
The card format and [mapping fingerprint](#mapping-fingerprint) stay the same.

## Terminal input and display

The Textual apps consume emitted characters and cannot distinguish ordinary typing from a firmware macro.
Match each displayed character exactly, including capitalization and internal spaces, then require a separate space to commit.
Backspace retreats one character and Ctrl+W clears the typed prefix without clearing an earlier error.
Escape or Ctrl+C quits and Ctrl+P opens the command palette.
The initial theme defaults to `textual-dark` and unsupported theme names fall back to Textual's default.
Learn and drill center the active column, sizing each column to fit the prompt and displayed hint.
The left padding equals the width of all upcoming columns and their single-space separators, so previews extend to the right.
Typed characters turn green and a mistake flashes the active prompt in reverse red for half a second in these modes.
A visible current hint lights matching keys black on yellow against grey keys, leaving underscores blank.
The slot indicator shows `alt1  alt2  alt3` and lights only the active modifier, keeping the digit separate from the physical keys.
A missing layout suppresses the keyboard.
The standard view splits three letter rows after six columns and displays a nonempty thumb row split after two keys.
The directional view groups three rows into eight three-column fingers with an extra gap between hands and places two tiers of paired three-by-three thumb clusters below.

## Learning queue

Use the [learn settings](../schema.md) to build an FSRS scheduler with desired retention 0.9, fuzzing disabled, five learning steps and two relearning steps by default.
Each sequence contains at least one one-minute step.
FSRS computes stability, difficulty, due times and retrievability.
Within a session the queue cycles unfinished steps immediately without waiting for their nominal intervals.
A new card starts in Learning at step zero.
Good advances one step or graduates at the last step, Hard normally holds the step and Again resets it.
Again on Review increments lapses once and starts Relearning at step zero.
Every commit increments repetitions, including assisted and erroneous attempts.

### Native FSRS scheduling

The Blood scheduler accepts a current card or a new card, an Again, Hard or Good rating, a UTC review instant and the [learning settings](../schema.md).
It returns a compatible card, including the next due instant, and exposes retrievability at a supplied time for queue ordering.
Keep this calculation independent of terminal input, file access, session quotas and the wall clock.
Card creation assigns a persistent integer ID and scheduling preserves that ID.
Recall and throughput use the same scheduler with separate speed observations.

Use the FSRS 6.3.1 behavior pinned by the Python lockfile, including default parameters, stability limits, whole-day interval rounding, elapsed-day rules and no fuzzing.
A step duration is one minute even when the next in-session repetition comes sooner.
Never replace the interval model with a fixed count of successful answers.
The native result can be read by Python's `Card.from_dict` and a Python-produced card can continue in Blood without resetting its state.
The versioned Python scheduler is the build-time reference for fixed-time comparisons, with no runtime import or process.

For example, start a fresh Learning card at 12:00:00 UTC on 1 January 2026 with default settings.
Five Good answers ten seconds apart give the following transitions.

| Review time (UTC) | State after answer | Step | Next due (UTC) |
| --- | --- | --- | --- |
| Jan 1 12:00:00 | Learning | 1 | Jan 1 12:01:00 |
| Jan 1 12:00:10 | Learning | 2 | Jan 1 12:01:10 |
| Jan 1 12:00:20 | Learning | 3 | Jan 1 12:01:20 |
| Jan 1 12:00:30 | Learning | 4 | Jan 1 12:01:30 |
| Jan 1 12:00:40 | Review | null | Jan 3 12:00:40 |

At graduation the stability is 2.3065 and difficulty is approximately 2.09058634.
An Again at that due instant gives Relearning step 0 due at 12:01:40 UTC on January 3.
For identical inputs, state, step and scheduled instants agree exactly with the reference and floating-point stability, difficulty and retrievability agree within relative or absolute tolerance of `1e-9`.
Comparison cases include same-day repeats, a long overdue review, a lapse, Hard during learning and a custom target retention.
Invalid scheduling inputs fail before changing saved history.

### Daily selection

The first commit for a form on a UTC date charges `new_count` for a missing entry or `review_count` for an existing entry.
Update `last_seen_date` on commit and reset both daily counters on a date change at budget lookup or commit.
Subtract these counts from the default 20 new and 200 review allowances, reserving one more place for each queued new or Review form respectively and flooring remaining budgets at zero.
Fill up to `show_words` (10) without duplicating queued forms or reselecting a form that reaches Review this session.

1. Resume Learning and Relearning cards in saved iteration order regardless of quotas, due time or same-day activity.
2. Take Review cards due today or earlier by ascending retrievability, including those due later today.
3. Spend remaining review places on other forms whose active-mode WPM average falls below the slow threshold, slowest first.
4. Take unseen forms by descending numeric source frequency, using zero for blank and retaining repertoire order for ties.

**Observed invalid input.** A nonempty frequency such as `bad` passes `check` and receives the weight floor during generation.
When the new-card budget is positive, sorting the available mappings in learn can raise a numeric conversion error on that same cell.

Both review buckets skip forms seen today.
A new alt needs its own available base in Review and consumes its own new place.
The gate applies only on introduction.
Resuming an unfinished card on a later date can charge a review even when no review places remain.
After committing, move an unfinished card to the tail or replace a graduated card with at most one fresh selection.
Queue counts show blue new, red Learning or Relearning and green Review.
An empty queue shows a quota message when the new allowance is exhausted, otherwise a no-words message suggesting generation.

### Hints and timing

A new form shows its hint and a Learning card shows it below `show_chord_steps` (3).
Relearning hides hints and Review hides them at `mastery_threshold` (3 total attempts).
A current error reveals the hint through the rest of the attempt.
A visible current alt also names its base and modifier.
Normal learn previews the queue and measures throughput.
`learn --recall` displays only the active prompt while retaining the queue and hint rules.
Measure monotonic elapsed seconds from first display of each active prompt, including the first, through the committing space.
Any error yields Again and no speed sample.
A clean recall attempt with any visible current hint receives Good without a sample.
Otherwise compute WPM as `12 × (prompt length + 1) / elapsed seconds` for positive length and elapsed time.
Before adding the sample, compute the active threshold as `slow_wpm_fraction` (0.7) times the median of that mode's global samples once `slow_min_samples` (20) are present.
A nonpositive fraction disables the threshold.
A clean speed strictly below the threshold yields Hard, otherwise use Good, including when timing or threshold is unavailable.
For example, a clean hidden `cats` taking two seconds yields 30 WPM and Hard against a 50 WPM median with default settings and enough samples.
Append positive WPM to `speed_samples` or `recall_speed_samples` and initialize the corresponding word average from its first sample.
Later samples give `0.3 × sample + 0.7 × previous average`.
Also append positive elapsed seconds for measured recall to that form's `recall_seconds`.
Each of these arrays retains its newest 200 observations independently.

## Speed drills

Default drill samples a sorted pool of available forms with their own Review cards.
`drill.include_alts` defaults to true and disabling it removes alt-only forms from both default and explicit pools.
**Schema discrepancy.** The generated setting description suggests graduation of the base suffices, but the default pool checks each alt independently.
A nonempty combined [argument and file list](interfaces.md#command-surface) replaces the pool, preserving duplicates and dropping unmatched spellings case-sensitively.
An empty input file by itself leaves the default pool active.
Custom practice can include unlearned forms and uses raw assigned rows and enabled slots, so even an assigned contraction can pass this filter.
For example, `chordgen drill cat cats` can practise both before graduation, highlighting only learned prompts in yellow.
Empty pools distinguish no graduated words from no matching custom forms.
Initially sample up to `show_words` (10) pool positions without replacement.
After each commit draw one random replacement independently, allowing repeats.
An exact assigned primary supplies the hint before any alt.
**Observed hint discrepancy.** Drill and book build their hint indexes from all assigned rows, including contractions excluded from learning.
For example, let `'s` on chord `s` with category `contraction` precede `cat` on `ct`, with both rows listing `cats` in slot 1.
For a current Review card for `cats`, learn shows `ct1` while drill and book show `s1` when hints are visible.
A mistake reveals the current chord until commit and `always_show_chords` (default false) reveals the whole row.

Start the clock on the first correct character and refresh the timer and running WPM every second.
Time mode ends on the first tick reaching the limit (default 30 seconds).
Count mode ends on the target commit (default 25).
Use actual elapsed wall time and five characters per word, counting accepted characters, committing spaces and partial input without subtracting edits.
Accuracy divides error-free completed words by all completed words, showing zero for none.
List failed prompts with hints in first-error order, deduplicating even when time expires mid-word.
Tab abandons or restarts a session, reloads progress and draws again from the existing dictionary.

### Personal bests

A finished drill saves only a positive WPM strictly above the current layout record.
The score key combines keyboard type and layout name, substituting `custom_layout_name` or `custom` for custom boards.
Changing a custom name can split the leaderboard without affecting learning.
`scores.json` holds a descending history of all record breakers, for example `{"layouts":{"standard:qwerty":[{"wpm":72.5,"date":"2026-12-30"}]}}`.
The summary flags a new record and displays at most five scores with UTC dates.

## Text practice

### Shared text loader

Book and analyze accept case-insensitive `.txt`, `.md`, extensionless text or `.epub` and reject other extensions.
Read plain text as UTF-8 with replacement, leaving Markdown syntax in place.
In Python, EbookLib supplies EPUB document items in enumeration order, potentially including navigation text.
Beautiful Soup's HTML parser extracts each item's text with newline separators.
Use the first Dublin Core title if present and nonempty, otherwise the file stem.
Apply the [character substitution table](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/src/chordgen/book.py#L64-L176) before splitting, preserving unmapped characters.
For example, `“café”—ﬁrst…` becomes `"cafe"-first...`.
Normalize newlines, split at blank lines, collapse remaining whitespace and discard empty paragraphs.
Keep whitespace-separated tokens with their paragraph index and record each paragraph's first token position.
A token is typeable as a word if it contains any alphabetic character.
Build its lookup key by lowercasing, joining all runs of ASCII letters and apostrophes and trimming outer apostrophes.
Thus `well-read` becomes `wellread`, `don't` retains its apostrophe and a word with no usable key can still require typing.

### Native document reader

The standalone reader converts a local path into a title, ordered paragraph starts and a flat sequence of tokens with display text, word flag, lookup key and paragraph number.
The reader also retains the original file identity for [resume state](#resume-state).
Use the same normalization, paragraph splitting and token order as the shared text loader above, including punctuation-only tokens.
The typeable-character substitutions ship as embedded data.

For EPUB, the same in-process ZIP reader used for vocabulary archives opens the container, package metadata and referenced documents.
Resolve members relative to their containing document and enumerate document items in the Python reader's order, including navigation documents where present.
Decode entities, extract visible text with newline separators and split each document independently into paragraphs.
Ignore external resources and never execute scripts or fetch content.
Bad archives, missing required documents, unsupported formats and unreadable paths fail with a filename and reason.
No partially parsed book becomes a saved session.

### Cursor and feedback

Wrap greedily at `max_width` (80 characters by default or for nonpositive values), keeping oversized tokens whole and separating paragraphs by a blank line.
Center the text block and keep the active line near the middle of the available height, refreshing on resize.
Left and right move by word, skipping non-word tokens which remain visible.
Up and down move one rendered text line and Page Up or Page Down moves half the visible line count rounded down, at least one.
The page height counts text lines before inserting chord rows, so visible hints can leave fewer text lines on screen than the jump calculation assumes.
Line jumps skip blank spacers in the travel direction and seek the first word from the target line.
Navigation clears partial input, the word error flag and the end marker.
The status shows title, paragraph position and sliding WPM with the keyboard docked below.
An empty book displays an empty-book message.

Learned highlighting uses lowercase lookup after exact identity checks and covers only the span from first to last alphabetic character.
Type the normalized token exactly, including surrounding punctuation.
On a learned `you?`, a space immediately after `you` counts toward WPM but leaves the cursor waiting for `?` and a final committing space.
A mistake flashes red for 0.4 seconds.
Mistyping leading or trailing punctuation leaves the position and hint state unchanged.
An error inside the core or at the committing space reveals a learned hint and normally returns to the first letter, preserving leading punctuation.
Unlearned words and `reset_word_on_mistake: false` retain the error position.
`always_show_chords` defaults to false and when enabled shows hints under all visible learned forms.
The display prefers a lowercase primary lookup over an alt.
The [drill hint discrepancy](#speed-drills) also applies here when a contraction claims an earlier slot.
**Observed limitation.** Book builds separate hint tables from raw rows, so duplicate primary or case-variant alt spellings can overwrite earlier hints even though repertoire ownership keeps the first.

Refresh WPM every second using accepted characters in the last `wpm_window_seconds` (30), including spaces and retyped characters.
Divide by five and by the smaller of elapsed minutes since the first accepted character and window minutes, returning zero for no events or nonpositive duration.
Committing the final word leaves the cursor there with an end marker.

### Resume state

`books.json` contains a `books` object keyed by the lowercase SHA-1 hex digest of the original file bytes.
Moving a book retains its position and changing its bytes selects a different entry.
Each entry stores `title`, zero-based `token_index` including non-word tokens and `updated_at` as an ISO UTC datetime.
`--restart` immediately saves index zero for this content.
A missing or unparseable index defaults to zero.
Clamp to the token range, seeking the next word if necessary or falling back to the last word.
Only the token position persists, so resuming after completion returns to the last word.

## Background saves

Practice timers update displays and finish timed drills inside the command process.
Save operations run synchronously in response to events.
Learn writes the entire progress object after each committing space, including pending migration and reconciliation.
Quitting with a partially typed word leaves that attempt unrecorded.
Drill writes scores only on a qualifying finish.
Book writes the cursor on advancement to another word, navigation, restart and normal quit.
Neither drill nor book updates FSRS, daily counters or learning speed histories.
All three apps write changed themes to the selected YAML through the [configuration callback](interfaces.md#configuration-lifecycle).
Missing scores or book state, OS read errors, JSON syntax errors and non-object roots give empty histories in memory.
Python creates parent directories and directly replaces JSON contents with two-space indented `json.dumps` output using default ASCII escaping and no final newline.
These writes have no locking, rollback or background retry, so concurrent sessions can overwrite one another.
Blood generation alone uses its own pretty JSON writer with non-ASCII escaping and the [staged save procedure](interfaces.md#save-failures).

## Text analysis

`chordgen-blood analyze TEXT [--limit N] [--baseline-wpm FLOAT]` consumes the [shared text loader](#shared-text-loader), dictionary repertoire and read-only history view.
Use the same analysis for local TXT, Markdown, extensionless text and EPUB.
Report totals, assigned and learned percentages to one decimal place, legacy warnings, both frequency lists, next forms, unmeasured count and optional timing comparisons in that order.
Show empty lists explicitly and distinguish missing measurements from measured zero savings.
Use two decimal places for estimated seconds and include sample counts.
A missing baseline still permits coverage and learning recommendations.
Reject a nonpositive limit or a supplied nonpositive or nonfinite WPM before producing estimates.
No report saves a cursor or grades a card.

[Analyze](../commands/analyze.md) counts only word tokens with usable lookup keys, including repeated occurrences.
Report total and distinct words, assigned primary and alt counts, and learned coverage over the same token denominator.
Empty input yields zero percent.
Warn about provisional legacy cards across the repertoire, even outside the text.
Rank uncovered and available-but-unlearned forms separately by descending occurrences then lowercase spelling.
Group unlearned alts behind an unlearned base even if it never occurs in the text.
Once the base graduates each remaining alt becomes an independent recommendation.
Sort listed forms alphabetically and recommendations by descending combined occurrences then lowercase target.
For `Cat, cats cats dog!` with only the example family available and neither learned, three of four tokens are assigned and the `cat` recommendation covers three after both forms graduate.
Graduating `cat` alone yields one learned token and leaves a two-token `cats` recommendation.
The default limit of 20 applies separately to each list after aggregation.

Both reports take only finite positive numeric `recall_seconds` values, excluding booleans, from exact fingerprint matches regardless of FSRS state.
Neither substitutes WPM histories or averages for elapsed observations.
Analyze counts assigned tokens lacking such observations even without a baseline.
A finite positive `--baseline-wpm` enables comparisons for forms with at least one valid observation.
Estimate ordinary seconds as `12 × (form length + 1) / baseline WPM`.
Multiply ordinary seconds minus median recall seconds by occurrences and list the smallest savings first, breaking ties by lowercase spelling.
At 60 WPM, two occurrences of `cats` with a 1.2-second median yield an estimated loss of 0.4 seconds.
These estimates include recognition and execution and cannot establish actual chord use or passage savings.
The report leaves the text, cursor, dictionary, config and progress files unchanged.

## Difficulty report

`chordgen-blood difficult [--limit N]` uses the same raw config, full-width CSV checks and progress diagnostics as the Python report.
It validates a positive limit before opening files and writes the report to stdout.
An invalid limit, unreadable input or malformed card returns status 1.
It prints the same identity totals, rankings, sample counts, leech labels and per-slot summaries in the order below, including explicit empty rankings.
For example, a stale card with more lapses than every current card contributes only to the changed count.
A malformed card is identified by its exact key while other valid cards remain visible.

[Difficult](../commands/difficult.md) reads the original files without binding identities, creating directories or changing records.
Missing progress is valid empty evidence.
File-level diagnostic errors, an unresolved or effectively empty layout, or blank or whitespace-containing dictionary words block the report with status 1.
Validate each entry's card by FSRS deserialization, nullable string identity, nonnegative integer counters if present, nullable numeric averages and list-shaped recall observations if present.
The Python numeric check accepts booleans for the averages, although recall duration filtering excludes them.
Classify entries in priority order as invalid, unavailable exact spelling, unknown identity, changed identity or current.
Malformed cards produce a partial report of the remaining evidence and exit 1.
Valid reports including empty ones exit 0.
Only current entries contribute to either ranking.

- Rank positive lifetime lapses highest first and label a form a leech at a positive `learn.leech_threshold` (default 8), disabling labels at zero.
- Rank median unassisted seconds longest first with a minimum of three valid samples.
- Resolve ties by lowercase then exact spelling and show up to 10 entries per ranking by default.
- Include prompt, hint, base, slot, lapses, repetitions, median or unmeasured status, sample count and prompt length.
- Count forms below three observations and summarize all current cards by primary and each alt slot before truncation.
- For each slot show card count, cards with lapses, total lapses and cards meeting the recall minimum.

For example, `cats` with eight lapses and two observations of 1 and 2 seconds shows a leech label and 1.5-second median only in the lapse ranking.
The observations carry no timestamps and slot totals reflect unequal exposure.
Neither ranking changes scheduling, proves physical discomfort or validates installed firmware.
