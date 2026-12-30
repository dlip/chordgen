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
