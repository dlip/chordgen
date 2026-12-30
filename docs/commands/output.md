# output

Outputs all the formats listed under `output.formats` in `config.yaml`. See
the [Output formats](../output-formats/qmk.md) section for per-format setup.

Run `chordgen output` or `chordgen-blood output` after saving your dictionary.
The [standalone executable](gen.md#standalone-blood-cli) reads the same YAML
and CSV without requiring Python, progress data or firmware tools. For a
different profile, run `chordgen-blood -c profiles/a.yaml output`. Relative
paths start in your current directory. Create destination directories first.

For example, `output: {formats: [kanata, training]}` writes Kanata first,
then a training file containing complete groups of ten words. Use
`formats: []` to disable all writers. A duplicate chord such as `ct` and
`tc` stops the command before any file changes. A later error leaves earlier
files in place. ZMK writes macros before chords.

On standard QWERTY, Kanata uses matching lowercase letters by default.
If you set `output.kanata.key_mapping`, include every selected chord key.
A missing key stops export before the Kanata file changes. The standalone
command reports errors on stderr, exits with status 1 and leaves the config,
dictionary and progress untouched.

Each format writes one or more files into `~/.config/chordgen/`:

| Format         | Files                                |
| -------------- | ------------------------------------ |
| `qmk`          | `qmk_chords.def`                     |
| `zmk`          | `zmk_chords.dtsi`, `zmk_macros.dtsi` |
| `kanata`       | `kanata_chords.kbd`                  |
| `charachorder` | `charachorder_chords.json`           |
| `training`     | `training.txt`                       |
