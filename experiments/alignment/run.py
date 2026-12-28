"""How exact is our alignment, and should another aligner replace it? Stages, in this order:

    corpus     part of CSMSC with all its hand-checked times (about 290 MB)
    sample     draw the sentences, and write each as a 16 kHz recording with its text
    align      --system ours | mms | qwen | mfa   (mfa needs the image, see tools/mfa)
    report     choose settings, apply the rule, write results.json
    pictures   the learners' sentences where ours and MFA differ most
    silence    a limit for silence that follows the noise; needs `align` of ours and mfa

    nice -n 15 uv run --group experiments python experiments/alignment/run.py sample

Everything but results.json stays in data/experiments/alignment/. `align` continues where it
stopped.
"""

import argparse
import functools
import itertools
import json
import random
import resource
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "mfa")]

import measure  # noqa: E402
import mfa  # noqa: E402

from mandarin_speech_coach import acoustic, alignment, audio  # noqa: E402
from mandarin_speech_coach.errors import SpeechCoachError  # noqa: E402
from mandarin_speech_coach.phrase import parse_phrase, require_known  # noqa: E402
from mandarin_speech_coach.pinyin import is_chinese  # noqa: E402

OUTPUT = ROOT / "data" / "experiments" / "alignment"
CORPUS = OUTPUT / "csmsc"
RECORDINGS = OUTPUT / "recordings"
CONFIG: dict[str, Any] = json.loads((HERE / "config.json").read_text("utf-8"))
SYSTEMS = ("ours", "mms", "qwen", "mfa")
MEGABYTE = 1024**2
HISSING = frozenset("j q x z c s zh ch sh f".split())

Item = dict[str, Any]
Times = list[list[float]]


# ---------- data ------------------------------------------------------------------------------


def corpus() -> None:
    """The archive can be read from any file in it, so its first part and its end are enough."""
    url, size = CONFIG["csmsc"]["archive"], CONFIG["csmsc"]["bytes"]
    parts = OUTPUT / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    CORPUS.mkdir(exist_ok=True)
    step = 33 * MEGABYTE
    ranges = {f"start-{n}.bin": (n * step, (n + 1) * step - 1) for n in range(8)}
    ranges["end.bin"] = (size - 30 * MEGABYTE, size - 1)

    def fetch(name: str) -> None:
        first, last = ranges[name]
        path = parts / name
        if not path.exists() or path.stat().st_size != last - first + 1:
            command = [
                "curl",
                "-sSf",
                "--retry",
                "3",
                "-r",
                f"{first}-{last}",
                "-o",
                str(path),
                url,
            ]
            subprocess.run(command, check=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, ranges))
    start = b"".join((parts / f"start-{n}.bin").read_bytes() for n in range(8))
    end = (parts / "end.bin").read_bytes()
    first = end.index(b"PhoneLabeling\\000001.interval") - 32
    (parts / "start.rar").write_bytes(start)
    (parts / "labels.rar").write_bytes(start[:20] + end[first:])
    # The first part ends inside a recording: an error after unpacking everything before it.
    subprocess.run(["bsdtar", "-xf", parts / "start.rar", "-C", CORPUS], check=False)
    subprocess.run(["bsdtar", "-xf", parts / "labels.rar", "-C", CORPUS], check=True)
    last_one = max((CORPUS / "Wave").glob("*.wav"))
    last_one.unlink()
    print(len(list((CORPUS / "Wave").glob("*.wav"))), "recordings")


def csmsc_items() -> list[Item]:
    (prosody,) = (CORPUS / "ProsodyLabeling").glob("*.txt")
    texts = {}
    for line in prosody.read_text(encoding="utf-8-sig").splitlines():
        name, _, text = line.partition("\t")
        if name:
            # `#2` marks how strong a break is.
            first, *others = text.strip().split("#")
            texts[name] = first + "".join(one[1:] for one in others)

    items: list[Item] = []
    names = sorted(path.stem for path in (CORPUS / "Wave").glob("*.wav"))
    for part in ("choose", "report"):
        limits = CONFIG["csmsc"][part]
        pool = [one for one in names if limits["from"] <= int(one) <= limits.get("to", 10_000)]
        random.Random(CONFIG["seed"]).shuffle(pool)
        taken = passed_over = 0
        for name in pool:
            if taken == limits["sentences"]:
                break
            labels = (CORPUS / "PhoneLabeling" / f"{name}.interval").read_text("utf-8")
            syllables = measure.read_labels(labels)
            characters = [one for one in texts[name] if is_chinese(one)]
            if syllables is None or len(syllables) != len(characters):
                passed_over += 1
                continue
            taken += 1
            items.append(
                {
                    "id": name,
                    "set": part,
                    "text": texts[name],
                    "source": str(CORPUS / "Wave" / f"{name}.wav"),
                    "truth": [[one.start, one.end] for one in syllables],
                    "finals": [one.final for one in syllables],
                    "initials": [one.initial for one in syllables],
                    "labels": [one.label for one in syllables],
                }
            )
        print(part, taken, "sentences,", passed_over, "passed over")
    return items


