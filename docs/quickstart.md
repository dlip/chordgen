# Quickstart

!!! warning "Known issue with the default export"
    The default Kanata key map is empty, so `chordgen output` can stop
    before writing the training file. Until this [export bug](design/exports.md#default-quickstart)
    is fixed, edit `~/.config/chordgen/config.yaml` after setup.
    Remove `kanata` from `output.formats` if you don't use it, or supply
    `output.kanata.key_mapping` for every chord key if you do.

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
