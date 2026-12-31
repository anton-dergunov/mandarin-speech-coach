"""The data of the tone classifier. Stages, in this order:

    fetch      7,200 sentences of 60 speakers of AISHELL-3, of which the pitch experiment has 2,400
    align      when each syllable was said, with the library; may be stopped and continued
    build      the features: train.npz and test-sets.npz
    baseline   the numbers to beat, on the validation speakers

    nice -n 15 uv run --group experiments python experiments/tone-classifier/tones_run.py fetch

Needs the data of experiments/pitch and, for test-sets.npz, `hear` and `pitch` of
experiments/test-sets. Everything but results.json stays in data/experiments/tone-classifier/.
"""

import argparse
import json
import random
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
for beside in (ROOT / "tests", HERE.parent / "test-sets", HERE.parent / "pitch", HERE):
    sys.path.insert(0, str(beside))

import pitch_measure  # noqa: E402
import pitch_run  # noqa: E402
import sets_run  # noqa: E402
import tones_data as data  # noqa: E402

from mandarin_speech_coach import acoustic, audio, features, pitch, shapes  # noqa: E402
from mandarin_speech_coach.errors import SpeechCoachError  # noqa: E402
from mandarin_speech_coach.phrase import parse_phrase  # noqa: E402
from mandarin_speech_coach.pinyin import syllable  # noqa: E402
from mandarin_speech_coach.pipeline import syllable_times  # noqa: E402

CONFIG = json.loads((HERE / "config.json").read_text("utf-8"))
RESULTS = HERE / "results.json"
RESERVED = HERE.parent / "test-sets" / "reserved.json"

Item = dict[str, Any]
Row = dict[str, Any]


# ---------- which sentences -------------------------------------------------------------------


def choose_speakers(
    gender: dict[str, str], sentences: dict[str, int], known: set[str], reserved: set[str]
) -> dict[str, str]:
    """Every chosen speaker with `train` or `validation`."""
    config = CONFIG["aishell3"]
    draw = random.Random(CONFIG["seed"])
    part = dict.fromkeys(sorted(known), "train")
    for sex, new in (("male", config["new_men"]), ("female", config["new_women"])):
        free = sorted(
            one
            for one, count in sentences.items()
            if gender[one] == sex
            and count >= config["sentences_each"]
            and one not in known | reserved
        )
        chosen = draw.sample(free, new)
        held_out = config["validation"]["men" if sex == "male" else "women"]
        part |= dict.fromkeys(chosen[:held_out], "validation")
        part |= dict.fromkeys(chosen[held_out:], "train")
    return part


def fetch() -> None:
    config = CONFIG["aishell3"]
    gender, usable = pitch_run.usable_sentences()
    there: dict[str, list[Item]] = defaultdict(list)
    for one in pitch_run.read_json(pitch_run.OUTPUT / "items.json"):
        if one["set"] == "shapes":
            there[one["speaker"]].append(one)
    reserved = set(json.loads(RESERVED.read_text("utf-8"))["aishell-3"])
    counts = {speaker: len(found) for speaker, found in usable.items()}
    parts = choose_speakers(gender, counts, set(there), reserved)
    draw = random.Random(CONFIG["seed"])
    items = []
    for speaker, part in sorted(parts.items()):
        own = {one["id"] for one in there[speaker]}
        others = sorted(
            (one for one in usable[speaker] if one["id"] not in own), key=lambda one: one["id"]
        )
        chosen = [one for one in usable[speaker] if one["id"] in own]
        chosen += draw.sample(others, config["sentences_each"] - len(own))
        items += [one | {"set": part, "sex": gender[speaker]} for one in chosen]
    print(Counter((one["set"], one["sex"]) for one in items))

    started = time.perf_counter()
    with ThreadPoolExecutor(16) as pool:
        names = [f"train/wav/{one['speaker']}/{one['id']}.wav" for one in items]
        for number, (item, path) in enumerate(
            zip(items, pool.map(pitch_run.fetch_aishell, names), strict=True), 1
        ):
            item["wav"] = path
            if number % 500 == 0:
                print(f"{number}/{len(items)}, {time.perf_counter() - started:.0f} s", flush=True)
    data.OUTPUT.mkdir(parents=True, exist_ok=True)
    pitch_run.write_json(data.OUTPUT / "items.json", items)


# ---------- times -----------------------------------------------------------------------------


def known_times() -> dict[str, Any]:
    """Of the pitch experiment and of earlier runs. None where the aligner failed."""
    rows = pitch_run.read_rows(pitch_run.OUTPUT / "times.jsonl")
    if (path := data.OUTPUT / "times.jsonl").exists():
        rows += pitch_run.read_rows(path)
    return {row["id"]: row.get("times") for row in rows}


