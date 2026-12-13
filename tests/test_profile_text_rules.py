from gametrans.profiles import load_all_profiles, parse_profile
from gametrans.review_log import ReviewLog
from gametrans.textrules import TextRules




def _rules(**kw):
    p = parse_profile({"id": "x", **kw})
    return TextRules.from_profile(p)


def test_override_matches_ignoring_case_and_spacing():
    r = _rules(overrides={"SCHOOL LIFE": "ชีวิตนักเรียน"})
    assert r.override("SchoolLife") == "ชีวิตนักเรียน"
    assert r.override("school  life") == "ชีวิตนักเรียน"
    assert r.override("other") is None


def test_skip_and_ocr_fix():
    r = _rules(skip_patterns=[r"^PERSONA\s*5"], ocr_fixes={"THEIPHANTOMX": "THE PHANTOM X"})
    assert r.should_skip("PERSONA5 THE PHANTOM X")
    assert not r.should_skip("Start")
    assert r.fix("THEIPHANTOMX") == "THE PHANTOM X"


def test_invalid_skip_regex_is_ignored():
    assert not _rules(skip_patterns=["("]).should_skip("anything")


def test_shipped_game_profile_matches_its_window_and_has_rules():
    from gametrans.profiles import select_profile

    profiles = load_all_profiles("profiles")
    assert select_profile(profiles, "game.exe", "REC") == "rec"
    assert select_profile(profiles, "obs64.exe", "Recording - OBS") == "generic"
    assert profiles["rec"].overrides and profiles["rec"].skip_patterns


def test_review_log_is_off_by_default_and_dedupes(tmp_path):
    path = tmp_path / "r.jsonl"
    ReviewLog(str(path), enabled=False).record("a", "b", 0.1)
    assert not path.exists()
    log = ReviewLog(str(path), enabled=True)
    log.record("TheNew", "The New", 0.97)
    log.record("TheNew", "The New", 0.97)
    log.record("fine", "fine", 0.99)  # nothing to review
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1


def test_long_labels_match_approximately_but_short_ones_do_not():
    r = _rules(overrides={"The New Phantom Thieves Have Arrived!": "ok", "NEWS": "ข่าว"})
    assert r.override("The New Phantom lave Arrived!") == "ok"
    assert r.override("NEW") is None


def test_shipped_skip_patterns_skip_noise_but_not_dialogue():
    rules = TextRules.from_profile(load_all_profiles("profiles")["rec"])
    for noise in ("WED.3", "MON.", "PLACE HOL DER", "1000PP"[:4], "X5", "103/103"):
        assert rules.should_skip(noise), noise
    for text in ("No", "Buy?", "4 Dexterity", "My clothes... I seem to keep misplacing them..."):
        assert not rules.should_skip(text), text