def ompal_items() -> list[Item]:
    """One sentence of each learner, and a few more. The texts are in traditional characters."""
    from opencc import OpenCC

    base = "https://raw.githubusercontent.com/phantomhsieh/OMPAL-corpus"
    base += f"/{CONFIG['ompal']['revision']}"
    folder = OUTPUT / "ompal"
    folder.mkdir(exist_ok=True)

    def fetch(remote: str) -> Path:
        path = folder / Path(remote).name
        if not path.exists():
            with urllib.request.urlopen(f"{base}/{remote}", timeout=60) as answer:
                path.write_bytes(answer.read())
        return path

    scores = json.loads(fetch("non-native_scores.json").read_text("utf-8"))
    simplified = OpenCC("tw2s")
    vocabulary = frozenset(acoustic.baseline().vocabulary)
    names = sorted(scores)
    random.Random(CONFIG["seed"]).shuffle(names)
    usable = defaultdict(list)
    lacking = set()
    for name in names:
        text = simplified.convert(scores[name]["text"])
        unknown = {one for one in text if one not in vocabulary}
        lacking |= unknown
        if not unknown:
            usable[name[:6]].append((name, text))
    print(f"OMPAL: {sum(map(len, usable.values()))} of {len(names)} usable; lacking {lacking}")
    chosen = [found.pop(0) for _, found in sorted(usable.items())]
    rest = [one for _, found in sorted(usable.items()) for one in found]
    more = max(0, CONFIG["ompal"]["sentences"] - len(chosen))
    chosen += random.Random(CONFIG["seed"]).sample(rest, more)
    items = []
    for name, text in chosen:
        speaker = f"SPEAKER{name[1:6]}"
        items.append(
            {"id": name, "set": "learners", "text": text, "source": f"wav/{speaker}/{name}.wav"}
        )
    with ThreadPoolExecutor(8) as pool:
        for item, path in zip(items, pool.map(fetch, [one["source"] for one in items])):
            item["source"] = str(path)
    return items


def sample() -> None:
    items = [*csmsc_items(), *ompal_items()]
    for item in items:
        # MFA adapts to a speaker; the two sets of CSMSC must not help each other.
        speaker = item["id"][:6] if item["set"] == "learners" else item["set"]
        item["wav"] = f"{speaker}/{item['id']}.wav"
        path = RECORDINGS / item["wav"]
        path.parent.mkdir(parents=True, exist_ok=True)
        mfa.write_wave(path, audio.decode(Path(item.pop("source")).read_bytes()))
        path.with_suffix(".txt").write_text(item["text"], encoding="utf-8")
    write_json(OUTPUT / "items.json", items)


# ---------- systems ---------------------------------------------------------------------------


def ours() -> Callable[[np.ndarray, str], Any]:
    model = acoustic.baseline()

    def run(samples: np.ndarray, text: str) -> Any:
        syllables = parse_phrase(text)
        require_known(syllables, frozenset(model.vocabulary))
        sound = audio.trim(samples)
        spikes = alignment.align(
            model.log_probabilities(sound.samples),
            [model.vocabulary[one.character] for one in syllables],
            model.blank,
        )
        return [[one.start * model.frame_seconds, one.end * model.frame_seconds] for one in spikes]

    return run


class Mms(acoustic.Wav2Vec2):
    """The library's class, for a model that is stored in another format."""

    def __init__(self, name: str, revision: str) -> None:
        import torch
        from huggingface_hub import hf_hub_download
        from transformers import Wav2Vec2ForCTC

        self.name, self.revision = name, revision
        vocabulary = Path(hf_hub_download(name, "vocab.json", revision=revision))
        self.vocabulary = json.loads(vocabulary.read_text("utf-8"))
        self._device = "mps" if torch.backends.mps.is_available() else "cpu"
        network: Any = Wav2Vec2ForCTC.from_pretrained(name, revision=revision, dtype=torch.float32)
        self._network = network.eval().to(self._device)
        self.blank = self.vocabulary["<blank>"]
        self.frame_seconds = network.config.inputs_to_logits_ratio / 16_000


