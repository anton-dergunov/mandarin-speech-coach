import pytest
from spoken_tones import pair


@pytest.mark.parametrize(
    ("characters", "labels", "expected"),
    [
        ("玩儿了", "wanr2 le5", [2, None, 5]),
        ("儿童", "er2 tong2", [2, 2]),
        ("女儿", "nv3 er2", [3, 2]),
        ("你好", "ni2", None),
        ("你", "ni2 hao3", None),
        ("你好", "ni2 P", None),
    ],
)
def test_every_character_gets_its_label(characters, labels, expected):
    assert pair(characters, labels.split()) == expected
