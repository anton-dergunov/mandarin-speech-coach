import json
import subprocess
import threading
from typing import Any

import follow_up
import joined
import numpy as np
import pytest
import record as recorder
from hearing import as_written, repeated
from sounds import tone

from mandarin_speech_coach.errors import VoiceError
from mandarin_speech_coach.reference import RATE, SLOW_VOICES, References

KORE, CHARON = recorder.VOICES
SOUND = (tone(1, rate=RATE) * 32_767).astype(np.int16)
PHRASES = ["你好", "谢谢", "再见"]


@pytest.mark.parametrize(
    ("phrase", "heard"),
    [
        ("他在家", "她在家。"),
        ("今天是五月六号", "今天是5月6号。"),
        ("三点半", "3:30"),
        ("我有两个女儿", "我有2个女儿"),
        ("一百一十块", "110块"),
        ("二零二六年", "2026年"),
        ("我今年十五岁", "我今年15岁"),
        ("我有一点儿累", "我有一点累"),
        ("看看", "看看"),
        ("他一定不去", "他一定不去！"),
    ],
)
def test_the_same_sounds_count_as_heard(phrase, heard):
    assert as_written(phrase, heard)


@pytest.mark.parametrize(
    ("phrase", "heard"),
    [
        ("你好", "你好啊"),
        ("我很好", "我好"),
        ("买东西", "卖东西"),
        ("七", "吃"),
        ("我的女儿", "我的女"),
        ("你好", "hello"),
        ("你好", ""),
    ],
)
def test_other_sounds_or_tones_do_not(phrase, heard):
    assert not as_written(phrase, heard)


@pytest.mark.parametrize(
    ("phrase", "heard", "twice"),
    [
        ("水果", "水果，水果。", True),
        ("鱼", "雨，雨。", False),  # another tone
        ("鱼", "鱼，鱼，鱼。", True),
        ("看看", "看看。", False),
        ("谢谢", "谢谢，谢谢！", True),
        ("妈妈", "妈妈妈妈", True),
        ("水果", "水果，好吃。", False),
        ("水果", "水果，水。", False),
        ("水果", "", False),
    ],
)
def test_a_phrase_said_twice_is_told_from_other_faults(phrase, heard, twice):
    assert repeated(phrase, heard) == twice


class Studio:
    """Google and the recognizer. Without a plan every phrase is said well."""

    def __init__(self, folder, phrases=PHRASES):
        self.folder, self.phrases = folder, phrases
        self.asked: list[tuple[str, str]] = []
        self.answers: dict[str, list[object]] = {}
        """For a phrase, one after another: what is heard in it, a sound, or an error."""
        self.waits: list[float] = []
        self._heard: dict[bytes, str] = {}
        self._level = 0
        self._lock = threading.Lock()

    def takes(self):
        return recorder.Takes(self.folder / "takes", self.folder / "store", self.phrases)

    def speak(self, phrase, syllables, voice):
        self.asked.append((phrase, voice.id))
        plan = self.answers.get(phrase) if voice is KORE else None
        answer: Any = plan.pop(0) if plan else phrase
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, np.ndarray):
            return answer
        with self._lock:
            self._level += 1  # so that each take can be told from the others
            level = self._level
        sound = SOUND.copy()
        sound[0] = level
        self._heard[sound.tobytes()] = answer
        return sound

    def hear(self, files):
        return {id: self._heard[recorder.read(file).tobytes()] for id, file in files.items()}

    def run(self, limit=1.0):
        takes = self.takes()
        reason = recorder.record(
            takes, limit, self.speak, self.hear, sleep=self.waits.append, say=lambda _: None
        )
        return takes, reason


@pytest.fixture
def studio(tmp_path):
    return Studio(tmp_path)


def test_every_phrase_reaches_the_app_in_both_voices(studio):
    takes, reason = studio.run()

    assert reason is None
    assert sorted(studio.asked) == sorted((p, v.id) for p in PHRASES for v in (KORE, CHARON))
    store = References(studio.folder / "store", studio.speak)
    assert store.get("你好", KORE).voice == KORE.id
    assert store.get("你好", CHARON).voice == CHARON.id
    assert len(studio.asked) == 6  # both were there


def test_slow_takes_do_not_mix_with_the_clear_ones(studio):
    clear, _ = studio.run()
    slow = recorder.Takes(studio.folder / "slow", studio.folder / "store", PHRASES, SLOW_VOICES)
    assert not any(slow.stored(one, voice) for one in PHRASES for voice in SLOW_VOICES)
    assert slow.spent == 0

    recorder.record(slow, 1.0, studio.speak, studio.hear, lambda _: None, lambda _: None)

    assert all(slow.stored(one, voice) for one in PHRASES for voice in SLOW_VOICES)
    assert len(slow.rows) == 6 and len(studio.takes().rows) == len(clear.rows) == 6