def mms() -> Callable[[np.ndarray, str], Any]:
    model = Mms(**CONFIG["mms"])

    def run(samples: np.ndarray, text: str) -> Any:
        letters = [one.pinyin[:-1].replace("ü", "u") for one in parse_phrase(text)]
        sound = audio.trim(samples)
        spikes = alignment.align(
            model.log_probabilities(sound.samples),
            [model.vocabulary[one] for word in letters for one in word],
            model.blank,
        )
        ends = list(itertools.accumulate(len(word) for word in letters))
        return [
            [
                spikes[end - len(word)].start * model.frame_seconds,
                spikes[end - 1].end * model.frame_seconds,
            ]
            for word, end in zip(letters, ends, strict=True)
        ]

    return run


def qwen() -> Callable[[np.ndarray, str], Any]:
    import torch
    from transformers import AutoProcessor
    from transformers.models.qwen3_asr import Qwen3ASRForTokenClassification

    name, revision = CONFIG["qwen"]["name"], CONFIG["qwen"]["revision"]
    processor: Any = AutoProcessor.from_pretrained(name, revision=revision)
    model: Any = Qwen3ASRForTokenClassification.from_pretrained(
        name, revision=revision, dtype=torch.bfloat16
    )
    model = model.eval().to("mps" if torch.backends.mps.is_available() else "cpu")

    def run(samples: np.ndarray, text: str) -> Any:
        inputs, words = processor.prepare_forced_aligner_inputs(
            audio=samples, transcript=text, language="Chinese"
        )
        inputs = inputs.to(model.device, model.dtype)
        with torch.inference_mode():
            logits = model(**inputs).logits
        (units,) = processor.decode_forced_alignment(
            logits=logits,
            input_ids=inputs["input_ids"],
            word_lists=words,
            timestamp_token_id=model.config.timestamp_token_id,
        )
        heard = "".join(one["text"] for one in units)
        if heard != "".join(one for one in text if is_chinese(one)) or len(heard) != len(units):
            raise SpeechCoachError(f"units are not single characters: {heard}")
        return [[float(one["start_time"]), float(one["end_time"])] for one in units]

    return run


def align(system: str) -> None:
    items = read_json(OUTPUT / "items.json")
    if system == "mfa":
        align_mfa(items)
        return
    path = OUTPUT / f"{system}.jsonl"
    done = {row["id"] for row in read_rows(system)} if path.exists() else set()
    pending = [one for one in items if one["id"] not in done]
    if not pending:
        return
    run = {"ours": ours, "mms": mms, "qwen": qwen}[system]()
    with path.open("a", encoding="utf-8") as file:
        for number, item in enumerate(pending, 1):
            samples = audio.decode((RECORDINGS / item["wav"]).read_bytes())
            row = {"id": item["id"], "audio": samples.size / audio.SAMPLE_RATE}
            started = time.perf_counter()
            try:
                row["times"] = run(samples, item["text"])
            except SpeechCoachError as error:
                row["error"] = str(error)
            row["seconds"] = round(time.perf_counter() - started, 4)
            row["peak_gb"] = round(memory(), 2)
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            if number % 100 == 0 or number == len(pending):
                print(f"{system}: {number}/{len(pending)}, {memory():.1f} GB", flush=True)
            if memory() > 5:
                raise SystemExit("stopped because of its memory; run again to continue")


def align_mfa(items: list[Item]) -> None:
    grids = OUTPUT / "textgrids"
    started = time.perf_counter()
    mfa.align(RECORDINGS, grids)
    seconds = time.perf_counter() - started
    with (OUTPUT / "mfa.jsonl").open("w", encoding="utf-8") as file:
        for item in items:
            grid = (grids / item["wav"]).with_suffix(".TextGrid")
            row: Item = {"id": item["id"], "seconds": seconds / len(items)}
            found = mfa.read_textgrid(grid.read_text("utf-8")) if grid.exists() else []
            if [one.pinyin for one in found] == mfa.as_words(item["text"]).split():
                row["times"] = [[one.start, one.end] for one in found]
                row["finals"] = [final_start(one) for one in found]
                row["phones"] = [[phone.label for phone in one.phones] for one in found]
            else:
                row["error"] = "no alignment"
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"mfa: {len(items)} in {seconds:.0f} s")


