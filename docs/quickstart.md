# Quickstart

The built-in standard QWERTY layout works with all five default output
formats without configuration edits. For another layout, configure
[Kanata source keys](output-formats/kanata.md#source-keys) or remove
`kanata` from `output.formats` if you don't use it.

```sh
pip install chordgen
chordgen setup     # downloads SUBTLEX-US, writes ~/.config/chordgen/{config.yaml, chords.csv}
chordgen gen       # picks an optimal chord per word and fills in alts
chordgen check     # inspect the dictionary and enabled exports
chordgen output    # write files for the enabled formats
chordgen learn     # interactive TUI to drill chords with spaced repetition
chordgen drill     # speed-drill TUI for chords you have already learned
```

Edit `~/.config/chordgen/chords.csv` (remove words you don't want, pin
chords by hand, etc.) and re-run `gen` whenever you want to refresh.

See [Installation](#installation) below for non-pip workflows, and the
[Commands](commands/setup.md) section for full flags / behaviour.

## Installation

- Install [Python 3.11+](https://www.python.org/downloads/)
- Run `pip install chordgen` or `pip install -U chordgen` to upgrade
