"""How often do the tones of the library agree with the tones that a speaker used?

Stages: ``dictionary`` makes the library's word lists, ``work`` scores the working sentences and
shows what is still wrong, ``final`` scores the other ones, once.
"""

import argparse
import gzip
import hashlib
import json
import logging
import random
import re
import subprocess
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any
from unittest.mock import patch

import numpy as np
from pypinyin import Style, lazy_pinyin, pinyin
from pypinyin.constants import PHRASES_DICT

from mandarin_speech_coach import tones
from mandarin_speech_coach.phrase import stretches
from mandarin_speech_coach.pinyin import NEUTRAL_TONE, is_chinese, read

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
CONFIG = json.loads((HERE / "config.json").read_text("utf-8"))
RESULTS = HERE / "results.json"
LABELS = ROOT / "data/experiments/alignment/csmsc/ProsodyLabeling/000001-010000.txt"
CEDICT = ROOT / "data/experiments/spoken-tones/cedict_1_0_ts_utf-8_mdbg.txt.gz"
WORDS = ROOT / "src/mandarin_speech_coach/data/words.txt"
SPLIT = WORDS.with_name("split.txt")
VERBS = WORDS.with_name("verbs.txt")

R_COLOURED = re.compile(r"(?!er\d)[a-z]+r\d")

Answer = tuple[tuple[int, ...], str | None]
"""The accepted tones of a syllable, the usual one first, and the reason."""


@dataclass(frozen=True)
class Stretch:
    """Characters between two breaks, and the tone with which each was said."""

    characters: str
    said: tuple[int | None, ...]
    """None: 儿 that is one syllable with the character before it."""


# The sentences


def pair(characters: str, labels: list[str]) -> list[int | None] | None:
    """The tone of every character. In ``wanr2 le5`` for 玩儿了 the 儿 has none of its own."""
    if not all(one[-1].isdigit() for one in labels):
        return None
    said: list[int | None] = []
    rest = list(labels)
    last = ""
    for character in characters:
        own = not rest or not rest[0].startswith("er")
        if character == "儿" and own and R_COLOURED.fullmatch(last):
            said.append(None)
        elif rest:
            last = rest.pop(0)
            said.append(int(last[-1]))
        else:
            return None
    return None if rest else said


def sentences() -> dict[str, list[Stretch]]:
    lines = LABELS.read_text(encoding="utf-8-sig").splitlines()
    found = {}
    for first, second in zip(lines[::2], lines[1::2], strict=True):
        name, _, text = first.partition("\t")
        parts = stretches(re.sub(r"#\d", "", text))
        said = pair("".join(parts), second.split())
        if said is None:
            print(f"{name}: characters and labels do not pair")
            continue
        rows = iter(said)
        found[name] = [Stretch(part, tuple(next(rows) for _ in part)) for part in parts]
    return found


def divided() -> tuple[list[list[Stretch]], list[list[Stretch]]]:
    """The working sentences and the final ones."""
    known = sentences()
    names = [f"{number:06}" for number in range(1, 10_001)]
    random.Random(CONFIG["seed"]).shuffle(names)
    seen = CONFIG["seen_while_reading_the_format"]
    size = CONFIG["work_sentences"]
    work = [known[one] for one in names[:size] if one in known]
    final = [
        known[one]
        for one in names[size:]
        if one in known and not seen["from"] <= int(one) <= seen["to"]
    ]
    return work, final


# What is compared


def plain(characters: str, sandhi: bool = False) -> list[int]:
    readings = lazy_pinyin(
        characters, style=Style.TONE3, neutral_tone_with_five=True, tone_sandhi=sandhi
    )
    return [int(one[-1]) for one in readings]


def with_thirds(characters: str) -> list[int]:
    given = plain(characters)
    following = [*given[1:], 0]
    return [2 if pair == (3, 3) else pair[0] for pair in zip(given, following, strict=True)]


@cache
def ours(characters: str) -> list[Answer]:
    return [(one.spoken, one.reason) for one in tones.say(characters)]