def test_a_trial_has_short_and_long_phrases_that_nobody_has_said(studio):
    studio.phrases = ["鱼", "茶", "水果", "再见", "我很好", "你是谁"]
    first = recorder.trial(studio.takes(), 3)
    assert [len(one) for one in first] == [1, 2, 3]

    everything, studio.phrases = studio.phrases, first
    studio.run()
    studio.phrases = everything

    assert set(recorder.trial(studio.takes(), 3)) == set(everything) - set(first)


def test_a_second_run_pays_for_nothing(studio):
    first, _ = studio.run()
    second, reason = studio.run()

    assert reason is None
    assert len(studio.asked) == 6
    assert second.spent == first.spent > 0


def test_a_doubted_phrase_is_said_again_after_all_others(studio):
    studio.answers["你好"] = ["你号"]
    takes, _ = studio.run()

    assert [one for one, voice in studio.asked if voice == KORE.id] == [*PHRASES, "你好"]
    assert takes.stored("你好", KORE)


def test_what_stays_doubted_does_not_reach_the_app(studio):
    studio.answers["你好"] = ["你号"] * 9
    takes, reason = studio.run()

    assert reason is None
    assert len(takes.of("你好", KORE)) == recorder.TAKES
    assert not takes.stored("你好", KORE)
    assert takes.stored("你好", CHARON)


def test_a_doubted_take_is_published_only_by_hand_and_replaces_nothing(studio):
    studio.answers["你好"] = ["你号"] * 9
    takes, _ = studio.run()
    first, second, _ = takes.of("你好", KORE)
    assert takes.in_app("你好", KORE) is None

    assert takes.publish_doubted("你好", KORE, second)
    assert not takes.publish_doubted("你好", KORE, first)

    later = studio.takes()
    assert later.stored("你好", KORE)
    assert later.in_app("你好", KORE)["id"] == second["id"]
    assert not later.good(second)  # still a failure to whoever asks for the listening
    assert later.in_app("谢谢", KORE)["take"] == 1


