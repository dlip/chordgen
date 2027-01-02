"""Compare the standalone CLI to Python for the same inputs and debug CSV."""

import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import yaml

from chordgen import gen
from chordgen.config import GenOptions


@pytest.fixture(scope="module")
def standalone(tmp_path_factory):
    if not shutil.which("blood"):
        pytest.skip("Blood toolchain unavailable")
    binary = tmp_path_factory.mktemp("bin") / "chordgen-blood"
    subprocess.run(
        ["blood", "build", "--release", "-o", binary],
        cwd=Path(__file__).parents[1] / "blood",
        check=True,
    )
    return binary


def run_native(binary, home, *args, answer="", check=True):
    return subprocess.run(
        [binary, *args],
        cwd=home,
        env={"HOME": str(home), "PATH": ""},
        input=answer,
        capture_output=True,
        text=True,
        check=check,
    )


def test_embedded_config_matches_fresh_defaults(tmp_path):
    import sys

    tables = (Path(__file__).parents[1] / "blood/src/tables.blood").read_text()
    raw = tables.split('fn config_defaults_data() -> str { r##"', 1)[1].split('"##', 1)[0]
    fresh = subprocess.check_output(
        [sys.executable, "-c", "from chordgen.config import Config; print(Config().model_dump_json())"],
        env={**os.environ, "HOME": str(tmp_path)},
        text=True,
    )
    assert json.loads(raw) == json.loads(fresh)
    assert json.loads(raw)["gen"]["file"] == "~/.config/chordgen/chords.csv"


@pytest.mark.parametrize("args", [[], ["-h"], ["--help"], ["gen", "-h"], ["--help", "gen"]])
def test_native_help_without_home(standalone, tmp_path, args):
    result = subprocess.run(
        [standalone, *args], cwd=tmp_path, env={"PATH": ""}, capture_output=True, text=True, check=True
    )
    assert "gen" in result.stdout and "Generate chords" in result.stdout
    assert "--config" in result.stdout and "config.yaml" in result.stdout
    if "gen" in args:
        for part in ["--dry-run", "--preserve-learned", "--yes", "-y", "chords.csv", "progress.json"]:
            assert part in result.stdout
    assert not result.stderr and not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "args",
    [
        ["schema"], ["gen", "gen"], ["gen", "--force"], ["gen", "--config"],
        ["gen", "-c", "--dry-run"], ["gen", "-c", ""], ["gen", "--", "--help"], ["gen", "--", "-y"],
        ["--limit", "gen"], ["-y"], ["gen", "word"],
        ["setup", "--min-frequency", "NaN"], ["setup", "--min-frequency", "inf"],
        ["setup", "--size"], ["setup", "--min-frequency", "bad"], ["setup", "--source", "--force"],
        ["gen", "--size", "1"], ["setup", "--limit", "2"], ["setup", "--dry-run"],
    ],
)
def test_native_arguments_fail_before_home(standalone, tmp_path, args):
    result = subprocess.run(
        [standalone, *args], cwd=tmp_path, env={"PATH": ""}, capture_output=True, text=True
    )
    assert result.returncode == 1 and result.stderr and "HOME" not in result.stderr
    assert not result.stdout and not list(tmp_path.iterdir())


def test_native_empty_document(standalone, tmp_path):
    config = tmp_path / "-profile.yaml"
    config.write_text("---\n")
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    dictionary = folder / "chords.csv"
    dictionary.write_text("word,chord\nhello,\n")
    run_native(standalone, tmp_path, "gen", "-c", "./-profile.yaml", "--dry-run")
    assert dictionary.read_text() == "word,chord\nhello,\n"
    assert config.read_text() == "---\n"


def test_native_paths_and_order(standalone, tmp_path):
    dictionary, progress = prepare_write(tmp_path)
    work = tmp_path / "work"
    profile = work / "profiles/a.yaml"
    profile.parent.mkdir(parents=True)
    profile.write_text("# personal\ngen: {file: words.csv}\nlearn: []\noutput: false\n")
    dictionary = dictionary.rename(work / "words.csv")
    before = dictionary.read_bytes(), progress.read_bytes(), profile.read_bytes()

    def invoke(*args):
        subprocess.run(
            [standalone, *args], cwd=work, env={"HOME": str(tmp_path), "PATH": ""}, check=True
        )

    invoke("-c", "profiles/a.yaml", "-y", "gen", "--preserve-learned", "--dry-run")
    assert (dictionary.read_bytes(), progress.read_bytes(), profile.read_bytes()) == before
    invoke("gen", "--config", "~/work/profiles/a.yaml", "--yes", "--")
    assert "hello,h,false" in dictionary.read_text()
    assert json.loads(progress.read_text())["words"] == {}
    assert profile.read_bytes() == before[2]


def assert_generation_parity(standalone, tmp_path, monkeypatch, options):
    monkeypatch.setattr(gen, "ProcessPoolExecutor", ThreadPoolExecutor)
    path = options.file
    config = options.model_dump(mode="json", exclude_unset=True)
    (tmp_path / "settings.yaml").write_text(yaml.safe_dump({"gen": config}))
    original = path.read_bytes()
    expected = gen.generate(options)
    gen.write_chords(options, expected.chords)
    reference = path.read_bytes()
    path.write_bytes(original)
    run_native(standalone, tmp_path, "-c", "settings.yaml", "gen", "--dry-run")
    assert path.read_bytes() == original
    run_native(standalone, tmp_path, "-c", "settings.yaml", "gen")
    assert path.read_bytes() == reference


@pytest.mark.parametrize("kind", ["standard", "directional"])
@pytest.mark.parametrize("minimum,tiers", [(0, []), (2, [3, 10, 500])])
def test_assignment_parity(standalone, tmp_path, monkeypatch, kind, minimum, tiers):
    options = GenOptions(
        file=tmp_path / "chords.csv",
        debug=True,
        min_chord_length=minimum,
        key_replacement={"'": "x", "q": "k"},
        keyboard={"type": kind},
        assignment={"priority_tiers": tiers, "frequency_exponent": 1.5},
    )
    # Include a cycle, an impossible owner, a pinned alias and a duplicate.
    alts = {"#bad": "recover", "apple": "apply", "apply": "apple", "two": "three"}
    words = [
        "two",
        "three",
        "hello",
        "world",
        "words",
        "word",
        "letter",
        "letters",
        "better",
        "best",
        "quiet",
        "quite",
        "'s",
        "apple",
        "apply",
        "HELLO",
        "#bad",
        "recover",
        "aaaa",
        "other",
        "order",
        "weather",
        "o'clock",
    ]
    rows = [
        {
            "word": word,
            "frequency": str(8 / (i + 1)),
            "category": "contraction" if word == "'s" else "",
            "chord": "ow" if i == 0 else "",
            "pinned": "true" if i == 0 else "",
            "alt1": alts.get(word, ""),
        }
        for i, word in enumerate(words)
    ]
    gen.write_chords(options, rows)
    assert_generation_parity(standalone, tmp_path, monkeypatch, options)


@pytest.mark.parametrize("kind", ["standard", "directional"])
def test_standalone_without_python(standalone, tmp_path, kind, monkeypatch):
    path = tmp_path / "dictionary.csv"
    path.write_text(
        "word,chord,pinned,category,frequency,alt1,alt2,alt3,extra\n"
        'the,t,true,,9,,,,"a,b"\n'
        "ho,h,false,,4,how,,,ignored\n"
        "run,,false,verb,6.77,,,,\n"
        "ran,,false,verb,3,,,,\n"
        "child,,false,noun,4,,,,\n"
        "children,,false,noun,4,,,,\n"
        "apple,,false,noun,3.99,,,,\n"
        "happy,,false,adjective,3,,,,\n"
        "two,,false,number,3,,,,\n"
        "'s,,false,contraction,4,,,,\n"
        "he,,false,pronoun,4,,,,\n"
        "this,,false,demonstrative,5,,,,\n"
        "these,,false,,4,,,,covered\n"
        "that,,false,,3,,,,other\n"
        "will,,false,modal,4,,,,\n"
        "quiet,,false,,invalid,,,,\n"
        "quite,,false,,2,,,,\n"
        "aaaa,,false,,2,,,,\n"
    )
    config = {
        "file": str(path),
        "keyboard": {"type": kind},
        "min_word_length": 2,
        "min_chord_length": 2,
        "key_replacement": {"'": "x", "q": "k"},
        "debug": True,
        "alts": {"verb": {"forms": ["ppart", "gerund", "3sg"]}, "overwrite": True},
        "assignment": {"priority_tiers": [4], "frequency_exponent": 1.5},
    }
    assert_generation_parity(standalone, tmp_path, monkeypatch, GenOptions(**config))


@pytest.mark.parametrize(
    "base,alt,slot,state",
    [
        ("hello", "hellos", 1, 2),
        ("Hello", "hellos", 0, 2),
        ("hello", "Hellos", 1, 2),
        ("hello", "hellos", 1, "2"),
    ],
)
def test_standalone_learned_mapping(standalone, tmp_path, base, alt, slot, state):
    from chordgen.chord import PracticeMapping
    from chordgen.keyboards.standard import LAYOUTS

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text("gen:\n  alts: {overwrite: true}\n")
    path = folder / "chords.csv"
    path.write_text(
        f"word,chord,pinned,category,frequency,alt1,alt2,alt3\n{base},hl,false,,6,{alt},,\n"
    )
    word = alt if slot else base
    fingerprint = PracticeMapping(word, base, "hl", slot).fingerprint(
        "standard", [list(r) for r in LAYOUTS["qwerty"]]
    )
    progress = folder / "progress.json"
    progress.write_text(
        json.dumps(
            {
                "version": 4,
                "words": {word: {"mapping": fingerprint, "card": {"state": state}}},
                "speed_samples": [20],
            }
        )
    )
    original = path.read_bytes(), progress.read_bytes()
    preview = run_native(standalone, tmp_path, "gen", "--dry-run")
    assert f"Learned mappings changing: {word}" in preview.stdout
    run_native(standalone, tmp_path, "gen", "--preserve-learned")
    assert (path.read_bytes(), progress.read_bytes()) == original
    declined = run_native(standalone, tmp_path, "gen", answer="n\n", check=False)
    assert declined.returncode != 0
    assert (path.read_bytes(), progress.read_bytes()) == original
    run_native(standalone, tmp_path, "gen", "-y")
    assert alt not in path.read_text()
    updated = json.loads(progress.read_text())
    assert updated["words"] == {}
    assert updated["speed_samples"] == []