def final_start(syllable: mfa.AlignedSyllable) -> float:
    labels = [one.label for one in syllable.phones]
    if len(labels) > 1 and mfa.has_initial(labels):
        return syllable.phones[1].start
    return syllable.start


def memory() -> float:
    """Peak in GB, with the GPU memory that macOS does not count for the process."""
    import torch

    used = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if torch.backends.mps.is_available():
        used += torch.mps.driver_allocated_memory()
    return used / 1024**3


# ---------- report ----------------------------------------------------------------------------


@functools.cache
def sound_of(wav: str, shortest_pause: float) -> audio.Recording:
    return audio.trim(audio.decode((RECORDINGS / wav).read_bytes()), shortest_pause)


def widened(item: Item, spikes: Times, border: float, pause: float, growth: float) -> Times:
    sound = sound_of(item["wav"], pause)
    duration = sound.samples.size / audio.SAMPLE_RATE
    stretches = [(start, end) for start, end in spikes]
    found = alignment.widen(stretches, sound.silences, duration, border, growth)
    return [[sound.offset + start, sound.offset + end] for start, end in found]


def flat(rows: list[list[Any]]) -> list[Any]:
    return [one for row in rows for one in row]


def choose(items: list[Item], rows: dict[str, Item]) -> dict[str, Any]:
    """The settings with the most borders within the limit, after removing the offset."""
    within = CONFIG["rule"]["within_seconds"]
    tried: list[dict[str, Any]] = []
    known = [one for one in items if "times" in rows[one["id"]]]
    for values in itertools.product(*CONFIG["settings_to_try"].values()):
        errors: list[float] = []
        for item in known:
            found = widened(item, rows[item["id"]]["times"], *values)
            errors += flat(measure.border_errors(found, item["truth"]))
        offset = float(np.median(errors))
        share = float(np.mean(np.abs(np.array(errors) - offset) <= within))
        tried.append({"settings": values, "offset": round(offset, 4), "within": round(share, 4)})
    current = (alignment.BORDER, audio.MIN_PAUSE_SECONDS, alignment.MAX_GROWTH_SECONDS)
    now = next(one for one in tried if one["settings"] == current)
    best = max(tried, key=lambda one: one["within"])
    better = best["within"] - now["within"] >= CONFIG["rule"]["new_defaults_need_a_gain_of"]
    return {"sentences": len(known), "now": now, "best": best, "better": better, "tried": tried}


