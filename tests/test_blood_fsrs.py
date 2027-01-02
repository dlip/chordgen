"""Fixed-time differential and interoperability tests for native Blood FSRS."""

from __future__ import annotations

import importlib.metadata
import json
import math
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fsrs import Card, Rating

from chordgen.srs import make_scheduler

REPO_ROOT = Path(__file__).parents[1]
FIXTURE_PATH = REPO_ROOT / "tests/fixtures/fsrs_parity.json"

DRIVER_SOURCE = r'''namespace chordgen

priv fn decode_retention(value: std.json.Value) -> f64 fails { Invalid } {
    if value.as_str() is .Some(text) {
        match std.text.lower(text) {
            "nan" => { return std.f64.NAN },
            "inf" | "+inf" | "infinity" => { return std.f64.INFINITY },
            "-inf" | "-infinity" => { return std.f64.NEG_INFINITY },
            _ => { fail Invalid { message: "Unsupported retention string '$text'" } },
        }
    }
    let .Some(n) = value.as_f64() else {
        fail Invalid { message: "Retention must be numeric" }
    }
    n
}

priv fn run_driver() -> str needs { std.sys.Stdio, Libm } fails { Invalid, std.sys.IoError, std.Malformed, std.json.Bad } {
    let raw = std.sys.Stdio.read_all_bytes(1048576)?.to_str()?
    let req = std.json.Value.parse(raw)?
    let op = field(req, "op").as_str() ?? ""
    let absent = field(req, "absent").as_bool() ?? false
    let has_card = !absent
    let card_val = field(req, "card")
    let before = card_val.encode()
    let now_str = field(req, "now").as_str() ?? ""
    let result = try {
        let now = parse_utc_instant(now_str)?
        let opt_card: Option<std.json.Value> = if has_card { .Some(card_val.clone()) } else { .None }
        if op == "retrievability" {
            let r = fsrs_retrievability(opt_card, now)?
            "{\"ok\":true,\"retrievability\":${std.json.encode(r)}}"
        } else if op == "review" {
            let rating_code = field(req, "rating").as_i64() ?? -999
            let rating = fsrs_rating(rating_code)?
            let settings_obj = field(req, "settings")
            let settings = if settings_obj.is_object() {
                let ls = field(settings_obj, "learning_steps").as_i64() ?? 5
                let rs = field(settings_obj, "relearn_steps").as_i64() ?? 2
                let tr = decode_retention(field(settings_obj, "target_retention"))?
                FsrsSettings { learning_steps: ls, relearn_steps: rs, target_retention: tr }
            } else {
                FsrsSettings {}
            }
            let updated = fsrs_review(opt_card, rating, now, settings)?
            let r_after = fsrs_retrievability(.Some(updated.clone()), now)?
            let due_str = field(updated, "due").as_str() ?? ""
            let due_time = parse_utc_instant(due_str)?
            let r_at_due = fsrs_retrievability(.Some(updated.clone()), due_time)?
            "{\"ok\":true,\"card\":${updated.encode()},\"retrievability_after\":${std.json.encode(r_after)},\"retrievability_at_due\":${std.json.encode(r_at_due)}}"
        } else {
            fail Invalid { message: "Unknown driver op '$op'" }
        }
    } catch {
        Invalid { message } => {
            let unchanged = if card_val.encode() == before { "true" } else { "false" }
            "{\"ok\":false,\"error\":${std.json.encode(message)},\"input_unchanged\":$unchanged}"
        },
    }
    result
}

pub fn main() -> u8 {
    provide { std.sys.Host, Libm } {
        let out = try {
            run_driver()?
        } catch {
            Invalid { message } => "{\"ok\":false,\"error\":${std.json.encode(message)}}",
            _ => "{\"ok\":false,\"error\":\"driver error\"}",
        }
        let _ = try { std.sys.Stdio.write_out("$out\n")? } catch { _ => {} }
        0
    }
}
'''


def _assert_close(actual: float, expected: float, tol: float = 1e-9) -> None:
    assert math.isfinite(actual) and math.isfinite(expected)
    assert math.isclose(actual, expected, rel_tol=tol, abs_tol=tol), (
        f"Expected {expected!r}, got {actual!r} (diff={abs(actual - expected)!r})"
    )