@pytest.mark.parametrize(
    "settings,progress",
    [
        ("file: [alternate.csv]", '{"version": 4}'),
        ("file: {path: alternate.csv}", '{"version": 4}'),
        ("file: null", '{"version": 4}'),
        ("keyboard: qwerty", '{"version": 4}'),
        ("keyboard: {standard: {layout: standard}}", '{"version": 4}'),
        ("alts: {verb: false}", '{"version": 4}'),
        ("ignore_words: {}", '{"version": 4}'),
        ("assignment: {priority_tiers: [10, 5]}", '{"version": 4}'),
        ("alts: {verb: {forms: [typo]}}", '{"version": 4}'),
        ("debug: true", '{"version": 4, "words": {"walk": {"card": {"state": "bad"}}}}'),
        ("debug: true", '{"version": 999}'),
        ("debug: true", "{"),
    ],
)
def test_standalone_rejects_invalid_input_without_writing(standalone, tmp_path, settings, progress):
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text(f"gen:\n  {settings}\n")
    dictionary = folder / "chords.csv"
    dictionary.write_text(
        "word,chord,pinned,category,frequency,alt1,alt2,alt3\nwalk,,false,verb,6,,,\n"
    )
    cards = folder / "progress.json"
    cards.write_text(progress)
    before = dictionary.read_bytes(), cards.read_bytes()
    result = run_native(standalone, tmp_path, "gen", "-y", check=False)
    assert result.returncode != 0
    assert result.stderr
    assert (dictionary.read_bytes(), cards.read_bytes()) == before


def prepare_write(tmp_path):
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    dictionary = tmp_path / "dictionary.csv"
    dictionary.write_text(
        "word,chord,pinned,category,frequency,alt1,alt2,alt3\nhello,hl,false,,6,,,\n"
    )
    progress = folder / "progress.json"
    progress.write_text('{"version":4,"words":{"hello":{"card":{"state":1}}}}')
    (folder / "config.yaml").write_text("gen:\n  file: ~/dictionary.csv\n")
    return dictionary, progress


def test_standalone_failed_progress_write_keeps_dictionary(standalone, tmp_path):
    dictionary, progress = prepare_write(tmp_path)
    original = dictionary.read_bytes(), progress.read_bytes()
    folder = progress.parent
    folder.chmod(0o555)
    try:
        if os.access(folder, os.W_OK):
            pytest.skip("Current user bypasses directory permissions")
        result = run_native(standalone, tmp_path, "gen", "-y", check=False)
        assert result.returncode != 0
        assert (dictionary.read_bytes(), progress.read_bytes()) == original
        assert not list(tmp_path.rglob("*.blood-tmp-*"))
    finally:
        folder.chmod(0o755)


def test_standalone_preserves_links_and_permissions(standalone, tmp_path):
    dictionary, progress = prepare_write(tmp_path)
    target = dictionary.rename(tmp_path / "real.csv")
    dictionary.symlink_to(target.name)
    cards = progress.rename(tmp_path / "real.json")
    progress.symlink_to(cards)
    target.chmod(0o600)
    cards.chmod(0o640)
    run_native(standalone, tmp_path, "gen", "-y")
    assert dictionary.is_symlink() and progress.is_symlink()
    assert "hello,h,false" in target.read_text()
    assert json.loads(cards.read_text())["words"] == {}
    assert target.stat().st_mode & 0o777 == 0o600
    assert cards.stat().st_mode & 0o777 == 0o640
    assert not list(tmp_path.rglob("*.blood-tmp-*"))


@pytest.fixture(params=["python", "blood"])
def protected_gen(request, tmp_path, monkeypatch):
    from typer.testing import CliRunner
    from chordgen import cli, srs

    folder = tmp_path / ".config" / "chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    csv = folder / "chords.csv"
    progress = folder / "progress.json"
    config.write_text(f"# keep comment\ngen:\n  file: {csv}\n")
    monkeypatch.setattr(srs, "PROGRESS_FILE", progress)
    monkeypatch.setattr(gen, "ProcessPoolExecutor", ThreadPoolExecutor)

    def run(*flags):
        args = ["-c", str(config), "gen", "--preserve-learned", *flags]
        if request.param == "python":
            result = CliRunner().invoke(cli.app, args)
            return result.exit_code, result.stdout, result.stderr
        result = run_native(request.getfixturevalue("standalone"), tmp_path, *args, check=False)
        return result.returncode, result.stdout, result.stderr

    return run, 2 if request.param == "python" else 1, config, csv, progress


def review():
    from fsrs import Card, State

    return {"card": Card(state=State.Review).to_dict(), "reps": 9, "lapses": 1,
            "recall_seconds": [0.7]}


HEADER = "word,chord,pinned,category,frequency,alt1,alt2,alt3\n"


@pytest.mark.parametrize("flags", [(), ("--dry-run",), ("--yes",), ("-y",)])
def test_protection_reports_all_winners_without_writes(protected_gen, flags):
    run, error, config, csv, progress = protected_gen
    csv.write_text(HEADER + "ha,,false,,1,,,\n's,s,true,contraction,1,cats,,\n"
                   "dog,,false,,5,Cats,,zoo\nCat,ct,false,,4,cats,Zoo,\n")
    progress.write_text(json.dumps({
        "version": 3, "speed_samples": [50], "recall_speed_samples": [35],
        "daily": {"date": "2026-01-02", "review_count": 3, "new_count": 2},
        "words": {"cats": review(), "Zoo": review(), "Cat": dict(review(), mapping="stale")},
    }))
    original = {p: p.read_bytes() for p in (config, csv, progress)}
    code, out, err = run(*flags)
    assert code == error, err
    assert "Replace these" not in out and "Dry run" not in out and "Writing" not in out
    assert err.count("Cannot preserve learned mapping") == 2
    assert err.index("'Zoo'") < err.index("'cats'")
    for message in ("record 4  Cat  ct  alt2", "record 3  dog  d  alt3  'zoo'",
                    "record 4  Cat  ct  alt1", "record 3  dog  d  alt1  'Cats'",
                    "No files changed", "Resolve the conflicting entries"):
        assert message in err
    assert {p: p.read_bytes() for p in config.parent.iterdir()} == original


@pytest.mark.parametrize("rows,word,proposed", [
    ("dog,,false,,5,cats,,\ncat,ct,false,,4,cats,,\n", "cats", "record 1  dog  d  alt1"),
    ("dog,,false,,5,cats,,\ncat,ct,false,,4,\u00a0cats\u2003,,\n", "cats", "record 1  dog  d  alt1"),
    ("cat,,false,noun,5,,,\nkitty,kt,false,,4,cats,,\n", "cats", "record 1  cat  c  alt1"),
    ("ran,rn,false,verb,4,running,,\nrunning,,false,,5,,,\n", "running", "record 2  running  r  primary"),
])
def test_protection_rejects_new_owner(protected_gen, rows, word, proposed):
    run, error, config, csv, progress = protected_gen
    csv.write_text(HEADER + rows)
    progress.write_text(json.dumps({"version": 4, "words": {word: review()}}))
    original = [p.read_bytes() for p in (config, csv, progress)]
    code, _, err = run("--yes")
    assert code == error, err
    assert proposed in err
    assert [p.read_bytes() for p in (config, csv, progress)] == original


def test_protection_allows_later_duplicate(protected_gen):
    run, _, _, csv, progress = protected_gen
    csv.write_text(HEADER + "cat,ct,false,,4,cats,,\ndog,,false,,5,cats,,\n")
    from chordgen.chord import PracticeMapping

    rows = ["_qwertyuiop_", "_asdfghjkl;_", "_zxcvbnm,./_", "____"]
    card = review()
    card["mapping"] = PracticeMapping("cats", "cat", "tc", 1).fingerprint(
        "standard", [list(row) for row in rows]
    )
    progress.write_text(json.dumps({"version": 4, "words": {"cats": card}}))
    code, _, err = run()
    assert code == 0, err
    assert csv.read_text() == HEADER + "cat,ct,false,,4,cats,,\ndog,d,false,,5,cats,,\n"
    saved = json.loads(progress.read_text())["words"]["cats"]
    assert saved == card


def test_protection_excludes_non_review_and_stale_forms(protected_gen):
    run, _, _, csv, progress = protected_gen
    csv.write_text(HEADER + "dog,,false,,5,cats,kits,pets\ncat,ct,true,,4,cats,kits,pets\n")
    learning, relearning = review(), review()
    learning["card"]["state"] = 1
    relearning["card"]["state"] = 3
    words = {"cats": learning, "kits": relearning, "pets": dict(review(), mapping="stale"),
             "absent": review()}
    progress.write_text(json.dumps({"version": 4, "words": words, "speed_samples": [50],
                                    "recall_speed_samples": [35]}))
    code, _, err = run()
    assert code == 0, err
    assert "dog,d,false" in csv.read_text()
    saved = json.loads(progress.read_text())
    assert saved["words"] == {"absent": words["absent"]}
    assert saved["speed_samples"] == saved["recall_speed_samples"] == []