def report() -> None:
    rule = CONFIG["rule"]
    within = rule["within_seconds"]
    items = read_json(OUTPUT / "items.json")
    sets = {name: [one for one in items if one["set"] == name] for name in ("choose", "report")}
    learners = [one for one in items if one["set"] == "learners"]
    raw = {name: {row["id"]: row for row in read_rows(name)} for name in SYSTEMS}

    chosen = {name: choose(sets["choose"], raw[name]) for name in ("ours", "mms")}
    settings = {
        "ours": chosen["ours"]["best" if chosen["ours"]["better"] else "now"]["settings"],
        "mms": chosen["mms"]["best"]["settings"],
    }

    def times(system: str, item: Item) -> Times | None:
        found = raw[system][item["id"]].get("times")
        if found is None or system not in settings:
            return found
        return widened(item, found, *settings[system])

    def errors_of(system: str, part: list[Item]) -> dict[str, list[list[float]]]:
        found = {}
        for item in part:
            if (one := times(system, item)) is not None:
                found[item["id"]] = measure.border_errors(one, item["truth"])
        return found

    offsets = {
        name: round(float(np.median(flat(flat(list(errors_of(name, sets["choose"]).values()))))), 4)
        for name in SYSTEMS
    }
    errors = {name: errors_of(name, sets["report"]) for name in SYSTEMS}
    common = [one for one in sets["report"] if all(one["id"] in errors[name] for name in SYSTEMS)]
    kinds = {one["id"]: measure.border_kinds(one["truth"]) for one in sets["report"]}

    systems = {}
    for name in SYSTEMS:
        offset = offsets[name]
        own = errors[name]
        by_sentence = {key: flat(rows) for key, rows in own.items()}
        shared = [error for one in common for error in by_sentence[one["id"]]]
        by_kind = defaultdict(list)
        for key, rows in own.items():
            for pair, names in zip(rows, kinds[key], strict=True):
                for error, kind in zip(pair, names, strict=True):
                    by_kind[kind].append(error)
        used = [raw[name][one["id"]] for one in sets["report"]]
        done = [one for one in used if "times" in one]
        both = flat(list(by_sentence.values()))
        systems[name] = {
            "offset_ms": round(offset * 1000, 1),
            "sentences": len(own),
            "failures": len(sets["report"]) - len(own),
            "own": measure.summary(both, offset, within),
            "own_interval": measure.share_interval(by_sentence, offset, within, CONFIG["seed"]),
            "own_without_removing_the_offset": measure.summary(both, 0, within),
            "common": measure.summary(shared, offset, within),
            "starts": measure.summary([one[0] for one in flat(list(own.values()))], offset, within),
            "ends": measure.summary([one[1] for one in flat(list(own.values()))], offset, within),
            "by_kind": {
                kind: measure.summary(found, offset, within)
                for kind, found in sorted(by_kind.items())
            },
            "seconds_per_sentence": round(float(np.median([one["seconds"] for one in done])), 3),
            "peak_gb": max((one.get("peak_gb", 0) for one in done), default=0),
        }
        if name != "mfa":
            speed = sum(one["seconds"] for one in done) / sum(one["audio"] for one in done)
            systems[name]["seconds_per_second_of_audio"] = round(speed, 3)

    results = {
        "sentences": {name: len(part) for name, part in sets.items()} | {"common": len(common)},
        "chosen": chosen,
        "settings_used": settings,
        "systems": systems,
        "decision": decide(systems),
        "finals": finals(sets, raw["mfa"], offsets, times),
        "learners": distances(sets["report"], learners, raw["mfa"], offsets, times),
        "looked_at_afterwards": afterwards(sets, learners, raw, offsets, times),
        "errors_ms": {
            name: {
                key: [[round(one * 1000) for one in pair] for pair in rows]
                for key, rows in found.items()
            }
            for name, found in errors.items()
        },
    }
    write_results(results)
    brief = {key: value for key, value in results.items() if key != "errors_ms"}
    brief["chosen"] = {
        name: {key: value for key, value in one.items() if key != "tried"}
        for name, one in chosen.items()
    }
    print(json.dumps(brief, ensure_ascii=False, indent=1))


def decide(systems: dict[str, Any]) -> dict[str, Any]:
    rule = CONFIG["rule"]
    passes = {name: one["own"]["within"] >= rule["share_to_pass"] for name, one in systems.items()}
    if passes["ours"]:
        plain = systems["ours"]["own_without_removing_the_offset"]["within"]
        return {
            "keep": "ours",
            "passes": passes,
            "offset_needed_to_pass": plain < rule["share_to_pass"],
        }
    allowed = [name for name in systems if name not in rule["only_compared"]]
    fast = [
        name
        for name in allowed
        if passes[name] and systems[name]["seconds_per_sentence"] < rule["seconds_per_sentence"]
    ]
    best = max(fast or allowed, key=lambda name: systems[name]["common"]["within"])
    return {"use": best, "passes": passes, "none_passes": not fast}


def finals(sets: dict[str, list[Item]], mfa_rows: dict, offsets: dict, times: Callable) -> Any:
    """Where the final begins: MFA's answer, and ours with the usual length of the initial added."""
    lengths = defaultdict(list)
    for item in sets["choose"]:
        for (start, _), final, initial in zip(
            item["truth"], item["finals"], item["initials"], strict=True
        ):
            if initial:
                lengths[initial].append(final - start)
    usual = {initial: float(np.median(found)) for initial, found in lengths.items()}
    from_mfa: dict[str, list[float]] = {"glide_apart": [], "glide_melted_into_the_initial": []}
    estimated, fixed = [], []
    for item in sets["report"]:
        initials = item["initials"]
        row = mfa_rows[item["id"]]
        if "times" in row:
            for found, true, initial, label, phones in zip(
                row["finals"], item["finals"], initials, item["labels"], row["phones"], strict=True
            ):
                if initial:
                    kind = (
                        "glide_melted_into_the_initial" if melted(label, phones) else "glide_apart"
                    )
                    from_mfa[kind].append(found - offsets["mfa"] - true)
        mine = times("ours", item)
        if mine is not None:
            for (start, _), true, initial in zip(mine, item["finals"], initials, strict=True):
                if initial:
                    estimated.append(start - offsets["ours"] + usual.get(initial, 0.06) - true)
                    fixed.append(start - offsets["ours"] + 0.03 - true)
    return {
        "usual_length_of_initials_ms": {k: round(v * 1000) for k, v in sorted(usual.items())},
        "mfa": {kind: measure.summary(found) for kind, found in from_mfa.items()},
        "ours_plus_usual_length": measure.summary(estimated),
        "ours_plus_30_ms": measure.summary(fixed),
    }


