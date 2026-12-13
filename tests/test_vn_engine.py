"""Row joining, Thai wrapping, settings, cache cleanup and the LLM prompt."""
import json

import numpy as np

from gametrans.config import save_user_setting
from gametrans.ocr import box_colors, join_rows
from gametrans.store import Store
from gametrans.thai_wrap import wrappable
from gametrans.translate_llm import LlmTranslator, build_prompt


def _screen():
    return np.full((100, 600, 3), 30, np.uint8)


def test_words_on_one_panel_join_into_a_row():
    assert join_rows(_screen(), [(10, 20, 110, 50), (140, 21, 260, 50)]) == [(10, 20, 260, 50)]


def test_buttons_on_different_panels_stay_apart():
    image = _screen()
    image[:, 125:] = 200
    assert len(join_rows(image, [(10, 20, 110, 50), (140, 21, 260, 50)])) == 2


def test_a_border_line_between_words_keeps_them_apart():
    image = _screen()
    image[:, 122:127] = 220
    assert len(join_rows(image, [(10, 20, 110, 50), (140, 21, 260, 50)])) == 2


def test_box_colors_are_the_panel_and_the_text_in_rgb():
    image = _screen()
    image[:] = (40, 20, 10)  # BGR
    image[30:40, 20:80] = (0, 200, 250)
    bg, fg = box_colors(image, (10, 20, 100, 50))
    assert bg == (10, 20, 40)
    assert fg == (250, 200, 0)


def test_thai_gets_break_points_without_changing_the_words():
    text = "ฉันไม่อยากจะเชื่อเลยว่าคุณยังคงมองฉันแบบนั้น"
    wrapped = wrappable(text)
    assert "​" in wrapped
    assert wrapped.replace("​", "") == text


def test_saving_one_setting_keeps_the_others(tmp_path):
    path = tmp_path / "config.user.json"
    path.write_text(json.dumps({"display": {"mode": "B"}, "x": 1}), encoding="utf-8")
    save_user_setting("display.mirror_fps", 144, path)
    assert json.loads(path.read_text(encoding="utf-8")) == {"display": {"mode": "B", "mirror_fps": 144}, "x": 1}


def test_an_unreadable_settings_file_is_not_overwritten(tmp_path):
    path = tmp_path / "config.user.json"
    path.write_text("{broken", encoding="utf-8")
    save_user_setting("display.mirror_fps", 144, path)
    assert path.read_text(encoding="utf-8") == "{broken"


def test_untranslated_entries_from_the_cache_are_retried(tmp_path):
    from gametrans.translate_llm import rules_id

    cache = tmp_path / "cache.json"
    cache.write_text(json.dumps({"rules": rules_id(), "entries": {
        "Hello there": {"thai": "Hello there", "tier": 1, "final": True},
        "Yes": {"thai": "ใช่", "tier": 2, "final": True},
        "1000": {"thai": "1000", "tier": 0, "final": True},
    }}), encoding="utf-8")
    store = Store(tmp_path / "o.json", tmp_path / "g.json", cache)
    store.load()
    assert store.lookup("Hello there") is None
    assert store.lookup("Yes").thai == "ใช่"
    assert store.lookup("1000").thai == "1000"


def test_prompt_adds_hints_only_for_words_in_the_sentence():
    prompt = build_prompt("Stop, you pervert.", {"Yuna": "ยูนะ"})
    assert 'Translate "pervert" as' in prompt
    assert "Yuna" not in prompt
    assert '"cum"' not in build_prompt("The document is here.")
    assert prompt.endswith("Source Text:\nStop, you pervert.")


def test_missing_llm_files_mean_use_the_fallback(tmp_path):
    assert LlmTranslator(str(tmp_path / "no.exe"), str(tmp_path / "no.gguf")).start() is False


def test_longer_hint_replaces_the_word_inside_it():
    from gametrans.translate_llm import build_prompt

    prompt = build_prompt("I'm going to cum!")
    assert 'Translate "going to cum"' in prompt
    assert 'Translate "cum"' not in prompt


def test_earlier_dialogue_is_sent_as_answered_turns():
    from gametrans.translate_llm import build_messages

    context = [("Your breasts are so big...", "A"), ("Buy?", "B")]
    messages = build_messages("Can I touch them?", context=context)
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant", "user"]
    assert messages[1]["content"] == "A"
    assert messages[-1]["content"].endswith("Can I touch them?")


def test_labels_and_half_typed_copies_get_no_context():
    from gametrans.translate_llm import build_messages

    context = [("I have some free", "A")]
    assert len(build_messages("PURCHASE", context=context)) == 1
    assert len(build_messages("I have some free time.", context=context)) == 1


def test_scene_phrases_only_change_meaning_in_a_sex_scene():
    from gametrans.translate_llm import build_messages

    wanted = "ฉันจะเสร็จแล้ว"
    sexual = build_messages("I'm coming!", context=[("Don't stop touching me...", "A")])
    assert wanted in sexual[-1]["content"]
    dinner = build_messages("I'm coming!", context=[("Dinner is ready.", "A")])
    assert wanted not in dinner[-1]["content"]


def test_stacked_buttons_of_one_colour_are_not_wrapped_together():
    import numpy as np

    from gametrans.layout import OcrLine, merge_lines
    from gametrans.ocr import _break_above

    panel = (59, 43, 50)
    image = np.full((200, 400, 3), panel, np.uint8)
    image[90:100] = 180  # scenery showing between the two buttons
    boxes = [(100, 30, 300, 75), (120, 115, 280, 160)]
    assert _break_above(image, boxes, boxes[1])
    lines = [
        OcrLine(*box, text, 0.9, bg=panel[::-1], break_above=_break_above(image, boxes, box))
        for box, text in zip(boxes, ("USE ITEM", "REST"))
    ]
    assert [b.text for b in merge_lines(lines)] == ["USE ITEM", "REST"]
    image[90:100] = panel  # one panel: a wrapped sentence
    assert not _break_above(image, boxes, boxes[1])


def test_whole_line_curses_come_from_the_table():
    from gametrans.interjections import translate_interjection

    assert translate_interjection("Fuck you!") == "ไปตายซะมึง!"
    assert translate_interjection("F*ck...") == "แม่งเอ๊ย..."
    assert translate_interjection("Holy shit!") == "เชี่ยเอ๊ย!"
    assert translate_interjection("I want to fuck you.") is None


def test_scene_phrases_are_cached_per_scene(tmp_path):
    from gametrans.store import Store
    from gametrans.translate_llm import context_key

    assert context_key("I'm coming!", ["Dinner is ready."]) == "I'm coming!"
    assert context_key("I'm coming!", ["Touch me there..."]) != "I'm coming!"
    assert context_key("Hello there.", ["Touch me there..."]) == "Hello there."


def test_cache_made_under_other_rules_is_redone(tmp_path):
    import json

    from gametrans.store import Store

    paths = [tmp_path / n for n in ("o.json", "g.json", "c.json")]
    store = Store(*paths)
    store.put("Hello.", "A", tier=2, final=True)
    store.save()
    again = Store(*paths)
    again.load()
    assert again.lookup("Hello.").thai == "A"
    data = json.loads(paths[2].read_text(encoding="utf-8"))
    data["rules"] = "old"
    paths[2].write_text(json.dumps(data), encoding="utf-8")
    again.load()
    assert again.lookup("Hello.") is None
