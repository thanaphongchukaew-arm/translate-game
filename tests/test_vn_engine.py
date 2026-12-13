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


def test_language_level_changes_only_crude_words():
    from gametrans.interjections import translate_interjection
    from gametrans.translate_llm import build_prompt, cache_key

    assert translate_interjection("Shut the fuck up!") == "หุบปากไปเลยมึง!"
    assert translate_interjection("Shut the fuck up!", "polite") == "เงียบเดี๋ยวนี้นะ!"
    assert 'as "คนเลว"' in build_prompt("You bastard, give it back.", tone="polite")
    assert cache_key("Where are you going?", tone="polite") == "Where are you going?"
    assert cache_key("You bastard, give it back.", tone="polite") != "You bastard, give it back."


def test_male_speaker_and_game_terms_reach_the_prompt_and_the_key():
    from gametrans.translate_llm import build_messages, cache_key

    said = build_messages("I can do it myself.", speaker="m")[-1]["content"]
    assert "ผม" in said
    assert "ผม" not in build_messages("PURCHASE", speaker="m")[-1]["content"]
    assert cache_key("I can do it myself.", speaker="m") != "I can do it myself."
    assert cache_key("Ask Kan.", terms={"Kan": "x"}, game="rec") == "Ask Kan.  [rec]"


def test_name_tag_listed_in_the_profile_names_the_speaker():
    from types import SimpleNamespace

    from gametrans.pipeline import Pipeline

    pipe = Pipeline.__new__(Pipeline)
    pipe.active_profile = SimpleNamespace(speakers={"Kan": "m"})
    pipe._speaker_of = {}
    blocks = [SimpleNamespace(text="Kan", y1=10), SimpleNamespace(text="I can do it myself.", y1=80)]
    pipe._note_speakers(blocks)
    assert pipe._speaker_of == {"I can do it myself.": "m"}


def test_collected_lines_are_kept_once_without_cache_tags(tmp_path):
    from gametrans import testset

    path = tmp_path / "lines.json"
    testset.add("I'm coming!  [18+]  [rec]", "A", "A", path)
    testset.add("I'm coming!", "A", "B", path)
    assert testset.load(path) == [{"en": "I'm coming!", "got": "A", "want": "B"}]
    path.write_text("{broken", encoding="utf-8")
    try:
        testset.add("Hi.", "A", "B", path)
    except ValueError:
        pass
    assert path.read_text(encoding="utf-8") == "{broken"


def test_collect_button_saves_the_edited_line(tmp_path):
    from PySide6 import QtWidgets

    from gametrans import testset
    from gametrans.store import Store
    from gametrans.ui_manager import ManagerDialog

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841
    store = Store(*(tmp_path / n for n in ("o.json", "g.json", "c.json")))
    store.put("Get lost.  [ชาย]", "A", tier=2, final=True)
    dialog = ManagerDialog(store)
    dialog.testset_path = tmp_path / "lines.json"
    dialog.refresh()
    dialog.cache_table.setCurrentCell(0, 1)
    dialog.cache_table.item(0, 1).setText("B")
    dialog._on_collect()
    assert testset.load(dialog.testset_path) == [{"en": "Get lost.", "got": "A", "want": "B"}]


def test_a_second_copy_of_the_app_is_refused():
    import sys

    from gametrans.app import acquire_single_instance

    if sys.platform != "win32":
        return
    name = f"Local\\GameTranslatorTest-{id(object())}"
    assert acquire_single_instance(name)
    assert not acquire_single_instance(name)


def test_dark_scene_between_dark_buttons_still_separates_them():
    import numpy as np

    from gametrans.ocr import _break_above

    panel = (59, 43, 50)
    image = np.full((200, 400, 3), panel, np.uint8)
    image[90:100] = (40, 25, 30)  # a dim door, only a little off the panel
    boxes = [(100, 30, 300, 75), (120, 115, 280, 160)]
    assert _break_above(image, boxes, boxes[1])
    image[90:100] = (55, 40, 46)  # shading on the panel itself
    assert not _break_above(image, boxes, boxes[1])


def test_capital_labels_set_apart_are_not_one_sentence():
    from gametrans.layout import OcrLine, merge_lines

    def lines(a, b, gap):
        return [OcrLine(90, 600, 460, 630, a, 0.9), OcrLine(90, 630 + gap, 420, 660 + gap, b, 0.9)]

    assert len(merge_lines(lines("REQUIREMENTS MET", "SHOW PURCHASED", 24))) == 2
    assert len(merge_lines(lines("DISARMING", "PRESENCE", 5))) == 1
    assert len(merge_lines(lines("My clothes keep", "going missing.", 20))) == 1


def test_panel_lists_translations_only():
    from PySide6 import QtWidgets

    from gametrans.layout import Block
    from gametrans.pipeline import FrameResult, TranslatedBlock
    from gametrans.ui_second_screen import PanelWindow

    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    block = Block(1, 0, 0, 10, 10, "Hello.", 10, 0, 0, 0, 0)
    panel = PanelWindow()
    panel.on_frame(FrameResult(1, (TranslatedBlock(block, "Hello.", False),), 100, 100))
    panel.on_frame(FrameResult(2, (TranslatedBlock(block, "สวัสดี", True),), 100, 100))
    assert [panel.list_widget.item(i).text() for i in range(panel.list_widget.count())] == ["สวัสดี"]


