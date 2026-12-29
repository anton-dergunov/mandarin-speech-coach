import pytest
from sets_snu import units


@pytest.mark.parametrize(
    ("pinyin", "expected"),
    [
        ("zhuang1", ("zh", "uang")),
        ("wo3", ("w", "o")),
        ("yan2", ("", "yan")),
        ("er2", ("", "er")),
        ("lü4", ("l", "u:")),
        ("xue2", ("x", "ue")),
    ],
)
def test_pinyin_in_the_spelling_of_the_model(pinyin, expected):
    assert units(pinyin) == expected
