# Vocabulary and inflection

Python [setup](../commands/setup.md) seeds the dictionary and [add](../commands/add.md) extends it one accepted mapping at a time.
Both Python and Blood generate alternate spellings from the saved category and word.
For example, a single chord for `run` can also type `runs`, `ran` and `running` with three different slot modifiers.
The dictionary can still contain a separate row for `ran` with its own frequency.

## Sources and cache

After [configuration loading](interfaces.md#configuration-lifecycle), setup exits successfully if `gen.file` exists and `--force` is absent, even before checking the source name.
Otherwise an unknown source aborts with the list of available names.
Force replaces the dictionary, including hand edits, without refreshing the archive or resetting practice progress.
The source registry maps each exact name to an adapter that fetches a file and streams spelling, floating-point frequency and category in source order.
Higher values mean more frequent within one source.
Both current sources use Zipf scores.

| Source | Download and cache filename | Input fields |
| --- | --- | --- |
| `subtlex-us` (default) | [US archive](https://www.ugent.be/pp/experimentele-psychologie/en/research/documents/subtlexus/subtlexus1.zip) as `subtlex-us.zip` | openpyxl reads cached values on the active sheet from row 2, with word in A, dominant part of speech in J and frequency in O. |
| `subtlex-uk` | [UK archive](https://psychology.nottingham.ac.uk/subtlex-uk/SUBTLEX-UK.txt.zip) as `subtlex-uk.zip` | A UTF-8 tab-delimited reader replaces decoding errors and reads `Spelling`, `DomPoS` and `LogFreq(Zipf)`. |

Create `~/.config/chordgen/cache/` as needed and reuse an existing archive solely by filename.
On a cache miss, request with user agent `Mozilla/5.0`, stream 64 KiB chunks into the sibling `.zip.part` and replace the archive on completion.
Extract on every build, requiring exactly one non-directory member.
Download, archive and workbook errors propagate before opening the output CSV.
A corrupt cached archive can therefore fail repeatedly until removed.
Skip missing words and missing or unparseable frequencies.
US converts the word cell to text as supplied and UK trims surrounding whitespace.

## Normalization and selection

Trim and lowercase the source part of speech.
Keep `noun`, `verb`, `adjective`, `adverb` and `pronoun` as categories.
Mark `name` and `letter` for removal and map other tags, including generic `number`, to blank.
Apply the following spelling rules case-insensitively in order.

1. Mark contraction stems `ca`, `wo`, `ai` and fragments `co`, `na`, `da` for removal.
2. Rewrite `s`, `re`, `m`, `ve`, `ll`, `d` as `'s`, `'re`, `'m`, `'ve`, `'ll`, `'d` and label them `contraction`, even over a letter tag.
3. Normalize `n't` to lowercase and label it `contraction` without adding another apostrophe.
4. Keep remaining removal markers, so a name like `Will` stays excluded.
5. Clear the category of `eh` and retag both sides of the demonstrative, modal and number families below regardless of ordinary source tag.

Reject every underscore-prefixed category.
Accept spellings matching `^'?[A-Za-z]+(?:'[A-Za-z]+)?$`, including `o'clock` and `ma'am`.
Of single characters keep only `a` and `I` in either case.
An apostrophe alone does not determine the category.
Keep the first acceptable occurrence of each lowercase spelling at or above `--min-frequency` (default 3.0), preserving its spelling, category and frequency.
A later higher score cannot displace an earlier qualifying duplicate, so the choice relies on source ordering.
Sort survivors by decreasing frequency then increasing lowercase spelling and take the first `--size` (default 2000).
The implementation uses a Python slice, so zero gives only a header and a negative size cuts rows from the end.
Create the parent and write the [canonical CSV](interfaces.md#dictionary-contract) directly with LF endings, two decimal places, `pinned=false` and empty chord and slots.
For example, source cells `RE`, `Letter`, `5.7` produce `'re,,false,contraction,5.70,,,`.
Setup applies neither the generation ignore list nor the minimum word length.

## Interactive additions

Process positional arguments before whitespace-separated file tokens, aborting before prompts on a missing file or empty collection.
Trim each input, skip blanks and retain spelling without the SUBTLEX filters.
Skip a word with a notice if its trimmed lowercase spelling already occurs as a primary or nonempty slot, even on an unassigned row.
Include earlier additions in the same batch in all word and chord checks.

Suggest the demonstrative, modal or number category from the spelling tables first.
Otherwise Python uses the first token of PatternLite's `pattern.en.parse(word, lemmata=False)`.
Map tag prefixes `VB`, `NN`, `JJ` and `RB` to verb, noun, adjective and adverb respectively.
Other tags, empty results and parser exceptions yield blank, with exceptions logged.
The automatic table omits pronouns and contractions and the Python parser mapping cannot suggest either category.
Use menu numbers 1 through 10 for none, verb, noun, adjective, adverb, pronoun, demonstrative, modal, number and contraction in that order.
Enter accepts the marked suggestion and invalid category input warns and keeps it.

Score the unassigned word with the configured keyboard and show up to ten options in ascending score order with one-based indices.
Exclude options shorter than `gen.min_chord_length` (default 0) and those matching an existing trimmed chord by sorted characters.
Enter chooses the first available option and a valid number chooses that entry.
With no options the user can still type a custom chord.
Lowercase custom input and require a nonempty chord meeting the length floor, starting with the word's lowercased first character and passing the sorted collision check.
Apply `gen.key_replacement` for the keyboard score and reject a score of −1.
Custom validation imposes neither the minimum word length nor the remaining subsequence constraint.
On a supported terminal the prompt handles backspace and shows valid input in green or invalid input in red with a reason.
Invalid submission waits for correction and line-based fallback prompts again after an error.
End of input at the line-based chord prompt skips the word.

Generate slots from the chosen category, clearing each new slot whose trimmed lowercase value already occurs in the dictionary.
Append the row with blank frequency and `pinned=true`, then report the mapping, its three slots and eventually the batch count.
For example, choosing `ba` for noun `banana` gives `banana,ba,true,noun,,bananas,,` unless `bananas` already exists, in which case slot 1 stays empty.
In Python each acceptance rewrites the loaded rows plus the new row to a sibling `.tmp` file and calls `os.replace` over the dictionary.
Opening the fixed path (normally `chords.csv.tmp`) truncates any existing file there and follows a temporary-path symlink to its target.
An interruption leaves earlier completed replacements in place.
**Observed data loss.** The rewrite normalizes pins and retains only the eight canonical fields, dropping extra columns including notes and debug data.
Back up custom columns before using `add`.
The replacement can replace a symlink itself and does not coordinate with concurrent editors.

### Standalone additions

`chordgen-blood add banana` and `chordgen-blood add -f words.txt` use the input order, duplicate checks, numbered override menu and ten candidate choices above.
Resolve and read any words file before the first acceptance.
The native prompt uses live validation on an interactive terminal and reads complete lines from redirected input.
An interrupted batch retains every earlier accepted addition and leaves the pending word uncommitted.

Suggest demonstratives, modals and numbers first using the shared spelling tables.
For open classes use embedded English lexical data and native rules for verb, noun, adjective and adverb suggestions.
Use the first supported tag for the exact spelling in the embedded lexicon, then try its lowercase spelling, then unambiguous native rules.
Offer the empty category if the word is unknown or competing rules leave the answer uncertain.
For example, `banana` suggests noun, `can` suggests modal and an unknown token without a rule defaults to none.
Enter accepts the suggestion and a numbered category overrides it, including pronoun and contraction.
The selected category alone determines generated slots.
Suggestions may differ from Python on ambiguous and unfamiliar words.
The executable needs no Python tagger, downloadable model or remote lookup.

Use the native generator's scoring, layout, replacement and inflection data with the stored dictionary.
For a custom chord, enforce the initial letter and length rules above, apply configured key replacements once, validate the mapped keys against the keyboard and show the mapped chord before accepting.
For example, with `q` mapped to `k`, typing `qa` for `quartz` proposes `ka` and fails if `ak` is taken.
Suggested chords already contain their mapped keys and receive no further replacement.
Check uniqueness on the physical keys being stored, including keys reserved earlier in the batch.
Reject an invalid or occupied chord with an explanation and keep the prompt active.
Honor deliberate slot gaps on existing rows and suppress new slots that collide with known forms.

A successful addition appends a pinned row with blank frequency and preserves existing row order, extra named columns, debug values and manual edits.
Fill extra columns on the appended row with empty cells and make legacy pin values explicit.
Publish each accepted CSV via a unique sibling file at the resolved destination, preserving symlinks and permissions.
No shared fixed `.tmp` file is truncated.
A failed replacement reports the word and path, stops the batch and preserves the last successful dictionary.
Adding a word neither regenerates other rows nor writes practice history.

## Slot order and hand edits

Each [gen.alts category](../schema.md) defaults to enabled and accepts zero to three ordered form names.
The first, second and third names target `alt1`, `alt2` and `alt3` respectively.
A dash below represents an empty cell for an initially empty row.

| Category | Default forms in order | Other accepted forms | Input | alt1 | alt2 | alt3 |
| --- | --- | --- | --- | --- | --- | --- |
| verb | 3sg, past, gerund | ppart | walk | walks | walked | walking |
| noun | plural | singular | country | countries | — | — |
| adjective | comparative, superlative | — | big | bigger | biggest | — |
| adverb | — | comparative, superlative | quickly | — | — | — |
| pronoun | objective, possessive_det, reflexive | nominative, possessive_pron | I | me | my | myself |
| demonstrative | plural, distal | singular, proximal | this | these | that | — |
| modal | past | present | can | could | — | — |
| number | ordinal | cardinal | two | second | — | — |

By default `overwrite=false` preserves every nonempty slot and fills only empty positions.
With overwrite enabled clear all three positions before checking category, enabled state or base status.
Use exact lowercase category labels from the CSV without retagging during generation.
Blank categories, contractions and adverbs generate nothing, even with configured adverb forms.
Skip empty results and case-insensitive matches to the input without moving later forms forward.
Do not deduplicate siblings, so `she` gives `her`, `her`, `herself` and `you` gives blank, `your`, `yourself`.
An unpinned verb `run` with only slot 2 set to `sprinted` gives `runs`, `sprinted`, `running` by default.
With overwrite and forms `[ppart, gerund, 3sg]`, the same row gives blank, `running`, `runs` because the participle is `run`.
A pinned `run,ru,true,verb,6.77,,sprinted,` keeps both gaps and the manual slot under either setting.
A pin protects slots even with an empty chord, though only an assigned chord reserves keys.
Python scores first, generates slots in worker processes and restores original slots for pins and protected learned families.
Blood skips filling protected rows and computes slots before constructing the matching request.
Both apply [ignore and learned protection](interfaces.md#preview-and-acceptance) before committing assignments.

## Base forms and coverage

Test the lowercased word for base status independently of whether a category generates new slots.
A verb qualifies if its lemma equals the word or is empty, so `run` qualifies and `ran` and `running` do not.
A noun requires an unchanged or empty singular and fails if pluralization merely adds another s to a final s, as in `mpss` from `mps`.
Only nominative `I`, `you`, `he`, `she`, `it`, `we` and `they` qualify as personal pronoun bases.
Only `this` qualifies among `this`, `that`, `these` and `those`.
Only the present member qualifies in can/could, will/would, shall/should and may/might.
The modal `must` qualifies but has no past.
Number bases are the English cardinals one through twenty, the tens thirty through ninety, hundred, thousand and million.
Their corresponding ordinals such as `first`, `twentieth` and `hundredth` do not qualify.
All other categories pass the base test, including adjectives such as `better` and rows with no category.

Unlike add, both generators retain slots matching other primaries for [family coverage and assignment](generation.md).
Only reserved or length-eligible bases contribute coverage, using distinct trimmed lowercase slots other than the primary itself.
Thus `I` can have three slot definitions but misses the default three-character floor for automatic assignment.
Category `contraction` bypasses that floor and keeps apostrophes in the candidate spelling.
A leading apostrophe requires a usable key or a replacement such as `{"'": "x"}` because the first character is mandatory.
See [exports](exports.md) for the effect on preceding spaces and shifted forms.
Unassigned rows retain their definitions without making those slots typeable.

## English morphology

Python loads PatternLite 3.6 through `pattern.en` and caches verb lemmas, noun singulars and plurals per process.
An exception in an individual form function is logged and leaves that slot empty.
Base tests and inflector initialization run outside that exception handler.
Blood constructs a reusable [pattern-en library](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/blood/pattern-en/README.md) instance with compiled noun rules and an indexed verb dictionary.
A bad embedded rule fails initialization.
The native library provides inflection without a parser, corpora or Python runtime.
The [shared policy tables](runtime.md#generated-inputs) supply Chordgen exceptions separately from general English rules.
Python passes the original spelling to form functions while Blood passes lowercase except for nouns and adjectives.

### Verbs

Map `3sg`, `past`, `gerund` and `ppart` to library tenses `3sg`, `p`, `part` and `ppart`.
Generic past gives `be` the slots `is`, `were`, `being`, whereas the library's third-person singular past gives `was`.
The native inverse index chooses the last lexicon row for ambiguous forms.
Unknown verbs use spelling rules to recover a lemma and generate missing affirmative forms, including final e deletion, consonant plus y changes and short-vowel consonant doubling.
For example, unseen `florp` gives `florps`, `florped`, `florping` and the library recovers `florp` from `florping`.
The native API returns no value for an unsupported tense.
Identity suppression leaves `hurt` with `hurts`, blank, `hurting`.

After the base test, an override supplies the requested form directly.
For example, the library gives `payed` and the Chordgen row gives `pays`, `paid`, `paying`.

| Word | 3sg | past | gerund | ppart |
| --- | --- | --- | --- | --- |
| pay | pays | paid | paying | paid |
| feed | feeds | fed | feeding | fed |
| escape | escapes | escaped | escaping | escaped |
| bear | bears | bore | bearing | born |
| lay | lays | laid | laying | laid |
| wear | wears | wore | wearing | worn |
| left | leaves | left | leaving | left |

Suppress all four forms for `ca`, `wo`, `ai`, `wanna`, `gotta`, `gonna` and `born`.

### Nouns and adjectives

The native noun library applies the first matching ordered rule with classical plurals enabled, including `matrix` to `matrices` and `stepbrother` to `stepbrethren`.
It handles possessives and compounds such as `child's` to `children's` and `mother-in-law` to `mothers-in-law`.
Chordgen suppresses plural generation for listed words such as `music`, `advice` and `gonna` and any spelling ending in `thing`, `one`, `body` or `where`.
Plural generation checks singularization again on the original spelling and suppresses doubled final s.
A noun such as `series` with an identical plural leaves the slot blank.

Adjective grading uses irregular forms, vowel groups and spelling endings, producing `better/best`, `happier/happiest` and `nicer/nicest` for `good`, `happy` and `nice`.
Chordgen uses `more` and `most` plus the original spelling for listed adjectives such as `important` and `free`.
For words longer than five characters it also replaces a simple appended `er` or `est` with the corresponding phrase.
Thus the library's `properer` becomes `more proper`.

## Observed limitations

Python custom chords check collisions and save the typed letters before key replacement, while suggested chords use the mapped letters for both.
For example, mapping `q` to `k` lets a typed `qa` for `quartz` pass a collision check against `ka` even though both score as `ka` on a layout accepting those keys.
Generation reads hand-edited category strings without checking them against the add menu.
In Python a category such as `overwrite` can resolve to a settings attribute without an `enabled` field and fail even before pinned slots are restored.
The native generator skips ordinary categories lacking a configured forms list.
The [cross-CLI fixture](https://github.com/dlip/chordgen/blob/7dc193d09bddf1f7d2f30aab2eca5c1b5e4004d8/tests/test_blood.py) compares selected families and reordered slots on both keyboard types.
It does not establish identical results for all spellings, casing or unseen words.