def alone(rule: Callable[[str], list[int]]) -> Callable[[str], list[Answer]]:
    return lambda characters: [((one,), None) for one in rule(characters)]


SYSTEMS: dict[str, Callable[[str], list[Answer]]] = {
    "pypinyin": alone(plain),
    "pypinyin_with_its_tone_changes": alone(lambda characters: plain(characters, sandhi=True)),
    "pypinyin_and_third_before_third": alone(with_thirds),
    "ours": ours,
}


@cache
def groups(characters: str) -> list[str]:
    """By the text alone, so that they are the same for every system."""
    given = read(characters)
    accepted = [spoken for spoken, _ in ours(characters)]
    names = []
    for position, one in enumerate(given):
        following = given[position + 1].tone if position + 1 < len(given) else 0
        if one.character in "一不":
            names.append(one.character)
        elif NEUTRAL_TONE in accepted[position]:
            names.append("neutral")
        elif (one.tone, following) == (3, 3):
            names.append("third before third")
        else:
            names.append("other")
    return names


def score(sample: list[list[Stretch]], systems: Iterable[str] = SYSTEMS) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for system in systems:
        rule = SYSTEMS[system]
        by_group: dict[str, Counter[str]] = defaultdict(Counter)
        by_sentence = []
        for sentence in sample:
            row = Counter[str]()
            for part in sentence:
                cases = zip(rule(part.characters), part.said, groups(part.characters), strict=True)
                for (accepted, _), said, group in cases:
                    if said is None:
                        continue
                    one = {
                        "syllables": 1,
                        "first": accepted[0] == said,
                        "accepted": said in accepted,
                        "several": len(accepted) > 1,
                    }
                    row.update(one)
                    by_group[group].update(one)
            by_sentence.append(row)
        results[system] = shares(sum(by_sentence, Counter())) | {
            "accepted_interval": interval(by_sentence),
            "groups": {name: shares(count) for name, count in sorted(by_group.items())},
        }
    return results


def shares(count: Counter[str]) -> dict[str, float]:
    size = count["syllables"]
    return {"syllables": size} | {
        one: round(count[one] / size, 4) for one in ("first", "accepted", "several")
    }


def interval(rows: list[Counter[str]]) -> list[float]:
    """95%, drawing whole sentences: syllables of one sentence are not independent."""
    right = np.array([one["accepted"] for one in rows])
    size = np.array([one["syllables"] for one in rows])
    drawn = np.random.default_rng(CONFIG["seed"]).integers(0, size.size, (2000, size.size))
    found = right[drawn].sum(axis=1) / size[drawn].sum(axis=1)
    return [round(float(one), 4) for one in np.percentile(found, [2.5, 97.5])]


# The stages