def _assert_card_matches(actual: dict, expected: dict, tol: float = 1e-9) -> None:
    assert set(actual.keys()) == set(expected.keys())
    for key, exp_val in expected.items():
        act_val = actual[key]
        if key in ("stability", "difficulty") and exp_val is not None:
            assert isinstance(act_val, (int, float)) and not isinstance(act_val, bool)
            _assert_close(float(act_val), float(exp_val), tol=tol)
        else:
            assert type(act_val) is type(exp_val) and act_val == exp_val, (
                f"Field {key!r}: expected {exp_val!r}, got {act_val!r}"
            )


@pytest.fixture(scope="module")
def fixture_data() -> dict:
    return json.loads(FIXTURE_PATH.read_text())


@pytest.fixture(scope="module")
def fsrs_driver(tmp_path_factory) -> Path:
    if not shutil.which("blood"):
        pytest.skip("Blood toolchain unavailable")
    root = tmp_path_factory.mktemp("fsrs-driver")
    blood_copy = root / "blood"
    shutil.copytree(REPO_ROOT / "blood", blood_copy)
    cli_path = blood_copy / "src/cli.blood"
    cli_text = cli_path.read_text()
    assert "pub fn main() -> u8 {" in cli_text
    cli_path.write_text(cli_text.replace("pub fn main() -> u8 {", "priv fn cli_main() -> u8 {", 1))
    (blood_copy / "src/fsrs_driver.blood").write_text(DRIVER_SOURCE)
    binary = root / "fsrs-driver"
    subprocess.run(
        ["blood", "--frozen", "build", "--release", "-o", str(binary)],
        cwd=blood_copy,
        check=True,
    )
    return binary