def melted(label: str, phones: list[str]) -> bool:
    """MFA writes 欢 as `xʷ a n`: the glide that the labels count to the final is in the initial."""
    has_glide = label[0] in "iuv" and label[1] in "aeo"
    return has_glide and not any(one in mfa.GLIDES for one in phones)


def distances(
    native: list[Item], learners: list[Item], mfa_rows: dict, offsets: dict, times: Callable
) -> dict[str, Any]:
    """How far ours is from MFA where nobody marked the times, and where somebody did."""
    result: dict[str, Any] = {}
    shift = offsets["ours"] - offsets["mfa"]
    worst = []
    for name, part in (("csmsc", native), ("learners", learners)):
        found = []
        for item in part:
            mine, theirs = times("ours", item), mfa_rows[item["id"]].get("times")
            if mine is None or theirs is None:
                continue
            errors = flat(measure.border_errors(mine, theirs))
            found += errors
            if name == "learners":
                far = [abs(one - shift) for one in errors]
                worst.append((round(float(np.percentile(far, 90)), 3), item["id"], mine, theirs))
        result[name] = measure.summary(found, shift)
    worst.sort(key=lambda one: -one[0])
    write_json(OUTPUT / "worst.json", worst[:20])
    result["worst"] = [{"id": one[1], "p90_ms": round(one[0] * 1000)} for one in worst[:20]]
    return result


def afterwards(
    sets: dict[str, list[Item]], learners: list[Item], raw: dict, offsets: dict, times: Callable
) -> dict[str, Any]:
    """Questions that came up after the results were read. The decision does not use them."""
    late: dict[str, list[float]] = {"hissing": [], "other": []}
    for item in sets["report"]:
        if (mine := times("ours", item)) is None:
            continue
        kinds = measure.border_kinds(item["truth"])
        for found, true, kind, initial in zip(
            mine, item["truth"], kinds, item["initials"], strict=True
        ):
            if kind[0] != "inner":
                group = "hissing" if initial in HISSING else "other"
                late[group].append(found[0] - true[0] - offsets["ours"])

    def slivers(system: str, part: list[Item]) -> dict[str, int]:
        found = [one for item in part if (one := times(system, item)) is not None]
        short = [len([1 for start, end in one if end - start < 0.06]) for one in found]
        return {
            "syllables": sum(map(len, found)),
            "shorter_than_60_ms": sum(short),
            "sentences": len(found),
            "sentences_with_one": sum(one > 0 for one in short),
        }

    agreement = {}
    for one, other in itertools.combinations(SYSTEMS, 2):
        shift = offsets[one] - offsets[other]
        by_sentence = [
            np.abs(np.array(flat(measure.border_errors(times(one, i), times(other, i)))) - shift)
            for i in learners
        ]
        agreement[f"{one} and {other}"] = {
            "within_50_ms": round(float((np.concatenate(by_sentence) <= 0.05).mean()), 3),
            "sentences_far_apart": len([e for e in by_sentence if np.percentile(e, 90) > 0.2]),
        }
    known = [one for one in sets["choose"] if "times" in raw["ours"][one["id"]]]
    return {
        "starts_after_silence": {name: measure.summary(found) for name, found in late.items()},
        "slivers": {
            "ours, csmsc": slivers("ours", sets["report"]),
            "ours, learners": slivers("ours", learners),
            "mms, learners": slivers("mms", learners),
        },
        "learners_agreement": agreement,
        "silence_limits": silence_limits(known, learners, raw),
    }


