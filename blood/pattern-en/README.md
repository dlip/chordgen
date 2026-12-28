# pattern-en

A Blood port of the six English inflection functions that Chordgen uses
from PatternLite 3.6. The library has no dependency on Chordgen, Python,
NLTK, or external data files. It uses Blood's `regex` package.

## Using the library

Add `pattern-en` to your Blood workspace and declare
`Dep { name: "pattern-en" }` in the consuming package. The namespace is
`pattern.en`. Create one `English` instance and reuse it across words.
Initialization indexes the verb dictionary and compiles the noun rules.
A bad embedded regex raises `pattern.en.InvalidRule`.

```blood
test "English forms" {
    let en = pattern.en.English.new()?
    assert en.pluralize("stepbrother") == "stepbrethren"
    assert en.singularize("mothers-in-law") == "mother-in-law"
    assert en.lemma("ran") == "run"
    assert en.conjugate("run", "ppart") == .Some("run")
    assert pattern.en.comparative("happy") == "happier"
    assert pattern.en.superlative("good") == "best"
}
```

`conjugate` returns `.None` for an unsupported tense or unavailable form.
Use `3sg` for third-person singular, `p` for the generic past, `part` for
the present participle, and `ppart` for the past participle. The generic
past of `be` is `were` in PatternLite. Use `3sgp` for `was`.
See [verbs.blood](src/verbs.blood) for other short names and Penn tags.

## Scope and data

- [Noun rules](src/rules.blood) run in PatternLite order, with classical
  plurals enabled. [Noun handling](src/nouns.blood) also covers possessives,
  compounds, uncountable words, and irregular suffixes.
- The [verb dictionary](src/lexicon.blood) embeds PatternLite's
  `pattern/text/en/en-verbs.txt`. Its row order matters for ambiguous forms.
  Unknown verbs use spelling rules for lemma recovery and conjugation.
- [Adjective grading](src/adjectives.blood) uses vowel groups, suffixes,
  and irregular forms.

The API targets the default noun and verb behavior used by Chordgen. It
omits Python-specific keyword options, sentence parsing, part-of-speech
tagging, sentiment analysis, and WordNet. Chordgen applies its own
overrides separately. For example, this package returns `payed` for
`conjugate("pay", "p")`, and Chordgen substitutes `paid`.

Run `blood test --release` from the workspace root to test both packages.
Keep [NOTICE](NOTICE) with redistributed copies.