def dictionary() -> None:
    """The words that CC-CEDICT reads otherwise than ``pypinyin``, and those only for splitting."""
    source = CONFIG["cedict"]
    if not CEDICT.exists():
        CEDICT.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-sSfL", "-o", str(CEDICT), source["url"]], check=True)
    if hashlib.sha256(CEDICT.read_bytes()).hexdigest() != source["sha256"]:
        print("This is a newer CC-CEDICT than the one in config.json; the list may change.")

    entries: dict[str, list[list[str]]] = defaultdict(list)
    verbs = set()
    for line in gzip.decompress(CEDICT.read_bytes()).decode("utf-8").splitlines():
        found = re.match(r"\S+ (\S{2,4}) \[([^]]+)\] (/.*)", line)
        if found and all(map(is_chinese, found[1])):
            entries[found[1]].append(found[2].replace("u:", "ü").split())
            if "/to " in found[3] and len(found[1]) <= LONGEST_SPLIT:
                verbs.add(found[1])

    corrected = {}
    for word, readings in sorted(entries.items()):
        own = [one.pinyin for one in read(word)]
        # A reading with a capital is a name. `r5` is 儿 without a syllable of its own.
        common = [
            [mine if one == "r5" else one for one, mine in zip(reading, own, strict=True)]
            for reading in readings
            if reading[0][0].islower() and len(reading) == len(word)
        ]
        close = [one for one in common if all(map(only_neutral, one, own))]
        if word in TODAY:
            best, wrong = TODAY[word], True
        elif close:
            # Prefer the neutral reading: the library accepts the full one beside it.
            best = max(close, key=lambda one: digits(one).count(NEUTRAL_TONE))
            wrong = best != own and not (own in close and NEUTRAL_TONE in digits(own))
        else:
            # Where `pypinyin` says neutral, it is mostly two words: 到了 is rarely `dao4 liao3`.
            wrong = len(common) == 1 and NEUTRAL_TONE not in digits(own)
            best = common[0] if common else own
        if wrong:
            corrected[word] = best
    others = [
        word
        for word in sorted(entries)
        if len(word) <= LONGEST_SPLIT
        and word not in PHRASES_DICT
        and word not in corrected
        and word not in REPEATED_VERBS
    ]
    WORDS.parent.mkdir(exist_ok=True)
    write(WORDS, CORRECTED, [f"{word} {' '.join(best)}" for word, best in corrected.items()])
    write(SPLIT, OTHERS, others)
    write(VERBS, WITH_VERB_SENSE, sorted(verbs))


def write(path: Path, about: tuple[str, str], rows: list[str]) -> None:
    what, changes = about
    header = HEADER.format(what=what, changes=changes, date=CONFIG["cedict"]["date"])
    path.write_text(header + "\n".join(rows) + "\n", "utf-8")
    print(f"{path.name}: {len(rows)} words")


LONGEST_SPLIT = 3
"""星期天 is needed. Words of four characters changed nothing in the working sentences."""
REPEATED_VERBS = frozenset({"等等", "谈谈", "抱抱"})
"""As one word they would lose the neutral tone that a repeated verb may have."""

TODAY = {
    "大夫": ["dai4", "fu5"],
    "不是": ["bu4", "shi4"],
    "那是": ["na4", "shi4"],
    "都会": ["dou1", "hui4"],
    "过得": ["guo4", "de5"],
    "照得": ["zhao4", "de5"],
}
"""A doctor, and "is not". CC-CEDICT also has `da4 fu1`, an official in imperial China, and
`bu4 shi5`, a fault. The others are two words today: "that is", "will all", and a verb with 得. It has
them as "of course", "a metropolis", "can get by" and "seeing that"."""

CORRECTED = (
    "Words that pypinyin reads otherwise than CC-CEDICT, with the reading of the latter. 5 is neutral.",
    "only words of two to four characters that differ, only one reading, no meanings.",
)
OTHERS = (
    "More words of CC-CEDICT, only to know where words end.",
    "only words of two or three characters that no other list here has, no readings or meanings.",
)
WITH_VERB_SENSE = (
    "Words of CC-CEDICT with a meaning that begins with 'to', so mostly verbs.",
    "only such words of two or three characters, no readings or meanings.",
)
HEADER = """\
# {what}
#
# Derived from CC-CEDICT ({date}), https://www.mdbg.net/chinese/dictionary?page=cc-cedict
# Changes: {changes}
# Licence of this file: CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/
# Made by experiments/spoken-tones/spoken_tones.py.
"""


def only_neutral(one: str, other: str) -> bool:
    """Whether two readings are equal, or differ only in that one of them is neutral."""
    return one == other or (one[:-1] == other[:-1] and str(NEUTRAL_TONE) in (one[-1], other[-1]))


def digits(readings: Iterable[str]) -> list[int]:
    return [int(one[-1]) for one in readings]


def work() -> None:
    sample, _ = divided()
    results = score(sample)
    ours.cache_clear()
    with patch.object(tones, "split", by_jieba()):
        results["ours_with_words_of_jieba"] = score(sample, ["ours"])["ours"]
    ours.cache_clear()
    parts = {"second_answers": second(sample), "still_wrong": kinds(sample)}
    save("work", {"sentences": len(sample), "systems": results} | parts)
    errors(sample)