@pytest.mark.parametrize("version", [2, 3, 4])
@pytest.mark.parametrize("layout", ["qwerty", "custom", "directional"])
def test_native_difficult_matches_python(standalone, tmp_path, version, layout):
    from fsrs import Card
    from chordgen.analysis import analyze_difficulty, format_difficulty
    from chordgen.chord import CSV_FIELDS, build_repertoire, mapping_fingerprints
    from chordgen.config import Config
    from chordgen.keyboard_view import resolve_keyboard_layout

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = tmp_path / "profile.yaml"
    keyboard = {"type": "directional"} if layout == "directional" else {}
    if layout == "custom":
        keyboard["standard"] = {"layout": "custom", "custom_layout": ["ct"]}
    raw = {"gen": {"file": str(tmp_path / "words.csv"), "keyboard": keyboard}}
    config.write_text(yaml.safe_dump({**raw, "train": {"leech_threshold": 0}}))
    cfg = Config.model_validate(raw)
    kind, keys = resolve_keyboard_layout(cfg)
    rows = [
        dict(zip(CSV_FIELDS, values.split(","))) for values in (
            "Cat,tc,,noun,4,\u00a0cats\u2003,old,legacy",
            "I,i,,,5,,,",
            "é,e,,,2,,,",
        )
    ]
    cfg.gen.file.write_text(",".join(CSV_FIELDS) + "\n" + "".join(",".join(row.values()) + "\n" for row in rows))
    hashes = mapping_fingerprints(build_repertoire(rows), kind, keys)
    card = Card().to_dict()
    words = {
        name: {"card": card, "mapping": fingerprint, "lapses": 8, "reps": 10,
               "recall_seconds": [True, 0, -1, "5", None, 1, 2, 3, 4]}
        for name, fingerprint in hashes.items()
    }
    words["cats"]["recall_seconds"] = [1, 2]
    if version == 2:
        words["cats"]["recall_seconds"].extend([float("nan"), float("inf"), -float("inf")])
    words["cats"]["card"] = {**card, "state": 2.0, "due": "2024-01-01T12:00+00:00"}
    words["Cat"]["card"] = {**card, "due": "20240101T120000Z", "last_review": "20231231"}
    words["I"]["card"] = {**card, "due": "2024-W01-1", "last_review": "2024-01-02T12:00:00,123Z"}
    words["é"]["card"] = {**card, "due": "2024-01-02T00:00:00+01:30:30"}
    words["old"].update(mapping="stale", lapses=99)
    del words["legacy"]["mapping"]
    words["cat"] = words["Cat"]
    progress = {"version": version, "words": words}
    path = folder / "progress.json"
    path.write_text(json.dumps(progress))
    expected = analyze_difficulty(rows, progress, keyboard_kind=kind, keyboard_layout=keys, leech_threshold=0)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result = run_native(standalone, tmp_path, "difficult", "--config", config, "--limit", "2")
    assert "[config.legacy]" in result.stdout
    assert "[leech]" not in result.stdout
    def evidence_lines(report):
        prefixes = ("Progress:", "  ", "Most lapses", "Longest unassisted", "Current forms")
        return [line for line in report.splitlines() if line.startswith(prefixes)]

    assert evidence_lines(result.stdout) == evidence_lines(format_difficulty(expected, 2))
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    checked = run_native(standalone, tmp_path, "-c", config, "check", check=False)
    assert "[config.legacy]" in checked.stdout
    if layout == "custom":
        assert "[layout.shape]" in checked.stdout and "comparison unavailable" in checked.stdout
    else:
        assert "Progress: 4 matching, 1 unknown identity, 1 changed, 1 unavailable" in checked.stdout
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    words.update(removed=None, bad={"card": {"state": 2}}, broken={**words["Cat"], "reps": False},
                 date={"card": {**card, "due": "2023-02-29"}}, avg={**words["Cat"], "wpm_ewma": "bad"})
    path.write_text(json.dumps(progress))
    original = path.read_bytes()
    threshold = {2: "010", 3: "8.0", 4: "8"}[version]
    config.write_text(yaml.safe_dump(raw) + f"learn: {{leech_threshold: {threshold}}}\n")
    result = run_native(standalone, tmp_path, "-c", config, "difficult", check=False)
    assert result.returncode == 1
    assert "4 current, 1 unknown identity, 1 changed, 1 unavailable, 5 invalid" in result.stdout
    assert "'cats': 'tc1'; base 'Cat', alt1; 8 lapses, 10 reviews [leech]; median recall 1.50s (n=2)" in result.stdout
    for key in ["removed", "bad", "broken", "date", "avg"]:
        assert repr(key) in result.stdout
    assert path.read_bytes() == original


def test_native_difficult_input_boundaries(standalone, tmp_path):
    for flags in [[], ["0"], ["-1"], ["1.5"], ["18446744073709551616"]]:
        result = run_native(standalone, tmp_path, "difficult", "--limit", *flags, check=False)
        assert result.returncode == 1 and "--limit" in result.stderr
    assert "--limit" in run_native(standalone, tmp_path, "difficult", "--help").stdout
    assert not list(tmp_path.iterdir())
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    config.write_text("gen: {file: absent/words.csv}")
    assert run_native(standalone, tmp_path, "difficult", check=False).returncode == 1
    assert not (tmp_path / "absent").exists()
    config.write_text("{}")
    csv = folder / "chords.csv"
    header = "word,chord,category,frequency,alt1,alt2,alt3,extra\n"
    for invalid in ["word,chord\n", header + "a,b,,,,,\n", header + "bad word,b,,,,,,\n",
                    header + '""\n', header + "bad\u00a0word,b,,,,,,\n", header + "bad\u2003word,c,,,,,,\n",
                    header.replace("extra", "word"), header.replace("extra", " "), header.replace("extra", "\u2003")]:
        csv.write_text(invalid)
        assert run_native(standalone, tmp_path, "difficult", check=False).returncode == 1
    csv.write_text(header + "\n")
    out = run_native(standalone, tmp_path, "difficult").stdout
    assert "[csv.legacy-pins]" in out and "[progress.absent]" in out
    assert "Most lapses: 0 forms" in out and "Not enough unassisted" in out
    path = folder / "progress.json"
    assert not path.exists()
    for payload in ["{", "[]", '{"version":1}', '{"version":4,"daily":{}}',
                    '{"version":4,"words":[]}', '{"version":3,"speed_samples":1}']:
        path.write_text(payload)
        result = run_native(standalone, tmp_path, "difficult", check=False)
        assert result.returncode == 1 and "Most lapses" not in result.stdout
        assert path.read_text() == payload


@pytest.mark.parametrize(("primary", "alt"), [("ΟΣ", "ος"), ("İ", "i\u0307")])
def test_native_history_superseded_unicode_alt(standalone, tmp_path, primary, alt):
    from chordgen.chord import PracticeMapping
    from chordgen.keyboards.standard import LAYOUTS

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text("{}")
    csv = folder / "chords.csv"
    csv.write_text(HEADER + f"dog,d,true,,3,{alt},,\n{primary},a,true,,3,,,\n")
    progress = folder / "progress.json"
    rows = [list(r) for r in LAYOUTS["qwerty"]]
    card = review()
    card["mapping"] = PracticeMapping(alt, "dog", "d", 1).fingerprint("standard", rows)
    progress.write_text(json.dumps({"version": 4, "words": {alt: card}}))
    original = csv.read_bytes(), progress.read_bytes()
    out = run_native(standalone, tmp_path, "difficult").stdout
    assert "0 current, 0 unknown identity, 0 changed, 1 unavailable" in out
    assert "Most lapses: 0 forms" in out
    run_native(standalone, tmp_path, "gen", "--preserve-learned", "--dry-run")
    assert (csv.read_bytes(), progress.read_bytes()) == original


def test_native_difficult_raw_settings(standalone, tmp_path, monkeypatch):
    from chordgen import srs
    from chordgen.check import read_inputs
    from chordgen.config import Config, save_config

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    csv = folder / "chords.csv"
    csv.write_text(HEADER + "cat,ct,true,,4,,,\n")
    monkeypatch.setattr(srs, "PROGRESS_FILE", folder / "progress.json")
    settings = Config.model_validate({"gen": {"file": str(csv), "ignore_words": ["08", "0078", "1e3"]}})
    save_config(settings, config)
    assert not read_inputs(config)[3].has_errors
    assert "Most lapses: 0 forms" in run_native(standalone, tmp_path, "difficult").stdout
    for text in [
        "gen: {debug: y}", "learn: {leech_threshold: 1_0}", "learn: {leech_threshold: 0x8}",
        "theme: 2024-01-01", "gen: {ignore_words: [on]}", 'learn: {leech_threshold: "8."}',
        "learn: {leech_threshold: 8.0}", "learn: {leech_threshold: 010}",
    ]:
        config.write_text(f"gen: {{file: {csv}}}\n{text}" if not text.startswith("gen:")
                          else text.replace("gen: {", f"gen: {{file: {csv}, "))
        _, _, _, diagnostics = read_inputs(config)
        result = run_native(standalone, tmp_path, "difficult", check=False)
        assert result.returncode == int(diagnostics.has_errors), text
        assert ("Most lapses:" in result.stdout) == (not diagnostics.has_errors), text
    config.write_text("defaults: &d {file: absent.csv}\ngen: {<<: *d}\n")
    result = run_native(standalone, tmp_path, "difficult", check=False)
    assert result.returncode == 1 and "Most lapses:" not in result.stdout


@pytest.mark.parametrize("separator", ["·", "·"])
def test_history_sigma_context_preserves_learned_alt(protected_gen, separator):
    from chordgen.chord import PracticeMapping
    from chordgen.keyboards.standard import LAYOUTS

    run, error, _, csv, progress = protected_gen
    rows = [list(r) for r in LAYOUTS["qwerty"]]
    primary = f"ΟΣ{separator}Α"
    alt = f"ος{separator}α"
    csv.write_text(HEADER + f"bird,bd,false,,5,{alt},,\n{primary},a,true,,4,,,\n")
    card = review()
    card["mapping"] = PracticeMapping(alt, "bird", "bd", 1).fingerprint("standard", rows)
    progress.write_text(json.dumps({"version": 4, "words": {alt: card}}))
    code, _, err = run("--yes")
    assert code == 0, err
    assert f"bird,bd,false,,5,{alt},," in csv.read_text()
    assert json.loads(progress.read_text())["words"][alt] == card

    # With a non-final sigma the new assignment really would steal the alt.
    alt = primary.lower()
    csv.write_text(HEADER + f"cat,,false,,3,{primary},,\ndog,d,false,,4,{alt},,\n")
    card["mapping"] = PracticeMapping(alt, "dog", "d", 1).fingerprint("standard", rows)
    progress.write_text(json.dumps({"version": 4, "words": {alt: card}}))
    before = csv.read_bytes(), progress.read_bytes()
    code, _, err = run("--yes")
    assert code == error and "Cannot preserve learned mapping" in err
    assert (csv.read_bytes(), progress.read_bytes()) == before


