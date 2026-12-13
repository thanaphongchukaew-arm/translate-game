"""Fixes for misreads and non-text found on the visual-novel screenshots."""
import numpy as np
import pytest

from gametrans.layout import OcrLine, merge_lines
from gametrans.ocr_post import clean_text
from gametrans.pipeline import _frame_signature, _same_frame
from gametrans.textprep import prepare


@pytest.mark.parametrize("raw,fixed", [
    ("PLATINUM = S00, DIAMOND = 1000", "PLATINUM = 800, DIAMOND = 1000"),
    ("PLATINUM = S0O", "PLATINUM = 800"),
    ("Soo cute", "Soo cute"),
    ("anythin9", "anything"),
])
def test_clean_text(raw, fixed):
    assert clean_text(raw) == fixed


@pytest.mark.parametrize("text", ["1000PP", "6,160P", "103/103", "X11", "50G", "Ts", "SE", "HE", "xo", "A", "AU"])
def test_amounts_and_fragments_are_not_translated(text):
    assert prepare(text, {}).skip


@pytest.mark.parametrize("text", ["NO", "Ok", "Go!", "YES", "Ah...", "I'm up", "2 potions", "Kan"])
def test_short_words_are_translated(text):
    assert not prepare(text, {}).skip


def test_amount_keeps_its_case_in_an_all_caps_label():
    p = prepare("BALANCE: 6,160P", {})
    assert p.restore(p.text) == "Balance: 6,160P"


def test_ellipsis_character_becomes_three_dots():
    assert clean_text("Wait… what") == "Wait... what"


def test_name_tag_set_apart_is_not_part_of_the_dialogue():
    name = OcrLine(110, 430, 280, 470, "Marie", 0.99, bg=(0, 0, 0), fg=(255, 255, 255))
    line = OcrLine(120, 492, 1000, 532, "You pervert! Get out of my", 0.99, bg=(0, 0, 0), fg=(255, 255, 255))
    wrapped = OcrLine(120, 538, 900, 578, "room right now.", 0.99, bg=(0, 0, 0), fg=(255, 255, 255))
    blocks = merge_lines([name, line, wrapped])
    assert [b.text for b in blocks] == ["Marie", "You pervert! Get out of my\nroom right now."]


def test_a_single_typed_period_counts_as_a_screen_change():
    before = np.zeros((1080, 1920, 3), np.uint8)
    for x, y in ((901, 801), (902, 802), (903, 803), (500, 500)):
        after = before.copy()
        after[y:y + 4, x:x + 4] = 255
        assert not _same_frame(_frame_signature(before), _frame_signature(after))
    assert _same_frame(_frame_signature(before), _frame_signature(before.copy()))


def test_a_resolution_change_counts_as_a_screen_change():
    small = _frame_signature(np.zeros((720, 1280, 3), np.uint8))
    large = _frame_signature(np.zeros((1080, 1920, 3), np.uint8))
    assert not _same_frame(small, large)


def test_moans_are_translated_from_the_table_and_not_respelled():
    from gametrans.interjections import translate_interjection
    from gametrans.ocr_post import clean_text

    assert clean_text("Haah... haah...") == "Haah... haah..."
    for text in ("Mm...", "Uh...", "Ha...", "Eh?", "Nnh...", "A-ah!"):
        assert translate_interjection(text), text
    assert translate_interjection("Haah... haah...") == "ฮ้า... ฮ้า..."
    for text in ("No.", "Oh no", "Human", "Home", "Ham", "PURCHASE", "Ah, I see."):
        assert translate_interjection(text) is None, text


def test_censored_words_are_spelled_out_for_the_model():
    from gametrans.translate_llm import uncensor

    assert uncensor("F*ck, your p*ssy.") == "fuck, your pussy."
    assert uncensor("5 * 4 = 20") == "5 * 4 = 20"
