"""The whole analysis of the sample recordings, with the model's output taken from a file."""

import json

import pytest
from stored import CASES, analysis, result


@pytest.mark.parametrize("name", CASES)
def test_a_stored_analysis_comes_out_again(name):
    assert_close(json.loads(analysis(name).to_json()), result(name))


def test_the_stored_cases_show_what_their_names_say():
    def differences(name: str) -> list:
        return [(one["heard"], one["wrong"]) for one in result(name)["pairs"]]

    assert differences("as-expected") == [(at, []) for at in range(6)]
    assert [wrong for _, wrong in differences("one-mistake")] == [[]] * 5 + [["tone"]]
    assert [wrong for _, wrong in differences("two-mistakes")] == [[]] * 3 + [
        ["tone"],
        [],
        ["tone"],
    ]
    assert differences("wrong-sound")[3] == (3, ["initial"])
    assert [one["target"] for one in result("one-too-many")["pairs"]].count(None) == 1
    assert [heard for heard, _ in differences("nothing-heard")] == [None] * 6
    assert len(result("long")["target"]) == 15


def assert_close(found: object, stored: object) -> None:
    """Equal, but for the last digits, which differ between processors."""
    if isinstance(stored, dict):
        assert isinstance(found, dict) and found.keys() == stored.keys()
        for key in stored:
            assert_close(found[key], stored[key])
    elif isinstance(stored, list):
        assert isinstance(found, list) and len(found) == len(stored)
        for one, other in zip(found, stored, strict=True):
            assert_close(one, other)
    elif isinstance(stored, float):
        assert found == pytest.approx(stored, rel=0.02, abs=0.1)
    else:
        assert found == stored
