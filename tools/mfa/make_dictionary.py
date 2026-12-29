"""Writes `syllables.dict`: MFA's phones for every Mandarin syllable, as `xi3`, in all five tones.

    uv run python tools/mfa/make_dictionary.py path/to/mandarin_china_mfa.dict

The official dictionary lists words, and a word that it lacks gets no times. It has few single
characters for some syllables, and a few errors. Its phones carry the tone on the vowel only, so
the characters of all tones vote together on the phones of a syllable, and the tone is added after.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from pypinyin import Style, lazy_pinyin

from mandarin_speech_coach.pinyin import is_chinese

HERE = Path(__file__).parent
SYLLABLES = HERE.parents[1] / "web" / "src" / "guide" / "syllables.json"

TONES = {1: ["˥"], 2: ["˧˥"], 3: ["˨˩˦"], 4: ["˥˩"], 5: ["˩", "˧", ""]}
"""The neutral tone has three forms in the acoustic model. The aligner takes the best."""
VOWEL = re.compile(r"[aeiouyə][jw]?|[zʐ]\u0329")

# No character has these as its first reading, or the characters are too rare. Put together from
# the phones of their neighbours, such as `chuo` and `hua`. The last is how 嗯 is read.
RARE = {
    "chua": "ʈʂʰ w a",
    "dei": "t ej",
    "den": "t ə n",
    "dia": "t j a",
    "eng": "ʔ o ŋ",
    "fo": "f w o",
    "kei": "kʰ ej",
    "lo": "l w o",
    "nou": "n ow",
    "pou": "pʰ ow",
    "rua": "ʐ w a",
    "shei": "ʂ ej",
    "tei": "tʰ ej",
    "zhei": "ʈʂ ej",
    "n": "ʔ ə n",
}


def usual_phones(dictionary: Path) -> dict[str, str]:
    votes: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for line in dictionary.read_text(encoding="utf-8").splitlines():
        word, probability, *_, phones = line.split("\t")
        if len(word) == 1 and is_chinese(word):
            (reading,) = lazy_pinyin(word, style=Style.NORMAL, v_to_u=True)
            votes[reading][re.sub("[˥˦˧˨˩]", "", phones)] += float(probability)
    return {bare: max(count, key=lambda one: count[one]) for bare, count in votes.items()} | RARE


def pronunciations(phones: str, tone: int) -> list[str]:
    """With the tone on the vowel. A syllable without initial may start with a glottal stop."""
    forms = [phones, phones.removeprefix("ʔ ")]
    if tone == 5:
        forms += [re.sub(r" o$", " ə", one) for one in forms if "w" not in one.split()]  # 个, 了
    found = []
    for form in forms:
        for mark in TONES[tone]:
            marked = [one + mark if VOWEL.fullmatch(one) else one for one in form.split()]
            found.append(" ".join(marked))
    return list(dict.fromkeys(found))


def main() -> None:
    phones = usual_phones(Path(sys.argv[1]))
    syllables = [bare for bare, *_ in json.loads(SYLLABLES.read_text("utf-8"))["parts"]] + ["n"]
    lines = [
        f"{bare.replace('ü', 'v')}{tone}\t{form}"
        for bare in sorted(syllables)
        for tone in TONES
        for form in pronunciations(phones[bare], tone)
    ]
    (HERE / "syllables.dict").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(syllables), "syllables,", len(lines), "pronunciations")


if __name__ == "__main__":
    main()