def output_fixture(home, output, rows, keyboard=None):
    folder = home / ".config/chordgen"
    folder.mkdir(parents=True, exist_ok=True)
    config = home / "profile.yaml"
    config.write_text(yaml.safe_dump({
        "gen": {"file": "words.csv", "keyboard": keyboard or {}},
        "output": output,
    }))
    dictionary = home / "words.csv"
    dictionary.write_text("word,chord,category,frequency,alt1,alt2,alt3\n" + rows)
    return folder


@pytest.mark.parametrize("count", [0, 9, 10, 11])
@pytest.mark.parametrize("custom", [False, True])
def test_native_exports_match_python(standalone, tmp_path, count, custom):
    from chordgen.chord import load_file
    from chordgen.config import Config

    rows = [
        "cAt,ct,noun,1,cats,,catlike",
        "'s,s,contraction,,,,",
        "o'clock,o,,2,,,",
        "ßeta,e,,,ÉCLAIR,who?,",
        "x←y,xy,,,,,",
        "Hi@Me,h,,,,,",
        'apple,a,,,"a\r\nb","b\rc",',
        "cat?,c,,,,,",
        "test,t,,,ᾀ,ƛ,ᾈ",
        "I,i,,,ΟΣ,ΟΣΑ,𝐀",
        "longer,l,,,,,",
    ]
    output = {}
    if custom:
        output = {
            "qmk": {"key_codes": {"C": "KC_CUSTOM"}, "shifted_chord_keys": []},
            "zmk": {"limit": -1, "chord_timeout": 55, "key_positions": [" ; . , $ ; "]},
            "kanata": {"limit": 1, "chord_keys": [], "key_mapping": {"c": "x", "t": "y"}},
        }
    csv = "skip,,,2,,,\n" + "".join(row + "\n" for row in rows[:count])
    folder = output_fixture(tmp_path, output, csv)
    (folder / "progress.json").write_text("unreadable progress")
    inputs = [tmp_path / "profile.yaml", tmp_path / "words.csv", folder / "progress.json"]
    before = [path.read_bytes() for path in inputs]
    result = run_native(standalone, tmp_path, "output", "-c", "profile.yaml")
    assert not result.stderr
    assert [path.read_bytes() for path in inputs] == before
    config = Config(output=output)
    entries = load_file(inputs[1])
    for name in config.output.formats:
        exporter = config.exporter(name)
        fields = ["macros_file", "chords_file"] if name == "zmk" else ["file"]
        files = {field: tmp_path / getattr(exporter, field).name for field in fields}
        exporter.model_copy(update=files).output(entries)
        for file in files.values():
            assert (folder / file.name).read_bytes() == file.read_bytes(), file.name


@pytest.mark.parametrize("formats", [[], ["training"]])
def test_native_output_duplicate_before_any_write(standalone, tmp_path, formats):
    folder = output_fixture(tmp_path, {"formats": formats}, "cat,ct,,,,,\nact,tc,,,,,\n")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and "Duplicate" in result.stderr
    assert not list(folder.iterdir())


@pytest.mark.parametrize("layout, mapping, key", [
    ("qwerty", {"c": "x"}, "t"),
    ("custom", {}, "c"),
])
def test_native_output_stops_at_missing_key(standalone, tmp_path, layout, mapping, key):
    folder = output_fixture(
        tmp_path,
        {"formats": ["qmk", "kanata", "training"], "kanata": {"key_mapping": mapping}},
        "cat,ct,noun,,cats,,\n",
        {"standard": {"layout": layout, "custom_layout_name": "qwerty"}},
    )
    dest = folder / "kanata_chords.kbd"
    dest.write_text("prior")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and "output.kanata.key_mapping" in result.stderr
    assert repr(key) in result.stderr and dest.read_text() == "prior"
    assert (folder / "qmk_chords.def").read_text().count("SUBS(") == 4
    assert not (folder / "training.txt").exists()


def test_native_output_zmk_second_file_failure(standalone, tmp_path):
    folder = output_fixture(tmp_path, {
        "formats": ["zmk", "training"], "zmk": {"chords_file": "missing/file.dtsi"},
    }, "cat,ct,,,,,\n")
    result = run_native(standalone, tmp_path, "output", "-c", "profile.yaml", check=False)
    assert result.returncode == 1 and "zmk" in result.stderr and "missing/file.dtsi" in result.stderr
    assert "MACRO(c_ct," in (folder / "zmk_macros.dtsi").read_text()
    assert not (folder / "training.txt").exists()


def test_native_output_protects_inputs(standalone, tmp_path):
    folder = output_fixture(tmp_path, {"formats": ["training"]}, "cat,ct,,,,,\n")
    (folder / "training.txt").symlink_to(tmp_path / "words.csv")
    result = run_native(standalone, tmp_path, "output", "-c", "profile.yaml", check=False)
    assert result.returncode == 1 and "training" in result.stderr
    assert "cat,ct" in (tmp_path / "words.csv").read_text()


def test_native_output_empty_selection_and_help(standalone, tmp_path):
    help_text = subprocess.check_output(
        [standalone, "output", "--help"], env={"PATH": ""}, cwd=tmp_path, text=True,
    )
    assert "output.formats" in help_text and "training.txt" in help_text
    folder = output_fixture(tmp_path, {"formats": []}, "")
    run_native(standalone, tmp_path, "output", "-c", "profile.yaml")
    assert not list(folder.iterdir())
    output_fixture(tmp_path, {"formats": ["training"]}, "")
    run_native(standalone, tmp_path, "output", "-c", "profile.yaml")
    assert (folder / "training.txt").read_bytes() == b""


@pytest.mark.parametrize("name", ["zmk", "qmk"])
def test_native_unmapped_key(standalone, tmp_path, name):
    folder = output_fixture(tmp_path, {"formats": [name]}, "cat,c?,,,,,\n")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and name in result.stderr.lower() and "?" in result.stderr
    assert not list(folder.iterdir())


@pytest.mark.parametrize("kind", ["fifo", "readonly", "writable"])
def test_native_output_symlink_destination(standalone, tmp_path, kind):
    folder = output_fixture(tmp_path, {"formats": ["training", "qmk"]}, "cat,ct,,,,,\n")
    dest = tmp_path / "target"
    if kind == "fifo":
        os.mkfifo(dest)
    else:
        dest.write_text("prior")
        dest.chmod(0o444 if kind == "readonly" else 0o640)
    link = folder / "training.txt"
    link.symlink_to(dest)
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert link.is_symlink()
    if kind == "writable":
        assert result.returncode == 0 and dest.read_bytes() == b""
        assert dest.stat().st_mode & 0o777 == 0o640
        return
    assert result.returncode == 1 and "training" in result.stderr and str(link) in result.stderr
    assert dest.is_fifo() if kind == "fifo" else dest.read_text() == "prior"
    assert not (folder / "qmk_chords.def").exists()


@pytest.mark.parametrize("csv", ["word,wrong\ncat,ct\n", "word,chord\ncat\n", 'word,chord\n""\n'])
def test_native_output_requires_chord_field(standalone, tmp_path, csv):
    folder = output_fixture(tmp_path, {}, "")
    (tmp_path / "words.csv").write_text(csv)
    prior = folder / "qmk_chords.def"
    prior.write_text("prior")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and "chord" in result.stderr
    assert prior.read_text() == "prior" and list(folder.iterdir()) == [prior]


@pytest.mark.parametrize("value", [
    "null", "false", "123", "off", "yes", "on", "No", "0x10", "0b101", "1_000", "2025-01-01",
])
def test_native_output_requires_string_destination(standalone, tmp_path, value):
    output_fixture(tmp_path, {}, "cat,ct,,,,,\n")
    dest = tmp_path / value
    dest.write_text("prior")
    profile = tmp_path / "profile.yaml"
    template = "gen: {file: words.csv}\noutput:\n  formats: [training, qmk]\n  training:\n    file: "
    profile.write_text(template + value)
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and "output.training.file" in result.stderr
    assert dest.read_text() == "prior"
    assert not (tmp_path / ".config/chordgen/qmk_chords.def").exists()
    profile.write_text(template + json.dumps(value))
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert dest.read_bytes() == b""


def test_native_qmk_combining_mark_requires_alias(standalone, tmp_path):
    rows = "cat,ा,,,,,\n"
    folder = output_fixture(tmp_path, {"formats": ["qmk"]}, rows)
    prior = folder / "qmk_chords.def"
    prior.write_text("prior")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and "ा" in result.stderr and prior.read_text() == "prior"
    output_fixture(tmp_path, {"formats": ["qmk"], "qmk": {"key_codes": {"ा": "VOWEL"}}}, rows)
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert "VOWEL" in prior.read_text()


@pytest.mark.parametrize("name, option", [
    ("kanata", "chord_keys: [false]"),
    ("kanata", "key_mapping: {c: null, t: false}"),
    ("kanata", "key_mapping: {false: c}"),
    ("qmk", "key_codes: {C: null}"),
    ("zmk", "key_positions: [false]"),
])
def test_native_output_rejects_non_string_keys(standalone, tmp_path, name, option):
    folder = output_fixture(tmp_path, {}, "cat,ct,,,,,\n")
    config = tmp_path / "profile.yaml"
    config.write_text(f"gen: {{file: words.csv}}\noutput:\n  formats: [{name}]\n  {name}:\n    {option}\n")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and name in result.stderr
    assert not list(folder.iterdir())