def test_translation_page_follows_the_running_store(tmp_path, monkeypatch):
    from PySide6 import QtWidgets

    import gametrans.ui_main as ui_main

    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    class FakePipeline:
        def __init__(self, **_kw):
            from gametrans.store import Store

            self.store = Store(str(tmp_path / "o.json"), str(tmp_path / "g.json"), str(tmp_path / "c.json"))

        def start(self, _monitor):
            pass

        def stop(self):
            pass

    monkeypatch.setattr(ui_main, "Pipeline", FakePipeline)
    win = ui_main.MainWindow({
        "autostart": False, "run_in_tray": False,
        "text": {"overrides_path": str(tmp_path / "o.json"), "glossary_path": str(tmp_path / "g.json")},
        "cache": {"path": str(tmp_path / "c.json")},
    })
    win.mode_combo.setCurrentIndex(win.mode_combo.findData("C"))
    win._show_settings_page(1)  # opened before translation starts
    win._start()
    assert win._manager_dialog.store is win._pipeline.store
    running = win._pipeline.store
    win._stop()
    assert win._manager_dialog.store is not running


def test_labels_and_stat_changes_need_no_model():
    from gametrans.interjections import translate_interjection

    assert translate_interjection("Main Menu") == "เมนูหลัก"
    assert translate_interjection("Shame -2") == "ความอาย -2"
    assert translate_interjection("Lust +5") == "ความใคร่ +5"
    assert translate_interjection("Wait.") == "เดี๋ยว"  # speech, not the button "รอ"
    assert translate_interjection("Please wait for me") is None


def test_new_hints_leave_ordinary_sentences_alone():
    from gametrans.translate_llm import build_prompt

    for line in ("We made out a list of items.", "I unloaded on the dock all day.", "You creep around like a cat.",
                 "Can you make out what that sign says?", "The game crashed on my load.",
                 "Stop fooling around and get to work.", "There is a bulge in the wall."):
        assert 'Translate "' not in build_prompt(line), line


def test_saved_override_beats_the_built_in_tables(tmp_path):
    from gametrans.layout import Block
    from gametrans.pipeline import Pipeline
    from gametrans.store import Store

    store = Store(str(tmp_path / "o.json"), str(tmp_path / "g.json"), str(tmp_path / "c.json"))
    store.set_override("Fuck you!", "คำของฉัน")
    pipeline = Pipeline(cfg={}, on_frame=lambda f: None, on_status=lambda s: None, store=store)
    block = Block(1, 0, 0, 10, 10, "Fuck you!", 10, 0, 0, 0, 0)
    assert pipeline._translate_blocks([block], {}, 1.0)[0].thai == "คำของฉัน"


def test_phrase_tables_are_whole_line_only_and_follow_the_level():
    from gametrans import phrases
    from gametrans.interjections import translate_interjection

    assert translate_interjection("Good morning.") == "อรุณสวัสดิ์"
    assert translate_interjection("Are you sure?") == "แน่ใจเหรอ?"
    assert translate_interjection("Bedroom") == "ห้องนอน"
    assert translate_interjection("Good morning to all of you") is None
    assert translate_interjection("You jerk!", "raw") != translate_interjection("You jerk!", "polite")
    assert set(phrases.CRUDE["polite"]) <= set(phrases.LINES)
    # a table cannot know the speaker
    values = [*phrases.LINES.values(), *phrases.LABELS.values()]
    assert not [v for v in values if "ฉัน" in v or "ครับ" in v or "ค่ะ" in v]


def test_a_button_spelled_like_a_noise_is_not_read_as_the_noise():
    from gametrans.interjections import translate_interjection

    assert translate_interjection("Ring") == "แหวน"
    assert translate_interjection("Ring...") == "กริ๊ง..."
    assert translate_interjection("Heart Rate +5") == "ชีพจร +5"


def test_composed_vocabulary_is_whole_and_specific():
    from gametrans import composed, tones
    from gametrans.interjections import translate_interjection
    from gametrans.translate_llm import build_prompt

    assert translate_interjection("*giggles softly*") == "*หัวเราะคิกเบาๆ*"
    assert translate_interjection("*nodded*") == "*พยักหน้า*"
    assert translate_interjection("*dances wildly*") is None  # unknown adverb: the model's job
    assert translate_interjection("giggles") is None
    assert translate_interjection("Max Stamina +5") == "พลังกายสูงสุด +5"
    prompt = build_prompt("Stop licking her pussy.")
    assert 'Translate "licking her pussy"' in prompt and 'Translate "pussy"' not in prompt
    assert set(composed.MILDER_HINTS) <= set(composed.HINTS)
    assert not any("ควย" in a + b or "หี" in a + b for a, b in tones._HINTS.values())
    for line in ("Touch your screen to continue.", "Kiss my ring.", "He grabbed his bag."):
        assert 'Translate "' not in build_prompt(line), line


def test_dirty_talk_lines_follow_the_level_and_are_whole_lines():
    from gametrans.interjections import translate_interjection

    assert translate_interjection("Lick my pussy harder!") == "เลียหีแรงๆ!"
    assert translate_interjection("Suck my cock.") == "อมควยให้หน่อย"
    assert "ควย" not in translate_interjection("Suck my cock.", "polite")
    assert translate_interjection("Don't touch my tits.", "normal") == "อย่าสัมผัสหน้าอกนะ"
    assert translate_interjection("Lick my pussy and then leave.") is None
