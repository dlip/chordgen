# Chord generation

Generation chooses simultaneous keys for primary words and leaves a form without its own chord when an assigned base makes it reachable through an alt slot.
The [command and file contract](interfaces.md#preview-and-acceptance) covers input, learned protection, preview, confirmation and saving.
The [vocabulary rules](vocabulary.md) define base forms and slot contents.
Settings below belong to `gen` in the [configuration schema](../schema.md).

## Row preparation

Keep original CSV positions throughout generation, including extra columns and rows that receive no chord.
Match words by lowercase spelling without trimming the primary.
Exclude `ignore_words` case-insensitively, clearing chord, three slots and debug even on a manual pin.
The default list is `ha ho hoo doo hee ah um eh hm ya oi em mps non`.
A request to preserve an ignored learned base fails before assignment.

Python scores active rows and then fills alts in two ordered process-pool maps with chunk size 10.
Python skips scoring an assigned manual pin but can score a learned row whose chord it later restores.
Python restores the original three slots on every manual pin and the original chord and slots on every protected learned base.
Blood fills alts on unprotected rows before scoring and skips filling them on manual pins and protected learned bases.
Both apply slot generation even to ordinary short rows and finish it before determining coverage.
With `alts.overwrite` false by default, existing nonempty slots survive generation.

Reserve every nonempty manually pinned or protected learned chord without checking layout, length, replacement or effort.
Use the chord's characters sorted in ascending Unicode order as its identity, preserving case and multiplicity.
Two reservations for the same key, such as `tc` and `ct`, stop generation.
Clear every other active chord, including previous automatic choices.
An empty manual pin protects the slots but enters ordinary assignment if eligible.
After reservations, keep only the first active row per lowercase word for optimization and coverage.
Later duplicates remain in the output and any keys they reserve stay unavailable.
Eligible rows are unreserved first occurrences with at least `min_word_length` characters in the original word (default 3), or unreserved first occurrences with category exactly `contraction`.
Blood clamps negative length floors to zero and Python compares lengths directly.
Validate sorted-key uniqueness across nonempty assignments before saving.

## Candidate order and replacement

Lowercase the word and enumerate nonempty subsequences that include position zero and preserve character order.
Visit inclusion before exclusion at each subsequent position, retaining repeated spellings from distinct paths.
For `abcd` the order is `abcd abc abd ab acd ac ad a`.
Apply `key_replacement` (default empty) once per character without chaining or modifying the word or alts.
A source is one non-whitespace character unchanged by lowercasing, including punctuation.
Python requires a single alphabetic lowercase target and Blood requires a single target unchanged by lowercasing and changed by uppercasing.
Keyboard membership is checked during scoring.
For the contraction `'s`, default QWERTY rejects both candidates because the apostrophe is absent.
Mapping the apostrophe to `x` yields `xs` and `x`, never `s`.

Reject unknown keys and repeated keys, including repeats introduced by replacement.
An unavailable initial key rules out the word while later unavailable characters can be omitted.
Python materializes subsequences before replacement, scores each, drops score −1, sorts stably by ascending score and applies `min_chord_length` at assignment.
Blood maps characters to key IDs first, explores extensions in increasing position order, prunes impossible presses and emits each prefix after its extensions.
Blood filters by length at emission and sorts by score then emission index.
The minimum chord length defaults to 0 and never creates an empty candidate.
Keep duplicate candidates through diagnostics even when matching uses a single edge.

## Keyboard geometry

Use the [generated keyboard tables](runtime.md#generated-inputs) as data for named layouts, custom templates, finger IDs, directions and bans.
Select `keyboard.type` (default `standard`) and the matching subsection's `layout`, or use its full `custom_layout` rows when the name is `custom`.
Read each row left to right with zero-based coordinates.
A repeated label, including `_`, takes its last position in row-major order for key lookup.
Append the reverse of each `effort_map` string to itself and index by column.
Each digit contributes its integer value and a nonnumeric symbol contributes −1 to the sum.
Add the applicable penalties to total effort.
A penalty setting of −1 forbids any occurrence of that pattern.
A final score of exactly −1 also discards the candidate.

### Standard keyboard

The default `qwerty` rows are `_qwertyuiop_`, `_asdfghjkl;_`, `_zxcvbnm,./_` and `____`.
The other presets are `colemak`, `colemak_dh`, `canary`, `engram_2021`, `engram_en` and `enthium_v14`.
The four effort strings default to `965446`, `732116`, `865536` and `43`.
The top, middle and bottom rows each have finger IDs `1 1 2 3 4 4 5 5 6 7 8 8`, with six columns per hand.
The thumb row has IDs `9 9 0 0`.

Reject any candidate containing both labels of a banned pair, even if the two positions have the same label.
On the left, ban every cross-row pair between columns 4 and 5 and between columns 0 and 1 on the first three rows.
Using `row,column` coordinates, also ban `1,5 + 2,3`, `0,2 + 2,1`, `0,1 + 1,2`, `1,1 + 2,2`, `0,2 + 1,3` and `1,2 + 2,3`.
Mirror every ban on the right by replacing each column c with 11 − c.
Reject top and bottom presses in the same column.
Add `same_column_chord_penalty` (2) for each top/middle or middle/bottom pair in the same column.
Add `same_row_chord_penalty` (2) for each horizontally adjacent pair with the same finger ID, including thumbs.
For each hand add `scissor_penalty` (3) times the smaller of its top and bottom press counts.
On QWERTY, `qa` scores 6 + 3 + 2 = 11, `az` scores 3 + 6 + 2 = 11 and `qz` is impossible.

### Directional keyboard

The default is `charachorder` with alternatives `stained` and `svalboard_qwerty`.
Use three rows of width 24 followed by six rows of width 6.
Left-hand efforts default to `040030020020`, `695594493493`, `030020010010` followed by `030`, `192`, `040` twice.
The first three left half-rows consist of four three-column switches with IDs 1 through 4.
The two lower groups of three left half-rows each use switch ID 5.
Each switch has directions `_u_`, `oci`, `_d_` from top to bottom, with finger ID 0 at the four corners.
Mirror the half-row finger and direction sequences for the right hand and add 5 to positive right-hand IDs.
Reject any repeated finger ID across the chord.
For each nonempty hand add `directional_change_penalty` (2) multiplied by (distinct directions on that hand − 1).
Standard pair and scissor rules do not apply.
On CharaChorder, `ui` uses two directions on the left and incurs one change, while `et` incurs none.

## Family utility

A potential owner is an eligible or reserved row that passes the category's base-form test.
Take its three slots, trim and lowercase each, remove blanks and the owner's own name, then deduplicate and sort by name.
Only references to active first occurrences affect allocation.
A manual slot can establish coverage even when automatic filling is disabled.
Put eligible words referenced by any potential owner into a pending list and all other eligible words into the initial batch, preserving CSV order in each.
A reference defers a word even when its owner has no candidates.
Actual coverage consists only of direct slots of owners with nonempty chords.

Use floating-point frequency as supplied by the source and leave its CSV text unchanged.
For each active first occurrence compute `utility = max(parsed_frequency, min_frequency_weight) ** frequency_exponent`.
Missing or unparseable values use the floor, which defaults to 1.0.
The exponent defaults to 3.0 and must be positive.
Compute weights once per batch before splitting it into tiers.
Start each row at its own utility and mark all batch primaries, already assigned primaries and their actual coverage as claimed.
Visit batch rows in CSV order and allow a row to claim forms only if it has a length-qualified candidate outside the current reservations.
Add the utility of each unclaimed referenced row in sorted name order and immediately mark it claimed.
Even a short ineligible form with a dictionary row can contribute.
A slot without a dictionary row adds zero.
A shared form contributes once per batch to the first viable owner, even if the matcher ultimately leaves that owner unassigned.
For example, `cat` at frequency 2 with `cats` at 3 weighs 8 + 27 = 35, even if two slots name `cats`.

## Tiers and matching

Read `assignment.priority_tiers` as strictly increasing positive cumulative counts within the current batch.
The default `[]` solves the whole batch together.
The order is CSV order after filtering and deferral, so frequency rank applies only when the input already has that order.
For example, with QWERTY, blank categories and a cutoff of 1, `cat` at frequency 1 before `cow` at frequency 7 receives `c` and leaves `co` for `cow`.
For `[2,5]`, solve the first two rows, the next three and the remainder, clamping boundaries to batch size and skipping empty slices.
Reapply these boundaries from the start of every recovery batch.
Remove currently reserved keys before constructing each tier and permanently reserve the tier's successful keys afterward.
Weights remain fixed across the tiers of a batch.

For one tier, form a sparse rectangular graph with one row per word in slice order.
Number real columns from zero by first encounter of a sorted key while scanning rows then score-ordered candidates.
For each row and column keep the lowest score, retaining the first spelling on a tie.
Use the retained spelling in the dictionary, so `ba` can win a column identified by `ab`.
Append one private slack column per row in row order.
Store each row's edges in ascending column order with all missing edges unavailable.
A real edge costs `score * weight + 1e-9` in double precision.
A slack edge costs `assignment.unmatched_penalty * weight + 1e-9`, with penalty 10000.0 by default.
The common offset keeps zero-score edges present in sparse matching.
Minimize total edge cost by matching every row to one distinct column, allowing earlier choices within the tier to move.
Slack leaves the row blank and can win even when a real option is free.
For example, two rows sharing a single cost-1 column with respective slack costs 3 and 8 give the column to the second row for a total of 4 before offsets.

### Equal costs and augmenting paths

Python builds a float64 CSR matrix and calls SciPy's `scipy.sparse.csgraph.min_weight_full_bipartite_matching` (locked version 1.17.0).
Use that implementation and column order to reproduce Python ties.
Blood implements the following sparse shortest augmenting path search with exact floating-point comparisons.

1. Initialize column prices to zero and all rows and columns to unmatched.
2. Process root rows in order, resetting distances to infinity and clearing seen, frontier and scanned sets for each root.
3. For each root edge set its column distance to cost minus price and its parent to the root.
4. Whenever the frontier is empty, gather all unseen columns at the minimum finite distance in ascending column order.
5. Stop the search at the first free column in this group if present.
6. Otherwise mark the group seen and push it in that order onto a last-in-first-out frontier.
7. Pop column c, record it as scanned and visit its owning row r.
8. Compute `offset = cost(r,c) - price[c] - distance[c]`.
9. For each unseen neighbor j of r in column order, set `d = cost(r,j) - price[j] - offset`.
10. Only a strict improvement replaces the distance and parent of j with d and r.
11. On an improvement with d equal to the distance of c, stop immediately at j if free or mark j seen and push it onto the frontier.
12. Continue popping or replenishing the frontier until reaching a free target.
13. For each scanned column add its distance minus the target distance to its price.
14. Assign the target to its parent row and repeat with that row's previous column until reaching the unmatched root.

For a single row with several equal minimum costs the first real column wins over later equal columns, including slack.
Equal total costs across multiple rows do not imply a lexical tie-break on words or chord spellings.

## Recovery

After the initial batch remove actually covered rows from pending.
Among the remaining rows take all words absent from the union of the remaining rows' potential slots as the next batch.
If none qualify, take the first pending row alone to break a cycle.
Recompute family claims and solve against remaining keys, then remove all attempted rows regardless of success.
Repeat from actual coverage until pending is empty.
A covered but unassigned intermediate row cannot cover its own slots.
Keep alt definitions on unassigned rows so the next generation sees the same relationships.

For example, use default QWERTY with `min_chord_length: 2`, blank categories and frequencies, and the following rows.

```csv
word,chord,pinned,category,frequency,alt1,alt2,alt3
pin,ba,true,,,,,
abb,,false,,,cat,,
cat,,false,,,,,
```

The only viable spelling for `abb` is `ab` twice, and the pin occupies its sorted key.
The failed owner keeps slot 1 and recovery assigns `ca` to `cat` at score 8.
The same inputs and settings on the saved rows release the automatic `ca` and select it again.

## Checking the final assignment

With `--preserve-learned`, reserving the original base and its slots constrains the solver.
The [learned mapping guarantee](interfaces.md#learned-mapping-guarantee) also applies to the completed proposal, after every tier, recovery pass and ignored-row restoration.
Both generators build the [practice repertoire](practice.md#practice-repertoire) from the proposed rows in original CSV order using the same layout as the input.
Use the winning primary or first active alt for each lookup key, including slots generated during this run.
Family weights and coverage alone cannot establish ownership because practice also sees manual slots on rows that fail the base-form test.

For example, a verb row for `ran` on `rn` can carry a manual `running` in slot 1 even though `ran` fails the verb base test.
With only that row and an unassigned `running` row on default QWERTY, the solver proposes `r` for `running`.
The new primary displaces the learned alt `rn1` regardless of row order.
This is a [protection conflict](interfaces.md#protection-conflicts) even when the chord and slots on `ran` remain unchanged.
The generators reject a conflicting assignment as a whole without retrying the solver, suppressing a competing slot, reordering rows or saving a partial dictionary.

## Diagnostics

For each nonempty tier print its phase (`Tier` or `Recovery`), one-based index, configured cutoff count plus one, slice size, matched and unmatched counts and cost.
Sum only real picks as score times weight in row order, excluding reserved rows, slack charges and offsets.
Print tier and total costs to one decimal place, accumulating the total before formatting.
Reclassify eligible blank rows in CSV order after recovery as actually covered or missing.
For missing rows show up to three length-qualified candidates before reservation filtering, including repeated spellings, with the final holder or `(free?)`.
Use `(no candidates)` for an empty list.
Python reports duplicates together after missing rows and Blood logs `Ignored duplicate WORD` per duplicate before tier summaries.
List covered rows as skipped before the final cost.
For the example the assignment report reads

```text
Tier 1/1 (n=1): 0 matched, 1 unmatched, cost=0.0
Recovery 1/1 (n=1): 1 matched, 0 unmatched, cost=8.0
Unable to find any options for 1 words:
  abb: blocked by [ab -> pin, ab -> pin]
Cost: 8.0
```

With `debug: true` the attempted rows receive `unmatched w=1.000` and `w=1.000 pick=ca:8 cands=[ca:8 ct:14 cat:17]`, respectively.
Format weights to three decimal places and show integer scores.
Show up to four candidates after removing earlier reservations but before merging equal keys or applying this tier's choices.
The chosen option can lie outside the displayed four.
Debug defaults to false and the [writer](interfaces.md#dictionary-contract) then removes the column.

## Observed limitations

Unattempted active rows can retain stale debug text when debug is enabled.
Python's duplicate diagnostics can show a later duplicate's reserved key as free because its holder index only includes first occurrences.
Blood tracks all reservation holders.
Python restores protected fields by the last lowercased original word match, so duplicate rows can also change which slots survive.
Blood uses each row's own fields.
Blood validates exact layout dimensions, matching effort row counts and ASCII effort rows at least half the layout width.
Python relies on indexing and can fail on malformed dimensions or accept a different shape.
Python mirrors directional effort twice, which has no effect on the default widths but can make shorter effort strings usable.
Blood rejects nonfinite computed utility explicitly while Python can propagate invalid numbers into exponentiation or matching.
Even finite utility can overflow when multiplied by a penalty.
For example, with default settings, an unassigned `#bad` at frequency `1e102` has no real edge and its slack cost overflows.
The Blood 0.0.25 release build fails the nonempty frontier assertion with exit status 101 in this case.
The optimum applies to each tier's graph with its fixed weights.
Potential family claims and earlier tier choices can leave forms without chords even when a different joint allocation exists.