def _call_driver(driver: Path, payload: dict) -> dict:
    proc = subprocess.run(
        [str(driver)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def test_fixture_matches_pinned_fsrs_oracle(fixture_data: dict) -> None:
    assert importlib.metadata.version("fsrs") == "6.3.1"
    assert fixture_data["oracle_version"] == "6.3.1"
    for case in fixture_data["cases"]:
        cfg = case["settings"]
        sched = make_scheduler(
            learning_steps=cfg["learning_steps"],
            relearn_steps=cfg["relearn_steps"],
            target_retention=cfg["target_retention"],
        )
        now = datetime.fromisoformat(case["now"])
        if case["absent"]:
            card = Card(card_id=int(now.timestamp() * 1000), due=now)
        else:
            card = Card.from_dict(case["card"])
        r_before = float(sched.get_card_retrievability(card, now))
        updated, _ = sched.review_card(card, Rating(case["rating"]), review_datetime=now)
        r_after = float(sched.get_card_retrievability(updated, now))
        r_at_due = float(sched.get_card_retrievability(updated, updated.due))
        expected = dict(case["expected_card"])
        expected_core = {
            k: expected[k]
            for k in ("card_id", "state", "step", "stability", "difficulty", "due", "last_review")
        }
        _assert_card_matches(updated.to_dict(), expected_core, tol=1e-12)
        _assert_close(r_before, case["expected_retrievability_before"], tol=1e-12)
        _assert_close(r_after, case["expected_retrievability_after"], tol=1e-12)
        _assert_close(r_at_due, case["expected_retrievability_at_due"], tol=1e-12)


def test_blood_fsrs_matches_fixture_and_oracle(fsrs_driver: Path, fixture_data: dict) -> None:
    for case in fixture_data["cases"]:
        ret_res = _call_driver(
            fsrs_driver,
            {
                "op": "retrievability",
                "absent": case["absent"],
                "card": case["card"],
                "now": case["now"],
            },
        )
        assert ret_res["ok"], f"{case['name']}: {ret_res}"
        _assert_close(ret_res["retrievability"], case["expected_retrievability_before"])

        rev_res = _call_driver(
            fsrs_driver,
            {
                "op": "review",
                "absent": case["absent"],
                "card": case["card"],
                "rating": case["rating"],
                "now": case["now"],
                "settings": case["settings"],
            },
        )
        assert rev_res["ok"], f"{case['name']}: {rev_res}"
        _assert_card_matches(rev_res["card"], case["expected_card"])
        _assert_close(rev_res["retrievability_after"], case["expected_retrievability_after"])
        _assert_close(rev_res["retrievability_at_due"], case["expected_retrievability_at_due"])

        # Every native result must load cleanly via Python's Card.from_dict().
        py_card = Card.from_dict(rev_res["card"])
        assert py_card.card_id == case["expected_card"]["card_id"]
        assert py_card.state.value == case["expected_card"]["state"]
        assert py_card.step == case["expected_card"]["step"]
        assert py_card.due.isoformat() == case["expected_card"]["due"]
        assert (py_card.last_review.isoformat() if py_card.last_review else None) == (
            case["expected_card"]["last_review"]
        )


def test_blood_fsrs_rejects_invalid_inputs_unchanged(fsrs_driver: Path, fixture_data: dict) -> None:
    for case in fixture_data["invalid_cases"]:
        payload = {
            "op": "review",
            "absent": case["absent"],
            "card": case["card"],
            "rating": case["rating"],
            "now": case["now"],
        }
        if "settings" in case:
            payload["settings"] = case["settings"]
        res = _call_driver(fsrs_driver, payload)
        assert not res["ok"], f"Expected failure for {case['name']}, got {res}"
        assert res["error"]
        assert res["input_unchanged"] is True

        # Retrievability must also reject malformed cards and invalid review times.
        if not case["name"].startswith(("unsupported_rating_", "retention_", "date_overflow_")):
            ret_res = _call_driver(
                fsrs_driver,
                {
                    "op": "retrievability",
                    "absent": case["absent"],
                    "card": case["card"],
                    "now": case["now"],
                },
            )
            assert not ret_res["ok"], f"Expected retrievability failure for {case['name']}, got {ret_res}"
            assert ret_res["error"]
            assert ret_res["input_unchanged"] is True

    # Overflowing JSON stability literal (1e999 -> non-finite f64) rejects cleanly.
    raw_req = (
        '{"op":"review","absent":false,'
        '"card":{"card_id":7,"state":2,"step":null,"stability":1e999,"difficulty":1.0,'
        '"due":"2026-01-02T00:00:00Z","last_review":"2026-01-01T00:00:00Z"},'
        '"rating":3,"now":"2026-01-10T00:00:00Z"}'
    )
    proc = subprocess.run(
        [str(fsrs_driver)],
        input=raw_req,
        capture_output=True,
        text=True,
        check=True,
    )
    res = json.loads(proc.stdout)
    assert not res["ok"]
    assert res["input_unchanged"] is True


def test_bidirectional_card_from_dict_continuation(fsrs_driver: Path) -> None:
    sched = make_scheduler(learning_steps=5, relearn_steps=2, target_retention=0.9)
    settings = {"learning_steps": 5, "relearn_steps": 2, "target_retention": 0.9}

    # Direction 1: Blood -> Python Card.from_dict -> Blood -> Python Card.from_dict
    t0 = datetime(2026, 2, 1, 9, 0, 0, 123456, tzinfo=timezone.utc)
    oracle = Card(card_id=int(t0.timestamp() * 1000), due=t0)
    blood_card = None

    # 3 steps in Blood from absent card
    for i, rating in enumerate((Rating.Good, Rating.Hard, Rating.Good)):
        t = t0 + timedelta(seconds=15 * i)
        oracle, _ = sched.review_card(oracle, rating, review_datetime=t)
        res = _call_driver(
            fsrs_driver,
            {
                "op": "review",
                "absent": blood_card is None,
                "card": blood_card,
                "rating": int(rating),
                "now": t.isoformat(),
                "settings": settings,
            },
        )
        assert res["ok"], res
        blood_card = res["card"]
        _assert_card_matches(blood_card, oracle.to_dict())

    # Continue in Python via Card.from_dict (graduate, overdue review, lapse, relearning)
    py_card = Card.from_dict(blood_card)
    py_steps = [
        (t0 + timedelta(seconds=45), Rating.Good),
        (t0 + timedelta(seconds=60), Rating.Good),
        (t0 + timedelta(seconds=75), Rating.Good),  # graduates to Review
        (t0 + timedelta(days=10), Rating.Good),     # overdue review
        (t0 + timedelta(days=40), Rating.Again),    # lapse to Relearning step 0
    ]
    for t, rating in py_steps:
        oracle, _ = sched.review_card(oracle, rating, review_datetime=t)
        py_card, _ = sched.review_card(py_card, rating, review_datetime=t)
        _assert_card_matches(py_card.to_dict(), oracle.to_dict())

    # Hand back to Blood with extra unknown fields and re-graduate
    handed = py_card.to_dict()
    handed["custom_meta"] = {"origin": "python", "flags": [True, None, 7]}
    for dt_offset, rating in (
        (timedelta(days=40, seconds=60), Rating.Good),
        (timedelta(days=40, seconds=120), Rating.Good),
        (timedelta(days=45), Rating.Hard),
    ):
        t = t0 + dt_offset
        oracle, _ = sched.review_card(oracle, rating, review_datetime=t)
        res = _call_driver(
            fsrs_driver,
            {
                "op": "review",
                "absent": False,
                "card": handed,
                "rating": int(rating),
                "now": t.isoformat(),
                "settings": settings,
            },
        )
        assert res["ok"], res
        handed = res["card"]
        assert handed["custom_meta"] == {"origin": "python", "flags": [True, None, 7]}
        expected = oracle.to_dict()
        expected["custom_meta"] = {"origin": "python", "flags": [True, None, 7]}
        _assert_card_matches(handed, expected)

    final_py = Card.from_dict(handed)
    _assert_card_matches(final_py.to_dict(), oracle.to_dict())

    # Direction 2: Python (large integer ID + unknown fields) -> Blood -> Python
    large_id = 999999999999999999999999999999
    t1 = datetime(2026, 3, 1, 10, 0, 0, tzinfo=timezone.utc)
    oracle2 = Card(card_id=large_id, due=t1)
    py_start = Card(card_id=large_id, due=t1)
    oracle2, _ = sched.review_card(oracle2, Rating.Good, review_datetime=t1)
    py_start, _ = sched.review_card(py_start, Rating.Good, review_datetime=t1)

    payload_card = py_start.to_dict()
    payload_card["extra_note"] = "preserved"
    payload_card["extra_list"] = [1, "two", {"three": 3}]

    for step_idx in range(1, 5):
        t = t1 + timedelta(seconds=10 * step_idx)
        oracle2, _ = sched.review_card(oracle2, Rating.Good, review_datetime=t)
        res = _call_driver(
            fsrs_driver,
            {
                "op": "review",
                "absent": False,
                "card": payload_card,
                "rating": int(Rating.Good),
                "now": t.isoformat(),
                "settings": settings,
            },
        )
        assert res["ok"], res
        payload_card = res["card"]
        assert payload_card["card_id"] == large_id
        assert payload_card["extra_note"] == "preserved"
        assert payload_card["extra_list"] == [1, "two", {"three": 3}]

    # Load Blood JSON with large ID and unknown fields directly into Python Card.from_dict
    resumed_py = Card.from_dict(payload_card)
    assert resumed_py.card_id == large_id
    t_next = t1 + timedelta(days=5)
    oracle2, _ = sched.review_card(oracle2, Rating.Good, review_datetime=t_next)
    resumed_py, _ = sched.review_card(resumed_py, Rating.Good, review_datetime=t_next)
    _assert_card_matches(resumed_py.to_dict(), oracle2.to_dict())


def test_blood_fsrs_half_integer_interval_boundaries_and_neighbors(fsrs_driver: Path) -> None:
    t0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    # Reviewer's exact 18.5 boundary at retention 0.731 across -5..+5 ULPs.
    sched_731 = make_scheduler(learning_steps=5, relearn_steps=2, target_retention=0.731)
    s_base = 2.7356318897679843
    for k in range(-5, 6):
        s = s_base
        for _ in range(abs(k)):
            s = math.nextafter(s, math.inf if k > 0 else -math.inf)
        card_dict = {
            "card_id": 1,
            "state": 2,
            "step": None,
            "stability": s,
            "difficulty": 5.0,
            "due": t0.isoformat(),
            "last_review": t0.isoformat(),
        }
        oracle, _ = sched_731.review_card(Card.from_dict(card_dict), Rating.Good, review_datetime=t0)
        res = _call_driver(
            fsrs_driver,
            {
                "op": "review",
                "absent": False,
                "card": card_dict,
                "rating": int(Rating.Good),
                "now": t0.isoformat(),
                "settings": {"learning_steps": 5, "relearn_steps": 2, "target_retention": 0.731},
            },
        )
        assert res["ok"], res
        _assert_card_matches(res["card"], oracle.to_dict())

    # General sweep across retentions and half-integer intervals (-1, 0, +1 ULP),
    # including host-libm boundary cases from independent review and QA.
    for retention, stability, difficulty, review_dt, expected_due in (
        (0.9, 21.44, 6.510074397818479, t0 + timedelta(days=1), "2026-01-26T00:00:00+00:00"),
        (0.70142, 2.6766218291834756, 5.0, t0, "2026-01-25T00:00:00+00:00"),
        (0.70142, 3.3321210526569796, 5.0, t0, "2026-01-31T00:00:00+00:00"),
    ):
        sched_case = make_scheduler(learning_steps=5, relearn_steps=2, target_retention=retention)
        card_dict = {
            "card_id": 1,
            "state": 2,
            "step": None,
            "stability": stability,
            "difficulty": difficulty,
            "due": t0.isoformat(),
            "last_review": t0.isoformat(),
        }
        oracle, _ = sched_case.review_card(Card.from_dict(card_dict), Rating.Good, review_datetime=review_dt)
        assert oracle.due.isoformat() == expected_due
        res = _call_driver(
            fsrs_driver,
            {
                "op": "review",
                "absent": False,
                "card": card_dict,
                "rating": int(Rating.Good),
                "now": review_dt.isoformat(),
                "settings": {"learning_steps": 5, "relearn_steps": 2, "target_retention": retention},
            },
        )
        assert res["ok"], res
        _assert_card_matches(res["card"], oracle.to_dict())

    retentions = (0.70, 0.70142, 0.72042, 0.731, 0.73163, 0.73446, 0.77556, 0.79657, 0.847, 0.90, 0.95)
    targets = (2.5, 3.5, 18.5, 24.5, 30.5)
    for retention in retentions:
        sched = make_scheduler(learning_steps=5, relearn_steps=2, target_retention=retention)
        mult = (retention ** (1.0 / sched._DECAY) - 1.0) / sched._FACTOR
        for target in targets:
            s_center = target / mult
            if s_center <= 2.13:
                # Below ~2.121 short_term_stability(Good) increases stability;
                # above it, same-day Good preserves stability verbatim.
                continue
            for delta in (-1, 0, 1):
                s = (
                    s_center
                    if delta == 0
                    else math.nextafter(s_center, math.inf if delta > 0 else -math.inf)
                )
                card_dict = {
                    "card_id": 1,
                    "state": 2,
                    "step": None,
                    "stability": s,
                    "difficulty": 5.0,
                    "due": t0.isoformat(),
                    "last_review": t0.isoformat(),
                }
                oracle, _ = sched.review_card(Card.from_dict(card_dict), Rating.Good, review_datetime=t0)
                res = _call_driver(
                    fsrs_driver,
                    {
                        "op": "review",
                        "absent": False,
                        "card": card_dict,
                        "rating": int(Rating.Good),
                        "now": t0.isoformat(),
                        "settings": {"learning_steps": 5, "relearn_steps": 2, "target_retention": retention},
                    },
                )
                assert res["ok"], res
                _assert_card_matches(res["card"], oracle.to_dict())


def test_blood_fsrs_python_isoformat_fractional_offsets(fsrs_driver: Path) -> None:
    sched = make_scheduler(learning_steps=5, relearn_steps=2, target_retention=0.9)
    offsets = (
        timedelta(seconds=30, microseconds=1),
        timedelta(seconds=-30, microseconds=-1),
        timedelta(seconds=1, microseconds=1),
        timedelta(hours=1, microseconds=1),
        timedelta(hours=5, minutes=30, seconds=15, microseconds=123456),
        timedelta(hours=-23, minutes=-59, seconds=-59, microseconds=-999999),
    )
    for idx, off in enumerate(offsets, start=1):
        tz = timezone(off)
        last_local = datetime(2026, 1, 1, 12, 0, 0, tzinfo=tz)
        due_local = datetime(2026, 1, 6, 12, 0, 0, tzinfo=tz)
        card_dict = {
            "card_id": 7000 + idx,
            "state": 2,
            "step": None,
            "stability": 5.0,
            "difficulty": 4.0,
            "due": due_local.isoformat(),
            "last_review": last_local.isoformat(),
        }
        last_utc = last_local.astimezone(timezone.utc)
        for review_utc in (
            last_utc + timedelta(days=1) - timedelta(microseconds=1),
            last_utc + timedelta(days=1),
        ):
            py_card = Card.from_dict(card_dict)
            expected_r = float(sched.get_card_retrievability(py_card, review_utc))
            oracle, _ = sched.review_card(py_card, Rating.Good, review_datetime=review_utc)

            ret_res = _call_driver(
                fsrs_driver,
                {
                    "op": "retrievability",
                    "absent": False,
                    "card": card_dict,
                    "now": review_utc.isoformat(),
                },
            )
            assert ret_res["ok"], f"offset={off}: {ret_res}"
            _assert_close(ret_res["retrievability"], expected_r)

            rev_res = _call_driver(
                fsrs_driver,
                {
                    "op": "review",
                    "absent": False,
                    "card": card_dict,
                    "rating": int(Rating.Good),
                    "now": review_utc.isoformat(),
                    "settings": {"learning_steps": 5, "relearn_steps": 2, "target_retention": 0.9},
                },
            )
            assert rev_res["ok"], f"offset={off}: {rev_res}"
            _assert_card_matches(rev_res["card"], oracle.to_dict())
            assert Card.from_dict(rev_res["card"]).due == oracle.due

    # Signed subsecond-only card offsets (+/-00:00:00.000001) mirror Python 3.11 Card.from_dict as UTC.
    t_mid = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    for sign in (1, -1):
        sub_iso = t_mid.replace(tzinfo=timezone(timedelta(microseconds=sign))).isoformat()
        sub_card = {
            "card_id": 7100 + (1 if sign > 0 else 2),
            "state": 2,
            "step": None,
            "stability": 5.0,
            "difficulty": 5.0,
            "due": sub_iso,
            "last_review": sub_iso,
        }
        for review_utc in (
            t_mid + timedelta(days=1) - timedelta(microseconds=1),
            t_mid + timedelta(days=1),
        ):
            py_card = Card.from_dict(sub_card)
            expected_r = float(sched.get_card_retrievability(py_card, review_utc))
            oracle, _ = sched.review_card(py_card, Rating.Good, review_datetime=review_utc)

            ret_res = _call_driver(
                fsrs_driver,
                {
                    "op": "retrievability",
                    "absent": False,
                    "card": sub_card,
                    "now": review_utc.isoformat(),
                },
            )
            assert ret_res["ok"], ret_res
            _assert_close(ret_res["retrievability"], expected_r)

            rev_res = _call_driver(
                fsrs_driver,
                {
                    "op": "review",
                    "absent": False,
                    "card": sub_card,
                    "rating": int(Rating.Good),
                    "now": review_utc.isoformat(),
                    "settings": {"learning_steps": 5, "relearn_steps": 2, "target_retention": 0.9},
                },
            )
            assert rev_res["ok"], rev_res
            _assert_card_matches(rev_res["card"], oracle.to_dict())

    # Strict UTC review instant validation rejects nonzero sub-microsecond offset digits despite truncation.
    for bad_now in (
        "2026-01-01T00:00:00+00:00:00.0000001",
        "2026-01-01T00:00:00-00:00:00.0000001",
        "2026-01-01T00:00:00+00:00:00.000001",
        "2026-01-01T00:00:00-00:00:00.000001",
    ):
        for op in ("review", "retrievability"):
            res = _call_driver(
                fsrs_driver,
                {
                    "op": op,
                    "absent": True,
                    "card": None,
                    "rating": 3,
                    "now": bad_now,
                },
            )
            assert not res["ok"], f"Expected rejection for {op} at {bad_now}: {res}"
            assert res["input_unchanged"] is True


def test_fsrs_module_is_pure_without_clock_or_io_effects() -> None:
    source = (REPO_ROOT / "blood/src/fsrs.blood").read_text()
    for forbidden in ("std.sys.Clock", "std.sys.Fs", "std.sys.Stdio", "std.sys.Process", "std.time.wall_ns", "std.Unsafe"):
        assert forbidden not in source