def test_native_output_string_keys_and_plain_path(standalone, tmp_path):
    output_fixture(tmp_path, {}, "cat,ct,,,,,\n")
    (tmp_path / "profile.yaml").write_text(
        'gen: {file: words.csv}\noutput:\n  formats: [kanata]\n  kanata:\n'
        '    file: 1e3\n    chord_keys: ["false"]\n    key_mapping: {c: "null", t: "off"}\n'
    )
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert "(false null off)" in (tmp_path / "1e3").read_text()


@pytest.mark.parametrize("value", [
    "010", '"010"', "0x1", "0b10", "1_000", "1:03", "2.0", "1.0e+2", "1:00.0",
    "!!float 010", "!!float 1e2",
])
def test_native_output_yaml_numbers(standalone, tmp_path, value):
    folder = output_fixture(tmp_path, {}, "".join(f"{k},{k},,,,,\n" for k in "abcdefghij"))
    (tmp_path / "profile.yaml").write_text(
        "gen: {file: words.csv}\noutput:\n  formats: [kanata, zmk]\n"
        f"  kanata: &opts {{limit: {value}, chord_timeout: {value}}}\n  zmk: *opts\n"
    )
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    expected = int(yaml.safe_load(value))
    bindings = 2 * min(10, expected)
    kanata = (folder / "kanata_chords.kbd").read_text()
    zmk = (folder / "zmk_chords.dtsi").read_text()
    assert kanata.count(f") {expected} first-release") == bindings
    assert zmk.count("\nCHORD(") == bindings + 3
    assert f"timeout-ms = <{expected}>" in zmk


def test_native_output_merge_precedence(standalone, tmp_path):
    folder = output_fixture(tmp_path, {}, "cat,ct,,,,,\n")
    prior = folder / "training.txt"
    prior.write_text("prior")
    profile = tmp_path / "profile.yaml"
    base = "gen: {file: words.csv}\nnone: &none {formats: []}\n"
    profile.write_text(base + "output: {<<: [*none, {formats: [training]}]}\n")
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert prior.read_text() == "prior" and list(folder.iterdir()) == [prior]
    profile.write_text(base + "dest: &dest result.txt\noutput:\n  <<: *none\n"
                       "  formats: [training]\n  training: {<<: {file: *dest}}\n")
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert prior.read_text() == "prior" and (tmp_path / "result.txt").read_bytes() == b""


def test_native_output_requires_word_cell(standalone, tmp_path):
    folder = output_fixture(tmp_path, {}, "")
    (tmp_path / "words.csv").write_text("chord,word\nct\n")
    result = run_native(standalone, tmp_path, "-c", "profile.yaml", "output", check=False)
    assert result.returncode == 1 and "word" in result.stderr
    assert not list(folder.iterdir())


@pytest.mark.parametrize("key", ['!!merge "<<"', '!<tag:yaml.org,2002:merge> "<<"', '<<'])
def test_native_output_merge_tag_preserves_disabled_files(standalone, tmp_path, key):
    folder = output_fixture(tmp_path, {}, "cat,ct,,,,,\n")
    files = [folder / "qmk_chords.def", folder / "training.txt"]
    for file in files:
        file.write_text("prior")
    (tmp_path / "profile.yaml").write_text(
        "gen: {file: words.csv}\noutput: {" + key + ": {formats: []}}\n"
    )
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert sorted(folder.iterdir()) == files
    assert all(file.read_text() == "prior" for file in files)


@pytest.mark.parametrize("key", ['"<<"', "!!str <<"])
def test_native_output_literal_merge_key(standalone, tmp_path, key):
    folder = output_fixture(tmp_path, {}, "cat,ct,,,,,\n")
    (tmp_path / "profile.yaml").write_text(
        "gen: {file: words.csv}\noutput:\n  formats: [kanata]\n  kanata:\n"
        "    key_mapping: {" + key + ": literal, c: x, t: y}\n"
    )
    run_native(standalone, tmp_path, "-c", "profile.yaml", "output")
    assert "(prtsc x y)" in (folder / "kanata_chords.kbd").read_text()


def cache_source(home, source, member, data):
    from zipfile import ZIP_DEFLATED, ZipFile

    cache = home / ".config/chordgen/cache"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / f"{source}.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as outer:
        outer.writestr(member, data)
    return archive


def setup_sample(home, source):
    rows = [
        ("cat", "Noun", 2), ("Cat", "Noun", 4.50), ("CAT", "Verb", 6),
        ("dog", "noun", 4.75), ("RE", "Letter", 4.50), ("Will", "Name", 7),
        ("can", "verb", 4.125), ("first", "number", 3.10), ("bad", "", "invalid"),
    ]
    if source == "subtlex-uk":
        text = "DomPoS\tSpelling\tLogFreq(Zipf)\r\n"
        text += "".join(f'{tag}\t" {word} "\t{freq}\r\n' for word, tag, freq in rows)
        return cache_source(home, source, "words.txt", text.encode())

    from io import BytesIO

    from openpyxl import Workbook

    book = Workbook()
    page = book.create_sheet("Active")
    book.active = page
    page["A1"], page["J1"], page["O1"] = "Word", "Dom_PoS", "Zipf-value"
    for i, (word, tag, freq) in enumerate(rows, 3):
        page[f"A{i}"], page[f"J{i}"], page[f"O{i}"] = word, tag, freq
    stream = BytesIO()
    book.save(stream)
    return cache_source(home, source, "words.xlsx", stream.getvalue())


@pytest.mark.parametrize("source", ["subtlex-us", "subtlex-uk"])
@pytest.mark.parametrize("size", [1, 0, -1, 2000])
def test_setup_matches_python(standalone, tmp_path, source, size):
    from chordgen.vocab.pipeline import build_chords_csv

    archive = setup_sample(tmp_path, source)
    folder = archive.parent.parent
    args = ["setup", "--size", str(size), "--min-frequency", "3.1"]
    if source == "subtlex-uk":
        args.extend(["--source", source])
    run_native(standalone, tmp_path, *args)
    assert list(archive.parent.iterdir()) == [archive]
    assert not (folder / "progress.json").exists()
    output = (folder / "chords.csv").read_bytes()
    expected = tmp_path / "expected.csv"
    build_chords_csv(source, expected, archive.parent, size, 3.1)
    assert output == expected.read_bytes()
    if size == 1:
        assert output.splitlines()[1:] == [b"dog,,false,noun,4.75,,,"]
    defaults = yaml.safe_load((folder / "config.yaml").read_text())
    tables = (Path(__file__).parents[1] / "blood/src/tables.blood").read_text()
    raw = tables.split('fn config_defaults_data() -> str { r##"', 1)[1].split('"##', 1)[0]
    assert defaults == json.loads(raw)


def test_setup_preserves_edits_and_links(standalone, tmp_path):
    profile = tmp_path / "profile.yaml"
    args = ["setup", "-c", profile, "--source", "subtlex-uk"]
    assert run_native(standalone, tmp_path, *args, check=False).returncode == 1
    assert not list(tmp_path.iterdir())
    text = "# custom\ngen: {file: nested/words.csv}\n"
    profile.write_text(text)
    archive = setup_sample(tmp_path, "subtlex-uk")
    progress = archive.parent.parent / "progress.json"
    progress.write_bytes(b"untouched")
    run_native(standalone, tmp_path, *args)
    file = tmp_path / "nested/words.csv"
    original = file.rename(tmp_path / "original")
    original.write_bytes(b"edited")
    original.chmod(0o640)
    file.symlink_to(original)
    run_native(standalone, tmp_path, "setup", "-c", profile, "--source", "unavailable")
    assert original.read_bytes() == b"edited"
    run_native(standalone, tmp_path, *args, "--force")
    assert file.is_symlink() and original.stat().st_mode & 0o777 == 0o640
    assert b"dog,,false,noun,4.75" in original.read_bytes()
    for protected in [profile, progress, archive]:
        file.unlink()
        file.symlink_to(protected)
        before = protected.read_bytes()
        assert run_native(standalone, tmp_path, *args, "--force", check=False).returncode == 1
        assert protected.read_bytes() == before
    assert profile.read_text() == text and progress.read_bytes() == b"untouched"


@pytest.mark.parametrize("member, data", [
    ("bad.txt", b"Spelling\tDomPoS\tLogFreq(Zipf)\ncat\tnoun\tNaN"),
    ("bad.txt", b"Spelling\tWrong\ncat\t4.2"),
    ("../outside", b"Spelling\tDomPoS\tLogFreq(Zipf)\ncat\tnoun\t4.2"),
    ("broken.xlsx", b"not a workbook"),
    ("broken.zip", b""),
])
def test_setup_bad_cache_keeps_dictionary(standalone, tmp_path, member, data):
    source = "subtlex-us" if member.endswith(".xlsx") else "subtlex-uk"
    archive = cache_source(tmp_path, source, member, data)
    if not data:
        archive.write_bytes(b"bad")
    dictionary = archive.parent.parent / "chords.csv"
    dictionary.write_bytes(b"edited")
    result = run_native(standalone, tmp_path, "setup", "--force", "--source", source, check=False)
    assert result.returncode == 1 and str(archive) in result.stderr and "remove" in result.stderr.lower()
    assert dictionary.read_bytes() == b"edited"
    assert not (dictionary.parent / "outside").exists()