def align(limit: int | None) -> None:
    done = known_times()
    items = pitch_run.read_json(data.OUTPUT / "items.json")
    pending = [one for one in items if one["id"] not in done][:limit]
    model = acoustic.baseline()
    started = time.perf_counter()

    def loaded(item: Item) -> audio.Recording | SpeechCoachError:
        try:
            return audio.load(item["wav"])
        except SpeechCoachError as error:
            return error

    # Decoding runs beside the model, a few sentences ahead and never all of them.
    with (
        ThreadPoolExecutor(2) as pool,
        (data.OUTPUT / "times.jsonl").open("a", encoding="utf-8") as file,
    ):
        for first in range(0, len(pending), 50):
            some = pending[first : first + 50]
            for item, sound in zip(some, pool.map(loaded, some), strict=True):
                row: Row = {"id": item["id"]}
                try:
                    if isinstance(sound, SpeechCoachError):
                        raise sound
                    found = syllable_times(
                        model.log_probabilities(sound.samples), item["text"], sound, model
                    )
                    row["times"] = [[round(one, 4) for one in stretch] for stretch, _ in found]
                except SpeechCoachError as error:
                    row["error"] = str(error)
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
            file.flush()
            took = time.perf_counter() - started
            print(f"{first + len(some)}/{len(pending)}, {took:.0f} s", flush=True)


# ---------- features --------------------------------------------------------------------------


def table(
    items: Sequence[Item],
    tracks: dict[str, pitch.Track] | None = None,
    voices: dict[str, pitch.Voice | None] | None = None,
) -> data.Speech:
    """``items`` have `times`, `voice`, `part`, and for each syllable its sounds and tones.

    Without ``tracks`` the pitch is extracted here, and without ``voices`` they are measured on
    these recordings.
    """

    def heard(item: Item) -> tuple[audio.Recording, pitch.Track]:
        sound = audio.load(item["wav"])
        if tracks is not None:
            return sound, tracks[item["id"]]
        found = pitch.extract(sound.samples)
        return sound, pitch.Track(found.times + sound.offset, found.hertz, found.confidence)

    by_voice: dict[str, list[Item]] = defaultdict(list)
    for item in items:
        by_voice[item["voice"]].append(item)
    rows: dict[str, list[Any]] = defaultdict(list)
    started = time.perf_counter()
    with ThreadPoolExecutor(4) as pool:
        for number, own in enumerate(by_voice.values(), 1):
            # One voice at a time, so that not all recordings are in memory.
            sounds = list(pool.map(heard, own))
            if voices is None:
                voice = pitch.measure_voice([track for _, track in sounds])
            else:
                voice = voices[own[0]["voice"]]
            for item, (sound, track) in zip(own, sounds, strict=True):
                found = features.measure(sound, track, voice, item["times"], item["initials"])
                size = len(item["times"])
                rows["curves"].append(found.curves)
                rows["voiced"].append(found.voiced)
                rows["loudness"].append(found.loudness)
                rows["seconds"].append(found.seconds)
                rows["start"].append([start for start, _ in item["times"]])
                rows["tone"].append(item["tones"])
                rows["accepted"].append(
                    [[tone in one for tone in data.TONES] for one in item["accepted"]]
                )
                rows["half_third"].append(data.half_thirds(item["tones"], item["breaks"]))
                rows["break_after"].append(item["breaks"])
                rows["position"].append(range(size))
                rows["character"].append(list(item["characters"]))
                rows["initial"].append(item["initials"])
                rows["final"].append(item["finals"])
                rows["sentence"].append([len(rows["sentence_id"])] * size)
                rows["sentence_id"].append(item["id"])
                rows["text"].append(item["text"])
                rows["speaker"].append(item["speaker"])
                rows["sex"].append(item.get("sex", ""))
                rows["part"].append(item["part"])
                rows["median_hertz"].append(voice.median if voice else np.nan)
            if number % 20 == 0:
                print(f"{number}/{len(by_voice)} voices, {time.perf_counter() - started:.0f} s")
    small: dict[str, Any] = {"tone": np.int8, "position": np.int16, "sentence": np.int32}
    small |= {"start": np.float32, "median_hertz": np.float32}
    return data.Speech(
        **{
            name: (
                np.array(found, small.get(name))
                if name in data.OF_SENTENCES
                else np.concatenate([np.asarray(one, small.get(name)) for one in found])
            )
            for name, found in rows.items()
        }
    )


def training_items() -> list[Item]:
    times = known_times()
    result = []
    for item in pitch_run.read_json(data.OUTPUT / "items.json"):
        if times.get(item["id"]) is None:
            continue
        result.append(
            item
            | {
                "times": times[item["id"]],
                "voice": item["speaker"],
                "part": item["set"],
                "characters": item["text"],
                "finals": [
                    syllable(character, pinyin).final
                    for character, pinyin in zip(item["text"], item["pinyin"], strict=True)
                ],
                "accepted": [[tone] for tone in item["tones"]],
            }
        )
    return result


