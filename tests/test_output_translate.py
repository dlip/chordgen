"""Tests for the ``translate_keys`` / ``translate_chord`` error paths.

Both the QMK and Kanata emitters refuse to silently drop a key they
can't map: QMK raises on a non-alphanumeric key with no configured
code, and Kanata raises on any key missing from the resolved source map.
"""

from __future__ import annotations

from string import ascii_lowercase

import pytest

from chordgen.chord import Chord
from chordgen.config import Config
from chordgen.output.qmk import QmkOutput


def _chord(word: str, chord_str: str) -> Chord:
    return {
        "word": word,
        "chord": chord_str,
        "category": "",
        "frequency": "5.00",
        "alt1": "",
        "alt2": "",
        "alt3": "",
        "options": None,
    }


def test_qmk_translate_keys_maps_alnum_and_configured_codes():
    out = QmkOutput()
    # ``'`` resolves via the built-in qmk_key_codes table; ``a`` falls
    # through to the generic KC_A path.
    assert out.translate_keys("a") == ["KC_SFT_A"]
    assert out.translate_keys("'") == ["KC_QUOT"]


def test_qmk_translate_keys_raises_on_unknown_symbol():
    out = QmkOutput()
    with pytest.raises(Exception) as exc:
        out.translate_keys("!")
    assert "!" in str(exc.value)


def test_kanata_default_only_resolves_lowercase_ascii():
    config = Config()
    out = config.exporter("kanata")
    assert out.translate_chord(ascii_lowercase) == list(ascii_lowercase)
    for key in ";A1é":
        with pytest.raises(ValueError, match=repr(key)):
            out.translate_chord("c" + key)
    assert config.output.kanata.key_mapping == {}


@pytest.mark.parametrize("keyboard", [
    {"standard": {"layout": "colemak"}},
    {"standard": {"layout": "custom", "custom_layout_name": "qwerty",
                  "custom_layout": ["_qwertyuiop_", "_asdfghjkl;_", "_zxcvbnm,./_", "____"]}},
    {"type": "directional"},
])
def test_kanata_requires_explicit_mapping_off_qwerty(keyboard, tmp_path):
    config = Config.model_validate({"gen": {"keyboard": keyboard}})
    config.output.kanata.file = tmp_path / "keys.kbd"
    cat = _chord("cat", "ct")
    cat["alt1"] = "cats"
    with pytest.raises(ValueError, match="'c'"):
        config.exporter("kanata").output([cat])
    assert not config.output.kanata.file.exists()
    config.output.kanata.key_mapping = {"c": "x", "t": "y"}
    config.exporter("kanata").output([cat])
    assert "(prtsc lalt x y) (macro c a t s spc) 100 first-release ()" in (
        config.output.kanata.file.read_text()
    )