def test_setup_help_and_noop(standalone, tmp_path):
    result = subprocess.run(
        [standalone, "setup", "--help"], env={"PATH": ""}, cwd=tmp_path,
        check=True, text=True, capture_output=True,
    )
    for value in ["--source", "subtlex-us", "subtlex-uk", "--size", "2000",
                  "--min-frequency", "3.0", "--force", "chords.csv", "cache"]:
        assert value in result.stdout
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    (folder / "chords.csv").write_bytes(b"mine")
    run_native(standalone, tmp_path, "setup", "--source", "unknown")
    assert (folder / "chords.csv").read_bytes() == b"mine"
    assert (folder / "config.yaml").is_file()
    assert not (folder / "cache").exists()
    failed = run_native(standalone, tmp_path, "setup", "--source", "unknown", "--force", check=False)
    assert failed.returncode == 1 and "subtlex-us" in failed.stderr and "subtlex-uk" in failed.stderr
    assert (folder / "chords.csv").read_bytes() == b"mine"


def test_setup_failed_save_keeps_prior_directory(standalone, tmp_path):
    folder = setup_sample(tmp_path, "subtlex-uk").parent.parent
    target = folder / "chords.csv"
    target.mkdir()
    (target / "keep").write_text("mine")
    result = run_native(standalone, tmp_path, "setup", "--source", "subtlex-uk", "--force", check=False)
    assert result.returncode == 1 and str(target) in result.stderr
    assert (target / "keep").read_text() == "mine"
    assert {p.name for p in folder.iterdir()} == {"config.yaml", "cache", "chords.csv"}


def test_setup_protects_both_archives_and_progress_path(standalone, tmp_path):
    uk = setup_sample(tmp_path, "subtlex-uk")
    us = setup_sample(tmp_path, "subtlex-us")
    before = uk.read_bytes(), us.read_bytes()
    folder = uk.parent.parent
    file = folder / "chords.csv"
    file.symlink_to(us)
    args = ["setup", "--source", "subtlex-uk"]
    assert run_native(standalone, tmp_path, *args, "--force", check=False).returncode == 1
    assert file.is_symlink() and before == (uk.read_bytes(), us.read_bytes())
    progress = folder / "progress.json"
    config = folder / "config.yaml"
    config.write_text("gen: {file: ~/.config/chordgen/progress.json/words.csv}\n")
    assert run_native(standalone, tmp_path, *args, check=False).returncode == 1
    assert not progress.exists()
    config.write_text("gen: {file: words.csv}\n")
    progress.symlink_to(uk)
    error = run_native(standalone, tmp_path, *args, check=False)
    assert error.returncode == 1 and "remove" not in error.stderr.lower()
    assert before == (uk.read_bytes(), us.read_bytes())


@pytest.mark.parametrize("part, old, new", [
    ("[Content_Types].xml", None, None),
    ("[Content_Types].xml", b"</Types>", b"</Wrong>"),
    ("[Content_Types].xml", b"</Types>", b"<Override/></Types>"),
    ("[Content_Types].xml", b"<Types ", b"<?xml garbage?><Types "),
    ("[Content_Types].xml", b"</Types>", b'<?xml version="1.0"?></Types>'),
    ("xl/workbook.xml", b'r:id="rId1"', b'r:id="missing"'),
    ("xl/_rels/workbook.xml.rels", b'Id="rId1"', b'Id="rId1" TargetMode="wrong"'),
    ("xl/worksheets/sheet2.xml", b'r="O3"', b'r="O0"'),
    ("xl/worksheets/sheet2.xml", b't="inlineStr"', b't="bogus"'),
    ("xl/workbook.xml", b"<workbookView ", b"<workbookVie "),
    ("xl/workbook.xml", b"<bookViews>", b'<bookViews><workbookView activeTab="0"/></bookViews><bookViews>'),
    ("xl/worksheets/sheet2.xml", b'ref="A1:O11"', b'ref="A1:J11"'),
    ("xl/worksheets/sheet2.xml", b'ref="A1:O11"', b'ref="A1:A1"'),
    ("xl/worksheets/sheet2.xml", b'r="O4" t="n"', b'r="O4" t="d"'),
    ("xl/worksheets/sheet2.xml", b"<v>4.5</v>", b"<v>NaN</v>"),
    ("xl/worksheets/sheet2.xml", b"<v>4.5</v>", b"<v>INF</v>"),
    ("xl/worksheets/sheet2.xml", b"<sheetData>", b'<row r="1"/><sheetData>'),
    ("xl/workbook.xml", b'activeTab="1"', b'activeTab=""'),
    ("xl/workbook.xml", b'sheetId="2"', b'sheetId="bad"'),
    ("xl/_rels/workbook.xml.rels", b'Id="rId2"', b'Id="rId2" Unknown="junk"'),
    ("xl/worksheets/sheet2.xml", b"<v>4.5</v>", b"<v>4</v><v>5</v>"),
    ("xl/worksheets/sheet2.xml", b"<sheetData>", b"<sheetData>garbage"),
    ("xl/worksheets/sheet2.xml", b"<sheetData>",
     b'<sheetData xmlns:p="urn:foo" xmlns:q="urn:foo" p:x="1" q:x="2">'),
    ("xl/workbook.xml", b"http://schemas.openxmlformats.org/officeDocument/2006/relationships", b"urn:wrong"),
    ("xl/_rels/workbook.xml.rels", b"Type=", b"Other="),
    ("xl/worksheets/sheet2.xml", b"<row ", b'<row bad:key="1" '),
    ("xl/worksheets/sheet2.xml", b"http://schemas.openxmlformats.org/spreadsheetml/2006/main", b"urn:wrong"),
])
def test_setup_rejects_broken_workbook(standalone, tmp_path, part, old, new):
    from io import BytesIO
    from zipfile import ZipFile

    archive = setup_sample(tmp_path, "subtlex-us")
    with ZipFile(archive) as outer:
        original = outer.read("words.xlsx")
    stream = BytesIO()
    with ZipFile(BytesIO(original)) as source, ZipFile(stream, "w") as target:
        assert part in source.namelist()
        for name in source.namelist():
            data = source.read(name)
            if name == part:
                if old is None:
                    continue
                assert old in data
                data = data.replace(old, new)
            target.writestr(name, data)
    cache_source(tmp_path, "subtlex-us", "words.xlsx", stream.getvalue())
    cached = archive.read_bytes()
    folder = archive.parent.parent
    dictionary = folder / "chords.csv"
    progress = folder / "progress.json"
    dictionary.write_bytes(b"mine")
    progress.write_bytes(b"learned")
    result = run_native(standalone, tmp_path, "setup", "--force", check=False)
    assert result.returncode == 1 and str(archive) in result.stderr
    assert archive.read_bytes() == cached
    assert dictionary.read_bytes() == b"mine" and progress.read_bytes() == b"learned"


def test_setup_uses_first_workbook_view(standalone, tmp_path):
    from io import BytesIO

    from openpyxl import Workbook
    from openpyxl.workbook.views import BookView

    from chordgen.vocab.pipeline import build_chords_csv

    book = Workbook()
    book.create_sheet()
    book.views.append(BookView(activeTab=1))
    for page, word in zip(book, ["dog", "cat"]):
        page["A2"], page["J2"], page["O2"] = word, "noun", 4.75
    stream = BytesIO()
    book.save(stream)
    cache = cache_source(tmp_path, "subtlex-us", "words.xlsx", stream.getvalue()).parent
    run_native(standalone, tmp_path, "setup")
    expected = tmp_path / "expected.csv"
    build_chords_csv("subtlex-us", expected, cache, 2000, 3)
    assert b"dog," in expected.read_bytes()
    assert (cache.parent / "chords.csv").read_bytes() == expected.read_bytes()