def test_a_broken_recording_and_a_refused_phrase_are_tried_again(studio):
    studio.answers["你好"] = [SOUND[: RATE // 10]]
    studio.answers["谢谢"] = [VoiceError("usage guidelines", 400)]
    takes, _ = studio.run()

    assert all(takes.stored(one, KORE) for one in PHRASES)
    assert len(takes.of("你好", KORE)) == len(takes.of("谢谢", KORE)) == 2


def test_it_stops_at_the_limit_of_all_runs_together(studio, monkeypatch):
    monkeypatch.setattr(recorder, "REQUEST", 0.01)
    takes, reason = studio.run(limit=0.05)
    asked = len(studio.asked)

    assert "limit" in reason
    assert asked < 6
    assert takes.spent <= 0.05

    studio.run(limit=0.05)
    assert len(studio.asked) == asked


def test_a_refused_login_stops_at_once(studio):
    studio.answers["你好"] = [VoiceError("no", 403)]
    _, reason = studio.run()

    assert reason == "no"
    assert [one for one, voice in studio.asked if voice == KORE.id] == ["你好"]


def test_too_many_requests_wait_longer_and_longer_and_cost_nothing(studio):
    studio.answers["你好"] = [VoiceError("slowly", 429)] * 3
    takes, reason = studio.run()

    assert reason is None
    assert [one for one in studio.waits if one >= 30] == [30, 60, 120]
    assert takes.stored("你好", KORE)
    assert len(takes.rows) == 6


def test_no_answer_is_counted_but_is_no_take(studio):
    studio.answers["你好"] = [VoiceError("Google does not answer.")]
    takes, reason = studio.run()

    assert reason is None
    assert len(takes.of("你好", KORE)) == 1
    assert len(takes.rows) == 7


def test_half_a_line_of_a_killed_run_harms_nothing(studio):
    studio.run()
    ledger = studio.folder / "takes/takes.jsonl"
    with ledger.open("a") as file:
        file.write('{"phrase": "你')
    studio.phrases = [*PHRASES, "晚安"]
    studio.run()

    assert len(studio.takes().rows) == 8
    assert json.loads(ledger.read_text().splitlines()[-1])["phrase"] == "晚安"


def test_a_take_is_kept_without_loss(tmp_path):
    recorder.write(tmp_path / "one.flac", SOUND, RATE)

    assert np.array_equal(recorder.read(tmp_path / "one.flac"), SOUND)


def test_without_a_recognizer_nothing_more_is_paid_for(studio):
    def broken(_):
        raise subprocess.SubprocessError("no memory")

    studio.hear = broken
    takes, reason = studio.run()

    assert "recognizer" in reason
    assert not any(takes.stored(one, KORE) for one in PHRASES)


def allowed(studio, again=(), missing=()):
    takes = studio.takes()
    found = {"spent": takes.spent, "missing": list(missing), "again": list(again)}
    follow_up.allow(takes, found)
    recorder.record(takes, 1.0, studio.speak, studio.hear, studio.waits.append, lambda _: None)
    return takes, found


def passing(clips):
    return {one.id: joined.Heard(True, False, "") for one in clips}


def test_only_what_was_doubted_is_said_again_and_only_once(studio):
    studio.run()

    takes, _ = allowed(studio, again=[["你好", KORE.id, 3]])
    allowed(studio, again=[["你好", KORE.id, 3]])

    assert studio.asked[6:] == [("你好", KORE.id)] * 2
    assert takes.in_app("你好", KORE)["take"] == 1  # until the second check has heard the new ones


def test_a_take_that_both_checks_pass_replaces_the_doubted_one(studio):
    studio.run()
    takes, found = allowed(studio, again=[["你好", KORE.id, 3]])
    store = References(studio.folder / "store")
    before = store.sound(store.get("你好", KORE)).read_bytes()

    assert follow_up.replace(takes, found, passing) == ["你好"]
    assert follow_up.replace(takes, found, passing) == []

    assert studio.takes().in_app("你好", KORE)["take"] == 2
    assert store.sound(store.get("你好", KORE)).read_bytes() != before


def test_nothing_is_replaced_by_a_take_that_a_check_doubts(studio):
    studio.run()
    studio.answers["你好"] = ["你号"]  # Qwen doubts the first of the new ones
    takes, found = allowed(studio, again=[["你好", KORE.id, 3]])

    def doubting(clips):
        assert [one.id for one in clips] == [takes.of("你好", KORE)[2]["id"]]
        return {one.id: joined.Heard(False, False, "") for one in clips}

    assert follow_up.replace(takes, found, doubting) == []
    assert takes.in_app("你好", KORE)["take"] == 1


def test_what_failed_gets_more_takes(studio):
    studio.answers["你好"] = ["你号"] * 4
    studio.run()

    takes, _ = allowed(studio, missing=[["你好", KORE.id, 6]])

    assert len(takes.of("你好", KORE)) == 5
    assert takes.stored("你好", KORE)


def test_the_plan_takes_what_is_missing_and_what_whisper_doubts(studio):
    studio.answers["你好"] = ["你号"] * 9
    takes, _ = studio.run()
    doubted = takes.in_app("谢谢", KORE)["id"]
    heard = {
        takes.in_app(phrase, voice)["id"]: joined.Heard(True, False, "")
        for phrase in PHRASES
        for voice in (KORE, CHARON)
        if takes.stored(phrase, voice)
    }
    heard[doubted] = joined.Heard(False, False, "")

    found = follow_up.plan(takes, heard)

    assert found["missing"] == [["你好", KORE.id, 6]]
    assert found["again"] == [["谢谢", KORE.id, 3]]


def test_a_whole_follow_up_and_its_continuation(studio, monkeypatch):
    studio.run()
    takes = studio.takes()
    doubted = takes.in_app("谢谢", KORE)["id"]

    def whisper(clips, name):
        return {one.id: joined.Heard(one.id != doubted, False, "") for one in clips}

    monkeypatch.setattr(follow_up, "NAMES", ("slow",))
    monkeypatch.setattr(follow_up, "recorded", lambda _: studio.takes())
    monkeypatch.setattr(follow_up, "results", lambda _, takes: whisper(joined.published(takes), ""))
    monkeypatch.setattr(follow_up, "check", whisper)
    monkeypatch.setattr(follow_up, "speak", studio.speak)
    monkeypatch.setattr(follow_up, "recognize", lambda files, folder: studio.hear(files))
    monkeypatch.setattr(follow_up, "KEPT", studio.folder / "follow-up.json")
    monkeypatch.setattr(follow_up.google_voices.login, "headers", dict)

    follow_up.main(["--limit", "1"])
    follow_up.main(["--limit", "1"])

    assert studio.asked[6:] == [("谢谢", KORE.id)] * 2
    assert studio.takes().in_app("谢谢", KORE)["take"] == 2
