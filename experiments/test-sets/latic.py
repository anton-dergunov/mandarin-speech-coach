"""Do the labels of LATIC say which tones were wrong? They do not, so it is no test set.

    uv run python experiments/test-sets/latic.py

Needs `LATIC Speech Corpus.zip` from https://dx.doi.org/10.21227/mqtj-qh10 (CC BY, free account)
as `data/experiments/test-sets/latic/latic.zip`. It has the pinyin of the text, and the pinyin
that two native speakers wrote down after listening.
"""

import json
import re
import zipfile
from collections import Counter

from sets_items import HERE, OUTPUT

from mandarin_speech_coach.pinyin import initial_and_final

SPEAKERS = ("0010", "0011", "0012", "0013")


def syllables(line: str) -> list[tuple[str, str, str]]:
    """Initial, final and tone. The corpus writes `yve4` and `yue4` for the same sound."""
    found = []
    for one in re.findall(r"[a-zü:]+[1-5]", line.lower()):
        bare = re.sub("u:|v", "ü", one[:-1])
        bare = re.sub("^([jqxy])ü", r"\1u", bare)
        found.append((*initial_and_final(bare), one[-1]))
    return found


def main() -> None:
    counts: Counter[str] = Counter()
    with zipfile.ZipFile(OUTPUT / "latic" / "latic.zip") as archive:
        for speaker in SPEAKERS:
            asked, heard = (
                dict(
                    line.split("\t", 1)
                    for line in archive.read(f"SCRIPT/{kind}/{speaker}.TXT")
                    .decode("utf-8-sig")
                    .splitlines()
                    if "\t" in line
                )
                for kind in ("Orignial_Notations", "Testing_Notations")
            )
            for name, line in asked.items():
                one, other = syllables(line), syllables(heard.get(name, ""))
                counts["sentences"] += 1
                if len(one) != len(other):
                    continue
                counts["sentences_of_equal_length"] += 1
                counts["syllables"] += len(one)
                for wanted, written in zip(one, other, strict=True):
                    counts["another_initial_or_final"] += wanted[:2] != written[:2]
                    counts["only_another_tone"] += (
                        wanted[:2] == written[:2] and wanted[2] != written[2]
                    )
    path = HERE / "results.json"
    results = json.loads(path.read_text("utf-8"))
    results["latic"] = dict(counts)
    path.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(dict(counts))


if __name__ == "__main__":
    main()