def silence_limits(known: list[Item], learners: list[Item], raw: dict) -> list[dict[str, Any]]:
    """Other values of ``audio.SILENCE_DB``: on the choosing sentences, and on learners by MFA."""
    groups = {
        "csmsc": (known, {one["id"]: one["truth"] for one in known}),
        "learners": (learners, {one["id"]: raw["mfa"][one["id"]]["times"] for one in learners}),
    }
    usual = audio.SILENCE_DB
    result = []
    for limit, pause in itertools.product((-30.0, -35.0, -40.0, -45.0), (0.15, 0.1)):
        row: dict[str, Any] = {"limit_db": limit, "shortest_pause": pause}
        for name, (part, truth) in groups.items():
            errors: list[float] = []
            kinds: list[str] = []
            for item in part:
                samples = audio.decode((RECORDINGS / item["wav"]).read_bytes())
                before = sound_of(item["wav"], audio.MIN_PAUSE_SECONDS).offset
                audio.SILENCE_DB = limit
                sound = audio.trim(samples, pause)
                audio.SILENCE_DB = usual
                moved = before - sound.offset
                spikes = [(a + moved, b + moved) for a, b in raw["ours"][item["id"]]["times"]]
                duration = sound.samples.size / audio.SAMPLE_RATE
                found = [
                    (sound.offset + start, sound.offset + end)
                    for start, end in alignment.widen(spikes, sound.silences, duration)
                ]
                errors += flat(measure.border_errors(found, truth[item["id"]]))
                kinds += flat(measure.border_kinds(truth[item["id"]]))
            near = np.abs(np.array(errors) - np.median(errors)) <= 0.05
            row[name] = {"all": round(float(near.mean()), 3)} | {
                kind: round(float(near[np.array(kinds) == kind].mean()), 3)
                for kind in ("edge", "pause", "inner")
            }
        result.append(row)
    return result


def silence() -> None:
    """Writes silence.json. The spikes stay those of the first run: only the filling differs."""
    config = CONFIG["silence"]
    rule = config["rule"]
    items = read_json(OUTPUT / "items.json")
    ours, theirs = ({row["id"]: row for row in read_rows(name)} for name in ("ours", "mfa"))
    known = [one for one in items if "times" in ours[one["id"]]]
    truth = {
        one["id"]: one["truth"] if "truth" in one else theirs[one["id"]]["times"] for one in known
    }
    groups = {
        name: [one for one in known if one["set"] == name]
        for name in ("choose", "learners", "report")
    }
    samples = {
        one["id"]: audio.decode((RECORDINGS / one["wav"]).read_bytes()) for one in known
    }  # about 200 MB

    offsets = {name: audio.trim(one).offset for name, one in samples.items()}

    def trimmed(key: str, pause: float, noise: tuple[float, float] | None) -> audio.Recording:
        usual = audio.SILENCE_DB
        if noise is not None:
            audio.SILENCE_DB = limit_by_noise(samples[key], *noise)
        try:
            return audio.trim(samples[key], pause)
        finally:
            audio.SILENCE_DB = usual

    def score(
        name: str, pause: float, noise: tuple[float, float] | None = None
    ) -> dict[str, float]:
        errors: list[float] = []
        kinds: list[str] = []
        late: list[float] = []
        for item in groups[name]:
            key = item["id"]
            sound = trimmed(key, pause, noise)
            moved = offsets[key] - sound.offset
            found = alignment.widen(
                [(start + moved, end + moved) for start, end in ours[key]["times"]],
                sound.silences,
                sound.samples.size / audio.SAMPLE_RATE,
            )
            times = [(sound.offset + start, sound.offset + end) for start, end in found]
            both = measure.border_errors(times, truth[key])
            names = measure.border_kinds(truth[key])
            errors += flat(both)
            kinds += flat(names)
            for (error, _), (kind, _), initial in zip(
                both, names, item.get("initials", [""] * len(both)), strict=True
            ):
                if kind != "inner" and initial in HISSING:
                    late.append(error)
        offset = np.median(errors)
        near = np.abs(np.array(errors) - offset) <= CONFIG["rule"]["within_seconds"]
        shares = {"all": near.mean()} | {
            kind: near[np.array(kinds) == kind].mean() for kind in ("edge", "pause", "inner")
        }
        if late:
            shares["hiss_after_silence"] = (np.abs(np.array(late) - offset) <= 0.05).mean()
        return {kind: round(float(share), 4) for kind, share in shares.items()}

    now = audio.MIN_PAUSE_SECONDS
    present = {name: score(name, now) for name in groups}
    tried: list[dict[str, Any]] = []
    for percentile, margin, pause in itertools.product(
        config["noise_percentile"], config["margin_db"], config["shortest_pause"]
    ):
        settings = {"percentile": percentile, "margin_db": margin, "shortest_pause": pause}
        scores = {name: score(name, pause, (percentile, margin)) for name in ("choose", "learners")}
        keeps = all(
            scores["learners"][kind] >= present["learners"][kind] - rule["learners_may_lose"]
            for kind in ("all", "edge")
        )
        tried.append({"settings": settings, "keeps_learners": keeps} | scores)
    allowed = [one for one in tried if one["keeps_learners"]]
    result: dict[str, Any] = {"present": present, "tried": tried, "candidate": None}
    if allowed:
        best = max(allowed, key=lambda one: one["choose"]["all"])
        gain = round(best["choose"]["all"] - present["choose"]["all"], 4)
        result |= {"candidate": best["settings"], "gain": gain}
        if gain >= rule["gain_needed"]:
            percentile, margin, pause = best["settings"].values()
            result["confirmation"] = score("report", pause, (percentile, margin))
            result["adopted"] = result["confirmation"]["all"] >= present["report"]["all"]
    result.setdefault("adopted", False)
    write_json(HERE / "silence.json", result)
    print("present", json.dumps(present))
    for one in tried:
        print(json.dumps(one))
    print(
        json.dumps(
            {key: result.get(key) for key in ("candidate", "gain", "confirmation", "adopted")}
        )
    )


