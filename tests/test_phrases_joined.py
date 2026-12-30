import json
from pathlib import Path

import joined
import numpy as np
import pytest
from joined import LONGEST, MOST, Clip, check, groups, judge, twice
from record import write

from mandarin_speech_coach.reference import RATE


def test_the_same_sounds_count_whatever_the_characters():
    assert judge(["梦", "毛", "准"], "梦，毛，准。") == [True, True, True]
    assert judge(["够", "厂", "他在家"], "够场她在家") == [True, True, True]


@pytest.mark.parametrize(
    ("heard", "good"),
    [
        ("梦请准", [True, False, True]),  # another one
        ("梦准", [True, False, True]),  # one is missing
        ("梦毛毛准", [True, True, True]),  # one too many
        ("梦帽准", [True, False, True]),  # another tone
        ("", [False, False, False]),
    ],
)
def test_a_wrong_one_does_not_spoil_its_neighbours(heard, good):
    assert judge(["梦", "毛", "准"], heard) == good


@pytest.mark.parametrize(
    ("heard", "again"),
    [
        ("鱼，水果，水果，谢谢", [False, True, False]),
        ("雨鱼水果谢谢谢谢", [False, False, True]),
        ("鱼，水果，谢谢", [False, False, False]),
        ("鱼，水狗，谢谢", [False, False, False]),  # a wrong syllable
        ("鱼，水果啊，谢谢", [False, False, False]),  # another sound too many
        ("", [False, False, False]),
    ],
)
def test_what_was_said_twice_is_found_and_its_neighbours_are_not_blamed(heard, again):
    assert twice(["鱼", "水果", "谢谢"], heard) == again


def test_an_invented_sentence_is_no_repetition_of_the_next_phrase():
    assert twice(["孩子", "再见"], "孩子，我们在谈什么呢？再见") == [False, False]


def test_a_neutral_syllable_is_written_with_a_character_that_has_a_tone():
    phrases = ["便宜一点儿吧", "弟弟", "有意思"]

    assert all(judge(phrases, "便宜一点吧，弟弟，有意思"))


def test_a_phrase_needs_all_of_its_syllables():
    assert judge(["你好", "再见"], "你号再见") == [False, True]


def test_numbers_may_be_digits():
    phrases = ["两百五十", "二零二七年", "百分之二十", "一点儿盐"]

    assert all(judge(phrases, "250 2027年 20% 一点盐"))


def test_groups_fit_into_one_hearing_and_have_one_speaker():
    clips = [(Clip(str(n), "你好", Path(), "ab"[n % 2]), 1.0 + n % 7) for n in range(60)]
    clips += [(Clip(f"long {n}", "今天天气很好", Path(), "a"), 9.0) for n in range(5)]
    found = groups(clips)
    seconds = {one.id: length for one, length in clips}

    assert sorted(one.id for group in found for one in group) == sorted(seconds)
    for group in found:
        assert len(group) <= MOST
        assert len({one.speaker for one in group}) == 1
        assert len({one.phrase for one in group}) == 1
        assert sum(seconds[one.id] + 0.5 for one in group) <= LONGEST


def test_a_clip_is_heard_again_when_another_of_its_group_is_not_asked_for(tmp_path, monkeypatch):
    def whisper(command, check, cwd):
        jobs = json.loads((cwd / "jobs.json").read_text("utf-8"))
        with (cwd / "jobs-whisper.jsonl").open("a", encoding="utf-8") as out:
            for one in jobs:
                out.write(json.dumps({"id": one["id"], "text": "你好再见谢谢"}) + "\n")

    monkeypatch.setattr(joined, "FOLDER", tmp_path)
    monkeypatch.setattr(joined.subprocess, "run", whisper)
    clips = []
    for phrase in ("你好", "再见", "谢谢"):
        file = tmp_path / f"{phrase}.flac"
        write(file, np.zeros(RATE, np.int16), RATE)
        clips.append(Clip(phrase, phrase, file, "a"))

    assert check(clips, "some").keys() == {"你好", "再见", "谢谢"}
    assert check(clips[1:], "some").keys() == {"再见", "谢谢"}