def test_native_analyze_read_only(standalone, tmp_path):
    from fsrs import Card
    from chordgen.chord import CSV_FIELDS, build_repertoire, mapping_fingerprints
    from chordgen.config import Config
    from chordgen.keyboard_view import resolve_keyboard_layout

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = tmp_path / "alternate.yaml"
    dictionary = tmp_path / "words.csv"
    config.write_text(yaml.safe_dump({"gen": {"file": str(dictionary)}}))
    rows = ["Cat,tc,false,noun,4,cats,,", "old,o,false,,3,,,"]
    dictionary.write_text(",".join(CSV_FIELDS) + "\n" + "\n".join(rows) + "\n")
    text = tmp_path / "sample.MD"
    args = ("analyze", text, "-c", config)
    text.write_text(" ".join("word" + chr(97 + i) for i in range(21)))
    out = run_native(standalone, tmp_path, *args).stdout
    assert "wordt: 1" in out and "wordu: 1" not in out
    out = run_native(standalone, tmp_path, "--limit", "1", *args).stdout
    assert "worda: 1" in out and "wordb: 1" not in out
    text.write_text("# Cat, CATS cats dog! 猫 ...")
    out = run_native(standalone, tmp_path, *args).stdout
    assert "Assigned coverage: 3/4 (75.0%)" in out
    assert "3 tokens [base first" in out
    assert not list(folder.iterdir())

    mappings = build_repertoire([dict(zip(CSV_FIELDS, row.split(","))) for row in rows])
    hashes = mapping_fingerprints(mappings, *resolve_keyboard_layout(Config()))
    card = Card().to_dict()
    words = {
        "Cat": {"card": {**card, "state": 2}, "mapping": hashes["Cat"]},
        "cats": {"card": card, "mapping": hashes["cats"], "recall_seconds": [True, -1, "3", 1.2]},
        "old": {"card": {**card, "state": 2}},
    }
    progress = folder / "progress.json"
    progress.write_text(json.dumps({"version": 4, "words": words}))
    (folder / "books.json").write_text("{}")

    def snapshot():
        return {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    before = snapshot()
    out = run_native(standalone, tmp_path, *args, "--baseline-wpm", "60").stdout
    assert "Independently learned coverage: 1/4 (25.0%)" in out
    assert "Legacy mapping identity unknown for 1" in out
    assert "cats: 2 tokens [independent form]" in out
    assert "1.20s (n=1)" in out and "-0.40s over 2 tokens" in out
    assert snapshot() == before
    overflow = run_native(standalone, tmp_path, *args, "--baseline-wpm", "1e-307", check=False)
    assert overflow.returncode == 1 and not overflow.stdout
    words["cats"]["card"] = {}
    progress.write_text(json.dumps({"version": 4, "words": words}))
    result = run_native(standalone, tmp_path, *args, check=False)
    assert result.returncode == 1 and "cats" in result.stderr and not result.stdout


def test_native_analyze_arguments(standalone, tmp_path):
    assert "TEXT" in run_native(standalone, tmp_path, "analyze", "--help").stdout
    for args in [(), ("text", "extra"), ("text", "--limit", "0"),
                 *(("text", "--baseline-wpm", n) for n in ["0", "-1", "nan", "inf", "bad"])]:
        result = run_native(standalone, tmp_path, "analyze", *args, check=False)
        assert result.returncode == 1 and not result.stdout
        assert "config.yaml" not in result.stderr
    assert not list(tmp_path.iterdir())


def test_native_analyze_epub(standalone, tmp_path):
    from zipfile import ZipFile

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text("gen: {}\n")
    (folder / "chords.csv").write_text(
        "word,chord,pinned,category,frequency,alt1,alt2,alt3\ncat,ct,false,,5,,,\n"
    )
    path = tmp_path / "novel.EPUB"
    with ZipFile(path, "w") as archive:
        archive.writestr("META-INF/container.xml",
                         '\ufeff<container><rootfiles><rootfile full-path="OPS/content.opf"/></rootfiles></container>')
        archive.writestr("OPS/content.opf",
                         '\ufeff<package><metadata/><manifest>'
                         '<item id="nav" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>'
                         '<item id="one" href="../body.xhtml?time=10:20#id:1" media-type="application/xhtml+xml"/>'
                         '</manifest><spine><itemref idref="one"/></spine></package>')
        archive.writestr("OPS/nav.xhtml", "<html><body>Contents</body></html>")
    incomplete = tmp_path / "incomplete.epub"
    with ZipFile(path) as source, ZipFile(incomplete, "w") as archive:
        for name in source.namelist():
            data = source.read(name).replace(b'#id:1" media-type="application/xhtml+xml"', b'#id:1"')
            archive.writestr(name, data)
    result = run_native(standalone, tmp_path, "analyze", incomplete, check=False)
    assert result.returncode == 1 and incomplete.name in result.stderr and not result.stdout

    result = run_native(standalone, tmp_path, "analyze", path, check=False)
    assert result.returncode == 1 and path.name in result.stderr and not result.stdout
    with ZipFile(path, "a") as archive:
        archive.writestr("body.xhtml", "\ufeff<html><body>Cat&#160;cat<script>dog</script></body></html>")
    out = run_native(standalone, tmp_path, "analyze", path).stdout
    assert "Assigned coverage: 2/3 (66.7%)" in out
    assert "contents: 1" in out

    for member, old, new in [
        ("OPS/content.opf", b'idref="one"', b'idref="missing"'),
        ("OPS/content.opf", b'id="nav"', b'id="one"'),
        ("body.xhtml", b"<body>", b"<body/><body>"),
        ("body.xhtml", b"<body>", b"<body><body/>"),
        ("body.xhtml", b"body", b"div"),
    ]:
        broken = tmp_path / "broken.epub"
        with ZipFile(path) as source, ZipFile(broken, "w") as archive:
            for name in source.namelist():
                data = source.read(name)
                archive.writestr(name, data.replace(old, new) if name == member else data)
        result = run_native(standalone, tmp_path, "analyze", broken, check=False)
        assert result.returncode == 1 and broken.name in result.stderr and not result.stdout
        if b"missing" in new:
            assert "missing" in result.stderr


_CHECK_HEADER = "word,chord,pinned,category,frequency,alt1,alt2,alt3\n"


@pytest.mark.parametrize(("settings", "rows"), [
    ({}, "cat,ct,,,1,cats,,\n"),
    ({"output": {"formats": ["kanata"], "kanata": {"key_mapping": {"c": "x"}}}},
     "cat,ct,,,1,cats,,\n"),
    ({"output": {"formats": ["kanata", "kanata"], "kanata": {"key_mapping": {"c": "prtsc", "t": "x"}}}},
     "cat,ct,,,1,cats,,\ntab,tc,,,2,,,\n"),
    ({"output": {"formats": ["zmk"], "zmk": {"key_positions": ["cttc __"]}}},
     "cat,ct,,,1,cats,,\n"),
    ({"output": {"formats": []}},
     "cat,ct,,,1, Cats ,CAT,\ntap,tp,,,1,cats,,\nCATS,cs,,,1,,,\n"),
    ({"output": {"formats": []}}, "bad name,aa,nope,,1,,,\nBAD NAME,_ ,,,2,,,\n"),
    ({"gen": {"keyboard": {"standard": {"layout": "custom", "custom_layout": ["cc"]}}}},
     "cat,ct,,,1,cats,,\n"),
    ({}, '"short\nrow",ct\ncat,ct,,,1,,,\nlong,lg,,,2,,,,extra\n'),
    ({"output": {"formats": ["training"]}}, "".join(f"word{i},{c},,,1,,,\n" for i, c in enumerate("abcdefghijk"))),
])
def test_native_check_matches_report(standalone, tmp_path, settings, rows):
    from chordgen.check import format_check, run_check

    config = tmp_path / "profile.yaml"
    dictionary = tmp_path / "words.csv"
    settings.setdefault("gen", {})["file"] = str(dictionary)
    config.write_text(yaml.safe_dump(settings))
    dictionary.write_text(_CHECK_HEADER + rows)
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}
    expected = run_check(config, progress_path=tmp_path / "absent")
    result = run_native(standalone, tmp_path, "check", "-c", config, "--limit", "1", check=False)
    assert result.returncode == int(expected.has_errors)
    assert not result.stderr
    assert result.stdout == format_check(expected, limit=1) + "\n"
    assert {p: p.read_bytes() for p in tmp_path.iterdir()} == before


def test_native_check_independent_history_and_limit(standalone, tmp_path):
    for flags in ([], ["0"], ["-1"], ["x"]):
        result = run_native(standalone, tmp_path, "check", "--limit", *flags, check=False)
        assert result.returncode == 1 and "--limit" in result.stdout and not result.stderr
    assert not list(tmp_path.iterdir())
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    progress = folder / "progress.json"
    raw = json.dumps({"version": 4, "words": {"bad": {}}, "daily": [], "speed_samples": {},
                      "recall_speed_samples": {}})
    progress.write_text(raw)
    result = run_native(standalone, tmp_path, "check", check=False)
    assert result.returncode == 1 and not result.stderr
    for code in ["config.invalid", "progress.card", "progress.daily", "progress.samples"]:
        assert f"[{code}]" in result.stdout
    assert "comparison unavailable" in result.stdout
    assert list(folder.iterdir()) == [progress] and progress.read_text() == raw


@pytest.mark.parametrize("standard,chord", [
    ({"same_column_chord_penalty": 2**63 - 1}, "qa"),
    ({"same_column_chord_penalty": -(2**63)}, "qa"),
    ({"scissor_penalty": 2**63 - 1}, "qpmz"),
    ({"scissor_penalty": -(2**63)}, "qpmz"),
    ({"effort_map": ["²22222", "123456", "123456", "123456"]}, "ct"),
    ({"effort_map": ["٢22222", "123456", "123456", "123456"]}, "ct"),
    ({"layout": "custom", "custom_layout": ["_" * 12] * 3}, "ct"),
])
def test_native_check_geometry_and_progress(standalone, tmp_path, standard, chord):
    from chordgen.check import format_check, run_check

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = tmp_path / "profile.yaml"
    dictionary = tmp_path / "words.csv"
    dictionary.write_text(_CHECK_HEADER + f"cat,{chord},\u00a0TRUE\u00a0,,5,cats,,\n")
    config.write_text(yaml.safe_dump({
        "gen": {"file": str(dictionary), "keyboard": {"standard": standard}},
        "output": {"formats": []},
    }, allow_unicode=True))
    progress = folder / "progress.json"
    card = {"card_id": 1, "state": 1, "step": 0, "stability": None, "difficulty": None,
            "due": "2024-01-01", "last_review": ""}
    raw = json.dumps({"version": 4.0, "words": {"cat": {"card": card}}})
    progress.write_text(raw)
    expected = run_check(config, progress_path=progress)
    result = run_native(standalone, tmp_path, "-c", config, "check", check=False)
    assert result.returncode == int(expected.has_errors)
    assert result.stdout == format_check(expected) + "\n"
    assert not result.stderr and progress.read_text() == raw


def test_native_check_strict_inputs(standalone, tmp_path):
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    dictionary = folder / "chords.csv"
    (folder / "progress.json").write_text('{"version": 4}')
    for text, csv, code in [
        ("{}", "\ufeff" + _CHECK_HEADER + "cat,ct,,,1,,,\n", "csv.headers"),
        ("{}", _CHECK_HEADER + 'ca"t,ct,,,1,,,\n', "csv.invalid"),
        ("null", _CHECK_HEADER + "cat,ct,,,1,,,\n", "config.invalid"),
    ]:
        config.write_text(text)
        dictionary.write_text(csv)
        result = run_native(standalone, tmp_path, "check", check=False)
        assert result.returncode == 1 and f"[{code}]" in result.stdout
        assert "comparison unavailable" in result.stdout and not result.stderr


@pytest.mark.parametrize("length", [131072, 131073])
def test_native_check_csv_character_limit(standalone, tmp_path, length):
    from chordgen.check import format_check, run_check

    config = tmp_path / "config.yaml"
    dictionary = tmp_path / "words.csv"
    config.write_text(f"gen:\n  file: {dictionary}\n")
    dictionary.write_text(_CHECK_HEADER.rstrip() + ",notes\ncat,ct,,,1,,,," + "é" * length + "\n")
    expected = run_check(config, progress_path=tmp_path / "missing")
    result = run_native(standalone, tmp_path, "check", "-c", config, check=False)
    assert result.returncode == int(expected.has_errors) == int(length > 131072)
    assert result.stdout == format_check(expected) + "\n"