def limit_by_noise(samples: np.ndarray, percentile: float, margin: float) -> float:
    """In dB below the loudest moment: low in a quiet room, and never above the usual limit."""
    step = audio.SAMPLE_RATE // 100
    moments = samples[: samples.size // step * step].reshape(-1, step)
    loudness = np.sqrt(np.mean(moments**2, axis=1)) + 1e-9
    noise = 20 * np.log10(np.percentile(loudness, percentile) / loudness.max()) + margin
    config = CONFIG["silence"]
    return float(np.clip(noise, config["lowest_db"], config["highest_db"]))


def pictures() -> None:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot

    pyplot.rcParams["font.sans-serif"] = ["Hiragino Sans GB", "Arial Unicode MS", "sans-serif"]
    items = {one["id"]: one for one in read_json(OUTPUT / "items.json")}
    folder = OUTPUT / "pictures"
    folder.mkdir(exist_ok=True)
    for number, (far, name, mine, theirs) in enumerate(read_json(OUTPUT / "worst.json"), 1):
        item = items[name]
        samples = audio.decode((RECORDINGS / item["wav"]).read_bytes())
        figure, axis = pyplot.subplots(figsize=(18, 5))
        axis.specgram(samples + 1e-6, NFFT=320, Fs=16_000, noverlap=240, vmin=-130, cmap="gray_r")
        axis.set_ylim(0, 9_600)
        characters = [one for one in item["text"] if is_chinese(one)]
        for borders, color, low, high in (
            (mine, "tab:red", 8_100, 9_500),
            (theirs, "tab:blue", 0, 8_000),
        ):
            for (start, end), character in zip(borders, characters, strict=True):
                axis.vlines([start], low, high, color=color, linewidth=1.4)
                axis.vlines([end], low, high, color=color, linewidth=0.8, linestyle=":")
                axis.text(
                    (start + end) / 2,
                    (low + min(high, 9_400)) / 2 if low else 7_500,
                    character,
                    color=color,
                    ha="center",
                    fontsize=13,
                )
        axis.set_title(f"{number}. {name}: ours red (top), MFA blue; 90% of borders within {far} s")
        figure.tight_layout()
        figure.savefig(folder / f"{number:02}-{name}.png", dpi=70)
        pyplot.close(figure)


# ---------- files -----------------------------------------------------------------------------


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(system: str) -> list[Item]:
    text = (OUTPUT / f"{system}.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def write_results(results: dict[str, Any]) -> None:
    """Indented, but with one line per sentence and per setting tried."""
    packed: dict[str, str] = {}

    def pack(value: Any) -> str:
        key = f"@{len(packed)}@"
        packed[f'"{key}"'] = json.dumps(value, ensure_ascii=False)
        return key

    results = json.loads(json.dumps(results))
    for one in results["chosen"].values():
        one["tried"] = [pack(row) for row in one["tried"]]
    results["errors_ms"] = {
        name: {key: pack(rows) for key, rows in found.items()}
        for name, found in results["errors_ms"].items()
    }
    text = json.dumps(results, ensure_ascii=False, indent=1)
    for key, value in packed.items():
        text = text.replace(key, value, 1)
    (HERE / "results.json").write_text(text + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    stages = {"corpus": corpus, "sample": sample, "report": report, "pictures": pictures}
    stages["silence"] = silence
    parser.add_argument("stage", choices=[*stages, "align"])
    parser.add_argument("--system", choices=SYSTEMS)
    arguments = parser.parse_args()
    if arguments.stage == "align":
        if arguments.system is None:
            parser.error("align needs --system")
        align(arguments.system)
    else:
        stages[arguments.stage]()


if __name__ == "__main__":
    main()