def test_items(name: str) -> list[Item]:
    """In the shape of the training ones. Sentences that the baseline cannot do are left out."""
    heard = sets_run.heard_rows(name)
    result = []
    for item in sets_run.items_of(name):
        if item["id"] not in heard:
            continue
        phrase = parse_phrase(item["text"])
        labelled = item.get("labelled")
        result.append(
            item
            | {
                "times": heard[item["id"]]["times"],
                "part": f"{name}-{item['half']}" if "half" in item else name,
                "characters": [one.character for one in phrase],
                "initials": [one.initial for one in phrase],
                "finals": [one.final for one in phrase],
                "tones": labelled or [one.spoken[0] for one in phrase],
                "accepted": [one.spoken for one in phrase],
                "breaks": [one.break_after for one in phrase[:-1]] + [True],
            }
        )
    return result


def save_table(name: str, speech: data.Speech) -> None:
    path = data.OUTPUT / f"{name}.npz"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **vars(speech))
    print(f"{path.name}: {len(speech)} syllables, {path.stat().st_size / 1e6:.1f} MB", flush=True)


def build(names: Iterable[str]) -> None:
    for name in names:
        if name == "train":
            save_table(name, table(training_items()))
            continue
        items: list[Item] = []
        tracks: dict[str, pitch.Track] = {}
        voices: dict[str, pitch.Voice | None] = {}
        for one in sets_run.sets():
            items += test_items(one)
            with np.load(sets_run.OUTPUT / "pitch" / f"{one}.npz") as file:
                tracks |= {key: pitch.Track(*file[key].astype(float)) for key in file.files}
            # As the baselines do it: also on the recordings that the aligner could not do.
            by_voice = defaultdict(list)
            for item in sets_run.items_of(one):
                if item["id"] in tracks:
                    by_voice[item["voice"]].append(tracks[item["id"]])
            voices |= {voice: pitch.measure_voice(own) for voice, own in by_voice.items()}
        save_table(name, table(items, tracks, voices))


# ---------- the numbers to beat ---------------------------------------------------------------


def curve_rows(speech: data.Speech) -> list[Row]:
    """As `pitch_measure.nearest` wants them, only syllables with a curve."""
    rows = []
    for number in range(len(speech.sentence_id)):
        here = np.flatnonzero(speech.sentence == number)
        around = shapes.neighbours(speech.tone[here].tolist(), speech.break_after[here].tolist())
        for at, (before, after) in zip(here, around, strict=True):
            if not np.isnan(speech.curves[at]).all():
                rows.append(
                    {
                        "at": int(at),
                        "id": str(speech.sentence_id[number]),
                        "tone": int(speech.tone[at]),
                        "before": before,
                        "after": after,
                        "points": speech.curves[at],
                    }
                )
    return rows


def describe(speech: data.Speech) -> Row:
    thirds = speech.tone == 3
    no_curve = np.isnan(speech.curves).all(axis=1)
    return {
        "speakers": len(set(speech.speaker)),
        "sentences": len(speech.sentence_id),
        "syllables": len(speech),
        "tones": {str(tone): int(np.sum(speech.tone == tone)) for tone in data.TONES},
        "half_thirds": int(speech.half_third.sum()),
        "without_a_curve": round(float(no_curve.mean()), 4),
        "third_tones_without_a_curve": round(float(no_curve[thirds].mean()), 4),
    }


def baseline() -> None:
    training, validation = data.load("train"), data.load("validation")
    most = Counter(training.tone.tolist()).most_common(1)[0][0]
    rows = curve_rows(validation)
    result: Row = {
        "parts": {one: describe(data.load(one)) for one in data.TRAINING_PARTS},
        "sentences_of_the_validation_also_read_in_training": round(
            float(np.isin(validation.text, training.text).mean()), 4
        ),
        "most_frequent": {
            "tone": int(most),
            "named": round(float(np.mean(validation.tone == most)), 4),
        },
        "nearest_shape": {},
    }
    for by in ("shape", "both"):
        answers = pitch_measure.nearest(rows, shapes.shapes(), by)
        named = np.full(len(validation), most)
        named[[row["at"] for row in rows]] = answers
        everything = [
            {"id": str(validation.sentence_id[one]), "tone": int(tone)}
            for one, tone in zip(validation.sentence, validation.tone, strict=True)
        ]
        result["nearest_shape"][by] = {
            "named": round(pitch_measure.share(everything, named.tolist()), 4),
            "interval": pitch_measure.interval(everything, named.tolist(), CONFIG["seed"]),
            "named_of_those_with_a_curve": round(pitch_measure.share(rows, answers), 4),
            "by_tone": {
                str(tone): round(float(np.mean(named[validation.tone == tone] == tone)), 4)
                for tone in data.TONES
            },
        }
    pitch_run.write_json(RESULTS, result)
    print(json.dumps(result, indent=1))


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    stages = parser.add_subparsers(dest="stage", required=True)
    stages.add_parser("fetch")
    stages.add_parser("align").add_argument("--limit", type=int, help="only so many, to time it")
    stages.add_parser("build").add_argument(
        "files", nargs="*", choices=["train", "test-sets"], default=["train", "test-sets"]
    )
    stages.add_parser("baseline")
    options = parser.parse_args()
    if options.stage == "align":
        align(options.limit)
    elif options.stage == "build":
        build(options.files)
    else:
        {"fetch": fetch, "baseline": baseline}[options.stage]()


if __name__ == "__main__":
    main()
