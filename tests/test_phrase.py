import pytest

from mandarin_speech_coach.errors import PhraseError
from mandarin_speech_coach.phrase import parse_phrase, require_known


def test_punctuation_is_a_break_and_not_a_syllable():
    syllables = parse_phrase(" 你好，我 很好！")

    assert "".join(one.character for one in syllables) == "你好我很好"
    assert [one.break_after for one in syllables] == [False, True, False, False, False]


def test_syllables_of_a_word_share_its_number():
    assert [one.word for one in parse_phrase("你好，我喜欢北京")] == [0, 0, 1, 2, 2, 3, 3]


def test_quotes_are_no_break():
    assert not any(one.break_after for one in parse_phrase("我喜欢“机器学习”"))


@pytest.mark.parametrize(
    ("phrase", "named"), [("我有3个", "“3”"), ("我用AI", "“A”, “I”"), ("一+一", "“\\+”")]
)
def test_what_cannot_be_read_is_named(phrase, named):
    with pytest.raises(PhraseError, match=named):
        parse_phrase(phrase)


@pytest.mark.parametrize("phrase", ["", "  ", "……"])
def test_a_phrase_needs_characters(phrase):
    with pytest.raises(PhraseError, match="no Chinese characters"):
        parse_phrase(phrase)


def test_tones_by_hand_win():
    assert [one.spoken for one in parse_phrase("东西", tones="11")] == [(1,), (1,)]
    assert parse_phrase("你好", tones="33")[0].spoken == (3,)


@pytest.mark.parametrize("tones", ["1", "111", "16", "1 "])
def test_tones_by_hand_must_fit(tones):
    with pytest.raises(PhraseError, match="It has 2 syllables"):
        parse_phrase("东西", tones)


def test_a_character_that_the_model_lacks_is_named():
    with pytest.raises(PhraseError, match="does not know “說”"):
        require_known(parse_phrase("我說"), frozenset("我说"))
