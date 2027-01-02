# setup

Creates `~/.config/chordgen/config.yaml` and downloads a
frequency-ranked `chords.csv` from SUBTLEX. After `setup`, `chords.csv`
is yours to edit by hand.

### Flags

| Flag              | Default      | Purpose                                                            |
| ----------------- | ------------ | ------------------------------------------------------------------ |
| `--source`        | `subtlex-us` | Vocabulary source. Also: `subtlex-uk`.                             |
| `--size`          | `2000`       | Number of words to keep.                                           |
| `--min-frequency` | `3.0`        | Drop words below this Zipf score (3.0 ≈ 1 occurrence per million). |
| `--force`         | off          | Overwrite an existing `chords.csv`.                                |

### Standalone setup

Run `chordgen-blood setup` to create the default config and seed the CSV.
It accepts the flags above and works without Python. To start with 500
British English words, run `chordgen-blood setup --source subtlex-uk --size 500`.
Run `chordgen-blood gen` separately to assign chords.

The standalone CLI creates `~/.config/chordgen/config.yaml` if missing.
Use `-c PATH` to select an existing config. Setup reads `gen.file` and leaves
existing configuration and practice progress untouched. If the CSV already
exists, setup skips the download and keeps the file. **Back up hand edits
before using `--force`**, which replaces the entire CSV after a successful build.

On the first run, setup downloads the selected ZIP over HTTPS. For offline
use, put `subtlex-us.zip` or `subtlex-uk.zip` in `~/.config/chordgen/cache/`.
Both CLIs reuse these files, even with `--force`. If an archive is corrupt,
remove the file named in the error and retry with network access.

The native downloader uses the system trust store and requires TLS 1.3.
Blood 0.0.25 marks its TLS implementation as pre-alpha and unaudited.
You can populate the cache using Python setup before running standalone setup.

The native CLI buffers downloads up to 128 MiB in memory. It validates the
archive and source data before saving the ZIP through a private temporary
file in the cache directory.

Use a finite value for `--min-frequency`. The native reader skips rows with
missing or unparseable text scores. A nonfinite score such as `NaN` or
`Infinity` stops setup before it can replace the dictionary.