def by_jieba() -> Callable[[str], list[str]]:
    import jieba

    jieba.setLogLevel(logging.ERROR)
    return lambda characters: list(jieba.cut(characters, HMM=False))


def second(sample: list[list[Stretch]]) -> dict[str, Any]:
    """For every reason, how often each tone was said: may a second answer stay?"""
    said_by_reason: dict[str, Counter[str]] = defaultdict(Counter)
    for part in (part for sentence in sample for part in sentence):
        for (accepted, reason), said in zip(ours(part.characters), part.said, strict=True):
            if reason and said:
                place = str(accepted.index(said) + 1) if said in accepted else "none"
                key = f"{reason}: {' or '.join(map(str, accepted))}"
                said_by_reason[key if "neutral in" not in reason else reason][place] += 1
    return {
        key: {"cases": sum(count.values()), "answer": dict(sorted(count.items()))}
        for key, count in sorted(said_by_reason.items())
    }


def kinds(sample: list[list[Stretch]]) -> dict[str, int]:
    """What the syllables are that still differ, as far as a program can tell."""
    found = Counter[str]()
    for part in (part for sentence in sample for part in sentence):
        rows = zip(part.characters, ours(part.characters), part.said, strict=True)
        for character, (accepted, reason), said in rows:
            if said is None or said in accepted:
                continue
            readings = pinyin(character, style=Style.TONE3, heteronym=True)[0]
            if character in "一不":
                kind = "一 and 不"
            elif NEUTRAL_TONE in (said, *accepted):
                kind = "neutral or not"
            elif {said, accepted[0]} == {2, 3} and (reason or accepted[0] == 3):
                kind = "second or third"
            elif any(one.endswith(str(said)) for one in readings):
                kind = "another reading of the character"
            else:
                kind = "a tone that no dictionary gives"
            found[kind] += 1
    return dict(found.most_common())


def errors(sample: list[list[Stretch]]) -> None:
    """Read these before changing a rule. They show the corpus, so they are not kept."""
    wrong: dict[tuple[str, str, int | None], list[str]] = defaultdict(list)
    for part in (part for sentence in sample for part in sentence):
        for position, ((accepted, reason), said) in enumerate(
            zip(ours(part.characters), part.said, strict=True)
        ):
            if said and said not in accepted:
                text = part.characters
                around = (
                    f"{text[max(0, position - 3) : position]}[{text[position]}]"
                    f"{text[position + 1 : position + 4]}"
                )
                wrong[text[position], "/".join(map(str, accepted)), said].append(around)
    print(f"\n{sum(map(len, wrong.values()))} syllables differ")
    for (character, tried, said), places in sorted(wrong.items(), key=lambda one: -len(one[1])):
        if len(places) > 2:
            print(f"{len(places):4} {character} {tried} said {said}: {' '.join(places[:7])}")


def final() -> None:
    if "final" in json.loads(RESULTS.read_text("utf-8")):
        raise SystemExit("The final sentences were scored already. Look at results.json.")
    _, sample = divided()
    save("final", {"sentences": len(sample), "systems": score(sample)})


def save(stage: str, result: dict[str, Any]) -> None:
    results = json.loads(RESULTS.read_text("utf-8")) if RESULTS.exists() else {}
    results[stage] = result
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for name, one in result["systems"].items():
        print(f"{name:34} {one['first']:.2%} {one['accepted']:.2%} {one['several']:.2%}")
        if name == "ours":
            for group, row in one["groups"].items():
                print(f"    {group:20} {row}")
    for name, row in (result.get("second_answers", {}) | result.get("still_wrong", {})).items():
        print(name, row)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    stages = {"dictionary": dictionary, "work": work, "final": final}
    parser.add_argument("stage", choices=stages)
    stages[parser.parse_args().stage]()


if __name__ == "__main__":
    main()
