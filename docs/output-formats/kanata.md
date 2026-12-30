# Kanata

Output for [Kanata](https://github.com/jtroo/kanata), a software
keyboard remapper. Be aware that many keyboards, especially laptop
ones, do not support having many keys held at the same time. You can
check what combinations work for yours
[here](https://www.mechanical-keyboard.org/key-rollover-test/).

## Source keys

On built-in standard QWERTY, leaving `output.kanata.key_mapping` empty
or omitting it maps lowercase `a` through `z` to matching Kanata
`defsrc` keys. Chordgen assumes those keys match your installation.
It leaves the map empty in `config.yaml` so switching layouts clears
the assumption.

For other layouts (including custom QWERTY), punctuation or different
source keys, map **every key in the selected chords** exactly as stored.
A nonempty map replaces the letter defaults. For example, if the only
chord is `ct`, this binds it to `x` and `y` without changing the trigger,
alt modifiers or text typed by the macro.

```yaml
output:
  kanata:
    key_mapping: {c: x, t: y}
```

Run `chordgen check` before exporting. A missing key blocks Kanata with
`export.kanata.translation`. Both commands use the first `limit` assigned
rows (all by default). If translation fails, `chordgen output` leaves
the Kanata file untouched, keeps earlier outputs and skips later formats.

## Installation

1. Copy the generated `~/.config/chordgen/kanata_chords.kbd` to your
   keymap directory.
2. Add to your keymap:

   ```lisp
   (defcfg concurrent-tap-hold yes)
   (include kanata_chords.kbd)
   ```

3. Run `sudo kanata -c <keymap.kbd>`.