@pytest.mark.parametrize("alias", ["1:20", "'1:20'"])
def test_native_check_yaml_and_card_coercion(standalone, tmp_path, alias):
    from chordgen.check import format_check, run_check

    config = tmp_path / "config.yaml"
    dictionary = tmp_path / "words.csv"
    config.write_text(f"gen: {{file: {dictionary}, debug: 1.0}}\noutput:\n  formats: [kanata]\n"
                      f"  kanata: {{key_mapping: {{c: {alias}, t: t}}}}\n")
    dictionary.write_text(_CHECK_HEADER + "cat,ct,,,1,,,\n")
    progress = tmp_path / ".config/chordgen/progress.json"
    progress.parent.mkdir(parents=True)
    card = {"card_id": 1, "state": 1.5, "step": None, "stability": "", "difficulty": "",
            "due": "2025-01-01", "last_review": 0}
    progress.write_text(json.dumps({"version": 4, "words": {"cat": {"card": card}}}))
    expected = run_check(config, progress_path=progress)
    result = run_native(standalone, tmp_path, "check", "-c", config, check=False)
    assert result.returncode == int(expected.has_errors) == int(alias == "1:20")
    assert "[progress.card]" not in result.stdout
    if expected.has_errors:
        assert "[config.invalid]" in result.stdout and "comparison unavailable" in result.stdout
    else:
        assert result.stdout == format_check(expected) + "\n"


@pytest.mark.parametrize("due", [
    "2024-01-01T1234567Z", "2024-01-01T12345Z", "2024-01-01T1234567",
    "2024-01-01", "2024-01-01T123456789Z", "9999-W52-7", "2024-W01-12:34", "2024W01112",
    "2024-W+1-2", "2024-01-01T12:34:56+00:00:+5", "2025-01-01T12:34.5",
    "2025-W01T12:00", "2025-01-01T12.5", "2025-01-01T12:34:56+01:60",
])
def test_native_check_card_decoding(standalone, tmp_path, due):
    from chordgen.check import run_check

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    dictionary = folder / "chords.csv"
    config.write_text(f"gen:\n  file: {dictionary}\n")
    dictionary.write_text(_CHECK_HEADER + "cat,ct,,,1,,,\n")
    card = {"card_id": "1_000", "state": "２", "step": None, "stability": "1_000",
            "difficulty": 2, "due": due, "last_review": None}
    progress = folder / "progress.json"
    if due == "2024-01-01":
        card["card_id"] = "0" * 4301
    elif due == "2024-01-01T123456789Z":
        card["card_id"] = 1e18
    elif due == "2024-W01-12:34":
        card["card_id"] = str(2**63)
    elif due == "2024W01112":
        card["card_id"] = 2**64
    raw = json.dumps({"version": 4, "words": {"cat": {"card": card, "reps": 2**64}}})
    progress.write_text(raw)
    expected = run_check(config, progress_path=progress)
    result = run_native(standalone, tmp_path, "check", check=False)
    assert result.returncode == int(expected.has_errors)
    assert ("[progress.card]" in result.stdout) == expected.has_errors
    assert expected.summary[-1] in result.stdout
    assert progress.read_text() == raw


@pytest.mark.parametrize("limit", ["1:20", "1.0e+1", "1.00_0"])
def test_native_check_export_settings(standalone, tmp_path, monkeypatch, limit):
    from chordgen.check import format_check, run_check

    monkeypatch.chdir(tmp_path)
    config = tmp_path / "profile.yaml"
    config.write_text("gen: {file: 08}\noutput:\n  formats: [kanata]\n  kanata:\n    limit: " + limit)
    (tmp_path / "08").write_text(_CHECK_HEADER + "cat,ct,,,1,cats,,\n")
    expected = run_check(config, progress_path=tmp_path / "missing")
    result = run_native(standalone, tmp_path, "-c", config, "check")
    assert result.stdout == format_check(expected) + "\n"


@pytest.mark.parametrize("debug", ["1.0", "1.0e+0", "1.0e0", "01", "-0.0", "-0.0e+0", "!!float 1.0"])
def test_native_diagnostic_yaml_boolean(standalone, tmp_path, debug):
    from chordgen.check import run_check

    config = tmp_path / "config.yaml"
    dictionary = tmp_path / "words.csv"
    config.write_text(f"gen:\n  file: {dictionary}\n  debug: {debug}\n"
                      "  assignment: {frequency_exponent: 1.00_0}\n"
                      "learn: {slow_wpm_fraction: 1:20}\n")
    dictionary.write_text(_CHECK_HEADER + "cat,ct,,,1,,,\n")
    expected = run_check(config, progress_path=tmp_path / "missing")
    assert expected.has_errors == (debug == "1.0e0")
    for command in ("check", "difficult"):
        result = run_native(standalone, tmp_path, "-c", config, command, check=False)
        assert result.returncode == int(expected.has_errors)
        assert ("[config.invalid]" in result.stdout + result.stderr) == expected.has_errors


@pytest.mark.parametrize("settings,valid", [
    ("gen: {assignment: {frequency_exponent: !!float 1e-1}}", True),
    ("gen: {assignment: {frequency_exponent: !!float 1:20.5}}", True),
    ("gen: {assignment: {frequency_exponent: 1_0e-1}}", True),
    ("gen: {debug: !!int 1.0}", False),
    ('gen: {assignment: {priority_tiers: [!!int " 1 "]}}', True),
    ('gen: {assignment: {priority_tiers: [!!int " 0x1 "]}}', False),
    ('gen: {assignment: {priority_tiers: [!!int " 0b1 "]}}', False),
    ('gen: {assignment: {priority_tiers: [!!int " 010 ", 9]}}', False),
    ('gen: {assignment: {priority_tiers: [!!int " 08 "]}}', True),
    ('gen: {assignment: {priority_tiers: [!!int "010 ", 9]}}', True),
    ('gen: {assignment: {priority_tiers: [!!int "0x1 "]}}', True),
    (r'gen: {assignment: {priority_tiers: [!!int "0x\x1c1"]}}', False),
    (r'gen: {assignment: {priority_tiers: [!!int "0b\x1d1"]}}', False),
    (r'gen: {assignment: {priority_tiers: [!!int "1:\x1f1"]}}', False),
    ('gen: {assignment: {priority_tiers: [!!int "0x１", !!int "0b 10", !!int "1: 1"]}}', True),
    ('gen: {assignment: {priority_tiers: [!!int "0o1", !!int "0b0b10", !!int "0x0X3"]}}', True),
    ('gen: {assignment: {priority_tiers: [!!int "0x0b1"]}}', True),
    ('gen: {assignment: {priority_tiers: [!!int "0b0x1"]}}', False),
    ('gen: {assignment: {priority_tiers: [0o1]}}', False),
    ("gen: {assignment: {priority_tiers: [!!int true]}}", False),
    ("gen: {assignment: {priority_tiers: [!!int 1.0e+0]}}", False),
    ("gen: {assignment: {priority_tiers: [!!int 1, !!float 2.0]}}", True),
    ("learn: {leech_threshold: !!float 1e0}", True),
    ("learn: {leech_threshold: !!int 0x1}", True),
    ("learn: {leech_threshold: !!bool true}", True),
])
def test_native_report_scalar_tags(standalone, tmp_path, settings, valid):
    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text(settings)
    (folder / "chords.csv").write_text(_CHECK_HEADER + "cat,ct,,,1,,,\n")
    (tmp_path / "text.txt").write_text("cat")
    for args in [("check",), ("difficult",), ("analyze", "text.txt")]:
        result = run_native(standalone, tmp_path, *args, check=False)
        assert result.returncode == int(not valid), (args, result.stdout, result.stderr)
        assert ("[config.invalid]" in result.stdout + result.stderr) != valid


@pytest.mark.parametrize("length", [4300, 4301])
def test_native_check_json_integer_limit(standalone, tmp_path, length):
    from chordgen.check import run_check

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    dictionary = folder / "chords.csv"
    config.write_text(f"gen:\n  file: {dictionary}\n")
    dictionary.write_text(_CHECK_HEADER + "cat,ct,,,1,,,\n")
    progress = folder / "progress.json"
    raw = ('{"version":4,"note":' + json.dumps('"' + '1' * 4301)
           + ',"daily":{"date":"today","new_count":' + "1" * length + ',"review_count":0}}')
    progress.write_text(raw)
    expected = run_check(config, progress_path=progress)
    result = run_native(standalone, tmp_path, "check", check=False)
    assert result.returncode == int(expected.has_errors) == int(length > 4300)
    assert ("[progress.invalid]" in result.stdout) == expected.has_errors
    assert progress.read_text() == raw


@pytest.mark.parametrize("field", ["stability", "difficulty"])
@pytest.mark.parametrize("number", ["1" * 309, "9" * 309, "1" * 4300, "1" * 4301, "1e999"],
                         ids=["finite", "overflow", "max-digits", "too-many-digits", "float"])
def test_native_check_card_float_conversion(standalone, tmp_path, field, number):
    from chordgen.check import run_check

    folder = tmp_path / ".config/chordgen"
    folder.mkdir(parents=True)
    config = folder / "config.yaml"
    dictionary = folder / "chords.csv"
    config.write_text(f"gen:\n  file: {dictionary}\n")
    dictionary.write_text(_CHECK_HEADER + "cat,ct,,,1,,,\n")
    card = dict(card_id=1, state=2, step=None, stability=1, difficulty=2, due="2026-01-01", last_review=None)
    card[field] = "value"
    progress = folder / "progress.json"
    raw = json.dumps({"version": 4, "words": {"cat": {"card": card}}}).replace('"value"', number)
    progress.write_text(raw)
    expected = run_check(config, progress_path=progress)
    result = run_native(standalone, tmp_path, "check", check=False)
    assert result.returncode == int(expected.has_errors)
    for code in ("progress.invalid", "progress.card", "progress.legacy"):
        assert (f"[{code}]" in result.stdout) == any(f.code == code for f in expected.findings)
    assert progress.read_text() == raw
