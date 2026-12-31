"""Records the collection in both Gemini voices, checks every recording, and gives the good ones to
the app. It can be stopped at any time, and goes on where it was.

    uv run --env-file .env python experiments/phrases/record.py run --limit 15
    uv run python experiments/phrases/record.py report

With `--set` other recordings than those of the first two voices (`SETS`), each in a folder of its own.
Several are made one after the other, and the limit counts them together.

Under `data/phrases/`, which is ignored: `takes.jsonl` (every request that was paid for), `flac/`
(every take, uncompressed), `check-qwen.jsonl` (what the recognizer heard) and `published.jsonl` (the
takes that the app has although they were never heard as written).
"""

import argparse
import hashlib
import json
import random
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from datetime import date
from functools import partial
from pathlib import Path
from typing import Any

import av
import numpy as np
from hearing import as_written, repeated

from mandarin_speech_coach import google_voices
from mandarin_speech_coach.audio import SAMPLE_RATE, decode
from mandarin_speech_coach.errors import VoiceError
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase
from mandarin_speech_coach.phrases import collection
from mandarin_speech_coach.reference import (
    RATE,
    SLOW_VOICES,
    References,
    ReferenceVoice,
    impossible,
    speak,
    voice_named,
)

ROOT = Path(__file__).parents[2]
OUTPUT = ROOT / "data/phrases"
STORE = ROOT / "data/references"
RECOGNIZE = ROOT / "experiments/test-sets/recognize.py"
GUIDE = ROOT / "web/src/guide/guide.json"
EXAMPLES = ("你好，我很好", "他不是老师")
"""Those of the page's menu that are not in the collection."""
VOICES = (voice_named("gemini-kore"), voice_named("gemini-charon"))
SETS: dict[str, tuple[Path, tuple[ReferenceVoice, ...]]] = {
    "clear": (OUTPUT, VOICES),
    "slow": (ROOT / "data/phrases-slow", SLOW_VOICES),
    "clear-3.8": (
        ROOT / "data/phrases-3.8",
        (voice_named("gemini-3.8-charon"), voice_named("gemini-3.8-vindemiatrix")),
    ),
}
"""Two voices each. Google counts by model, so more at once would only be refused more often."""
SECOND = {
    "gemini-2.5-flash-tts": 0.00025,
    "gemini-3.1-flash-tts-preview": 0.0005,
    "gemini-3.8-flash-tts": 0.000225 if date.today() < date(2027, 1, 1) else 0.00045,
}
"""Dollars for a second of sound: 25 tokens, at $10 and $20 for a million, and for 3.8 at $9 until the
end of 2026 and $18 after it."""
REQUEST = 0.0001
"""Dollars for the text and the direction, rounded up."""
LOST = 0.002
"""Dollars for a request without an answer, which Google may have charged all the same."""
TAKES = 3
PAUSE = 7.0
"""Seconds from one request of a voice to the next. Google's limit is counted per minute and model."""
PAUSES = {"gemini-3.8-flash-tts": 10.0}
"""For a model with another limit: about 12 requests a minute, which two voices share."""
WAIT = (30.0, 600.0)
"""Seconds after a refusal, doubled each time, and the most."""
GIVE_UP = 15
"""Refusals in a row: about two hours."""
PORTION = 40
"""So many new takes are checked together."""
SEED = 30

Speak = Callable[[str, Sequence[PhraseSyllable], ReferenceVoice], np.ndarray]
Hear = Callable[[dict[str, Path]], dict[str, str]]


class NotThere(Exception):
    """Not a `VoiceError`, for which `References` would let another voice speak."""


class Takes:
    """All that was recorded and heard, on disk after every step. Shared by the threads."""

    def __init__(
        self,
        folder: Path,
        store: Path,
        phrases: Sequence[str],
        voices: Sequence[ReferenceVoice] = VOICES,
    ) -> None:
        self.folder, self._store, self.voices = folder, store, voices
        self.phrases = list(phrases)
        (folder / "flac").mkdir(parents=True, exist_ok=True)
        self._ledger = folder / "takes.jsonl"
        self._heard = folder / "check-qwen.jsonl"
        self._published = folder / "published.jsonl"
        self._lock = threading.RLock()
        self.rows: list[dict[str, Any]] = _lines(self._ledger)
        self.heard = {one["id"]: one["text"] for one in _lines(self._heard)}
        published = _lines(self._published)
        self._doubted = {one["id"] for one in published if not one.get("chosen")}
        """Given to the app all the same."""
        self._chosen = {one["id"] for one in published if one.get("chosen")}
        """Given to the app in place of an earlier good take."""
        self.most: dict[tuple[str, str], int] = {}
        """For a phrase and voice that may have more than `TAKES`."""
        self.again: dict[tuple[str, str], int] = {}
        """Said until there are so many takes, although one is in the app."""
        self._good: dict[str, bool] = {}
        self._of: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in self.rows:
            if row["take"]:
                self._of[row["phrase"], row["voice"]].append(row)
        self._stored = {
            (phrase, voice.id)
            for phrase in self.phrases
            for voice in self.voices
            if self._give(phrase, voice, None)
        }

    @property
    def spent(self) -> float:
        with self._lock:
            return sum(row["cost"] for row in self.rows)

    def of(self, phrase: str, voice: ReferenceVoice) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._of[phrase, voice.id])

    def stored(self, phrase: str, voice: ReferenceVoice) -> bool:
        with self._lock:
            return (phrase, voice.id) in self._stored

    def add(self, phrase: str, voice: ReferenceVoice, samples: np.ndarray) -> None:
        take = len(self.of(phrase, voice)) + 1
        name = hashlib.sha256(f"{voice.id} {phrase}".encode()).hexdigest()[:20] + f"-{take}"
        seconds = samples.size / RATE
        # Paid for, whatever happens to the file.
        cost = REQUEST + SECOND[voice.model] * seconds
        path = self.folder / "flac" / f"{name}.flac"
        write(path, samples, RATE)
        self._note(phrase, voice, take, cost, id=name, seconds=round(seconds, 2),
                   wrong=impossible(samples, len(parse_phrase(phrase)), voice.slow))  # fmt: skip

    def refused(self, phrase: str, voice: ReferenceVoice, why: str) -> None:
        """Google does not want to say this phrase. That counts as a take."""
        self._note(phrase, voice, len(self.of(phrase, voice)) + 1, REQUEST, id=None, wrong=why)

    def lost(self, phrase: str, voice: ReferenceVoice) -> None:
        self._note(phrase, voice, 0, LOST)

    def _note(
        self, phrase: str, voice: ReferenceVoice, take: int, cost: float, **more: Any
    ) -> None:
        row = {"phrase": phrase, "voice": voice.id, "take": take, "cost": round(cost, 6), **more}
        row["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with self._lock:
            with self._ledger.open("a", encoding="utf-8") as file:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
            self.rows.append(row)
            if take:
                self._of[phrase, voice.id].append(row)

    def unheard(self, voice: ReferenceVoice | None = None) -> list[dict[str, Any]]:
        with self._lock:
            return [
                row
                for row in self.rows
                if row["take"]
                and not row["wrong"]
                and row["id"] not in self.heard
                and (voice is None or row["voice"] == voice.id)
            ]

    def hear(self, found: dict[str, str]) -> None:
        with self._lock, self._heard.open("a", encoding="utf-8") as file:
            for id, text in found.items():
                file.write(json.dumps({"id": id, "text": text}, ensure_ascii=False) + "\n")
                self.heard[id] = text

    def good(self, row: dict[str, Any]) -> bool:
        if row["wrong"] or row["id"] not in self.heard:
            return False
        if row["id"] not in self._good:
            self._good[row["id"]] = as_written(row["phrase"], self.heard[row["id"]])
        return self._good[row["id"]]

    def publish(self) -> None:
        """Only a take that was heard as written reaches the app."""
        for phrase in self.phrases:
            for voice in self.voices:
                if self.stored(phrase, voice):
                    continue
                best = next((row for row in self.of(phrase, voice) if self.good(row)), None)
                if best and self._give(phrase, voice, self.folder / "flac" / f"{best['id']}.flac"):
                    with self._lock:
                        self._stored.add((phrase, voice.id))

    def in_app(self, phrase: str, voice: ReferenceVoice) -> dict[str, Any] | None:
        """The take that the app has, if it was made here."""
        rows = self.of(phrase, voice)
        if chosen := next((row for row in rows if row["id"] in self._chosen), None):
            return chosen
        first = next((row for row in rows if self.good(row)), None)
        return first or next((row for row in rows if row["id"] in self._doubted), None)

    def publish_doubted(self, phrase: str, voice: ReferenceVoice, take: dict[str, Any]) -> bool:
        """For the few that were never heard as written. Never replaces what the app has: a browser
        keeps a recording for a year."""
        if self.stored(phrase, voice):
            return False
        # Noted first: a note without a recording harms nothing, but not the other way round.
        with self._lock, self._published.open("a", encoding="utf-8") as file:
            file.write(json.dumps({"id": take["id"], "phrase": phrase}, ensure_ascii=False) + "\n")
            self._doubted.add(take["id"])
        if not self._give(phrase, voice, self.folder / "flac" / f"{take['id']}.flac"):
            return False
        with self._lock:
            self._stored.add((phrase, voice.id))
        return True

    def choose(self, phrase: str, voice: ReferenceVoice, take: dict[str, Any]) -> None:
        """In place of what the app has. A browser that has played that keeps it for a year."""
        with self._lock, self._published.open("a", encoding="utf-8") as file:
            row = {"id": take["id"], "phrase": phrase, "chosen": True}
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            self._chosen.add(take["id"])
        samples = read(self.folder / "flac" / f"{take['id']}.flac")
        References(self._store).put(phrase, voice, samples)
        with self._lock:
            self._stored.add((phrase, voice.id))

    def _give(self, phrase: str, voice: ReferenceVoice, file: Path | None) -> bool:
        """To the store of the app. Without a file it only says whether something is there."""

        def saved(_: str, __: Sequence[PhraseSyllable], asked: ReferenceVoice) -> np.ndarray:
            if file is None or asked is not voice:
                raise NotThere
            return read(file)

        try:
            return References(self._store, saved).get(phrase, voice).voice == voice.id
        except NotThere:
            return False

    def wanted(self, voice: ReferenceVoice) -> str | None:
        """The next phrase to say. First every phrase once, and only then the doubted ones again."""
        again = []
        for phrase in self.phrases:
            key, takes = (phrase, voice.id), self.of(phrase, voice)
            if len(takes) < self.again.get(key, 0):
                return phrase
            if self.stored(phrase, voice):
                continue
            if not takes:
                return phrase
            waiting = any(not row["wrong"] and row["id"] not in self.heard for row in takes)
            if (
                not waiting
                and len(takes) < self.most.get(key, TAKES)
                and not any(map(self.good, takes))
            ):
                again.append(phrase)
        return again[0] if again else None


def record(
    takes: Takes,
    limit: float,
    speak: Speak,
    hear: Hear,
    sleep: Callable[[float], object] | None = None,
    say: Callable[[str], object] = print,
) -> str | None:
    """Until all is done, or the reason why it stopped."""
    stop = threading.Event()
    wait = sleep or stop.wait
    reasons: list[str] = []

    def halt(reason: str) -> None:
        reasons.append(reason)
        stop.set()

    def voice_thread(voice: ReferenceVoice) -> None:
        refusals = 0
        pause_after = PAUSES.get(voice.model, PAUSE)
        while not stop.is_set():
            # What the other voice is saying now is not in the ledger yet, and costs under a cent.
            if takes.spent + 0.02 > limit:
                return halt(f"The limit of ${limit:.2f} is reached.")
            # Asked first: what is heard in the meantime may have to be said again.
            waiting = takes.unheard(voice)
            phrase = takes.wanted(voice)
            if phrase is None:
                if not waiting:
                    return
                wait(2)
                continue
            began = time.monotonic()
            try:
                samples = speak(phrase, parse_phrase(phrase), voice)
            except VoiceError as error:
                if error.status in (401, 403):
                    return halt(str(error))
                if error.status == 400:
                    takes.refused(phrase, voice, str(error))
                    wait(pause_after)
                    continue
                if error.status is None:
                    takes.lost(phrase, voice)
                refusals += 1
                if refusals == GIVE_UP:
                    return halt(f"{voice.name}: {GIVE_UP} refusals in a row. {error}")
                pause = min(WAIT[0] * 2 ** (refusals - 1), WAIT[1])
                say(f"{voice.name}: {str(error)[:90]} Waits {pause:.0f} s.")
                wait(pause)
                continue
            refusals = 0
            takes.add(phrase, voice, samples)
            wait(max(0.0, pause_after - (time.monotonic() - began)))

    def guarded(voice: ReferenceVoice) -> None:
        try:
            voice_thread(voice)
        except Exception as error:  # a thread would die in silence
            halt(f"{voice.name}: {type(error).__name__}: {error}")

    threads = [
        threading.Thread(target=guarded, args=(voice,), daemon=True) for voice in takes.voices
    ]
    for one in threads:
        one.start()
    failures = 0
    try:
        while True:
            speaking = any(one.is_alive() for one in threads)
            new = takes.unheard()
            # At the end, or when both voices only wait to know what to repeat, a few are enough.
            idle = all(takes.wanted(voice) is None for voice in takes.voices)
            if len(new) >= PORTION or new and (idle or not speaking):
                files = {row["id"]: takes.folder / f"flac/{row['id']}.flac" for row in new}
                try:
                    takes.hear(hear(files))
                except (subprocess.SubprocessError, OSError) as error:
                    failures += 1
                    say(f"The recognizer failed: {error}")
                    if failures == 3:  # recording without a check would only cost money
                        halt("The recognizer failed three times in a row.")
                        break
                    wait(60)
                    continue
                failures = 0
                takes.publish()
                say(f"{time.strftime('%H:%M')} {summary(takes)}")
            elif not speaking:
                break
            else:
                time.sleep(0.01 if sleep else 2)
    finally:
        stop.set()
        for one in threads:
            one.join(60)
    return reasons[0] if reasons else None


def recognize(files: dict[str, Path], folder: Path = OUTPUT / "check") -> dict[str, str]:
    """Qwen3-ASR, in a process of its own that gives its memory back. Empties the folder."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.iterdir():
        old.unlink()
    jobs = []
    for id, file in files.items():
        wav = folder / f"{id}.wav"
        write(wav, (decode(file.read_bytes()).clip(-1, 1) * 32_767).astype(np.int16), SAMPLE_RATE)
        jobs.append({"id": id, "wav": str(wav)})
    (folder / "jobs.json").write_text(json.dumps(jobs), "utf-8")
    command = ["nice", "-n", "15", "uv", "run", str(RECOGNIZE), "qwen", str(folder / "jobs.json")]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, cwd=folder, timeout=3600)
    return {one["id"]: one["text"] for one in _lines(folder / "jobs-qwen.jsonl")}


def summary(takes: Takes) -> str:
    parts = []
    for voice in takes.voices:
        stored = sum(takes.stored(one, voice) for one in takes.phrases)
        rows = [row for one in takes.phrases for row in takes.of(one, voice)]
        first = [
            row for row in rows if row["take"] == 1 and (row["wrong"] or row["id"] in takes.heard)
        ]
        doubted = sum(not takes.good(row) for row in first)
        parts.append(
            f"{voice.name}: {stored} of {len(takes.phrases)} in the app, {len(rows)} takes, "
            f"{doubted} of {len(first)} first takes doubted, "
            f"{sum(twice(takes, row) for row in first)} of them said twice"
        )
    return "; ".join(parts) + f"; ${takes.spent:.2f}"


def twice(takes: Takes, row: dict[str, Any]) -> bool:
    """A smaller fault than another word."""
    return not row["wrong"] and repeated(row["phrase"], takes.heard.get(row["id"], ""))


def trial(takes: Takes, count: int) -> list[str]:
    """Phrases that nobody has said yet: as many of one syllable as of two and of more, because the
    short ones are the difficult ones."""
    kinds: list[list[str]] = [[], [], []]
    for phrase in takes.phrases:
        if not any(takes.stored(phrase, one) or takes.of(phrase, one) for one in takes.voices):
            kinds[min(len(parse_phrase(phrase)), 3) - 1].append(phrase)
    rng = random.Random(SEED)
    return [one for kind in kinds for one in rng.sample(kind, min(count // 3, len(kind)))]


def report(takes: Takes) -> None:
    print(summary(takes))
    for voice in takes.voices:
        wrong = Counter(
            str(row["wrong"])
            for one in takes.phrases
            for row in takes.of(one, voice)
            if row["wrong"]
        )
        failed = [
            (one, takes.of(one, voice))
            for one in takes.phrases
            if not takes.stored(one, voice) and takes.of(one, voice)
        ]
        print(f"\n{voice.name}: {len(failed)} not in the app after a take. {dict(wrong)}")
        # Those that were at least once only said twice come last: a small fault.
        for phrase, rows in sorted(failed, key=lambda one: any(twice(takes, r) for r in one[1])):
            heard = [str(takes.heard.get(row["id"], row["wrong"])) for row in rows]
            note = "  (said twice)" if any(twice(takes, row) for row in rows) else ""
            print(f"  {phrase}: {' | '.join(heard)}{note}")


def write(path: Path, samples: np.ndarray, rate: int) -> None:
    """Without loss. Named only when it is complete."""
    codec = {".flac": "flac", ".wav": "pcm_s16le"}[path.suffix]
    unfinished = path.with_name(f"{path.name}.part")
    with av.open(str(unfinished), "w", format=path.suffix[1:]) as container:
        stream = container.add_stream(codec, rate=rate, layout="mono")
        assert isinstance(stream, av.AudioStream)
        frame = av.AudioFrame.from_ndarray(
            samples.astype(np.int16)[None], format="s16", layout="mono"
        )
        frame.sample_rate = rate
        container.mux(stream.encode(frame))
        container.mux(stream.encode(None))
    unfinished.replace(path)


def read(path: Path) -> np.ndarray:
    with av.open(str(path)) as container:
        blocks = [frame.to_ndarray().reshape(-1) for frame in container.decode(audio=0)]
    return np.concatenate(blocks).astype(np.int16)


def _lines(path: Path) -> list[dict[str, Any]]:
    """A run that was killed may have left half a line at the end. The next one begins a new line."""
    found = []
    text = path.read_text("utf-8") if path.exists() else ""
    if text and not text.endswith("\n"):
        with path.open("a", encoding="utf-8") as file:
            file.write("\n")
    for line in text.splitlines():
        try:
            found.append(json.loads(line))
        except json.JSONDecodeError:
            print(f"{path.name}: a line cannot be read: {line[:80]}", file=sys.stderr)
    return found


def recorded(name: str = "clear") -> Takes:
    """Of the whole collection, and for the newer voices of all else that the page offers."""
    folder, voices = SETS[name]
    texts = [one.text for one in collection()]
    if name != "clear":
        words = json.loads(GUIDE.read_text("utf-8"))["words"]
        texts += [one for one in dict.fromkeys([*words, *EXAMPLES]) if one not in set(texts)]
    return Takes(folder, STORE, texts, voices)


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("stage", choices=("run", "report"))
    parser.add_argument("--set", nargs="+", default=["clear"], choices=SETS, dest="sets")
    parser.add_argument("--limit", type=float, help="dollars, of all runs of these sets together")
    parser.add_argument("--trial", type=int, help="only so many phrases, short and long ones")
    given = parser.parse_args(arguments)
    if given.stage == "run" and given.limit is None:
        parser.error("run needs a --limit in dollars")
    if given.stage == "report":
        for name in given.sets:
            report(recorded(name))
        return
    google_voices.login.headers()  # a wrong login ends it here, before anything is sent
    for name in given.sets:
        takes = recorded(name)
        if given.trial:
            takes.phrases = trial(takes, given.trial)
        others = sum(recorded(one).spent for one in given.sets if one != name)
        hear = partial(recognize, folder=takes.folder / "check")
        print(f"{time.strftime('%H:%M')} {summary(takes)}", flush=True)
        say = partial(print, flush=True)
        if reason := record(takes, given.limit - others, speak, hear, say=say):
            sys.exit(f"{time.strftime('%H:%M')} {reason}")
    print(f"{time.strftime('%H:%M')} Done.", flush=True)


if __name__ == "__main__":
    main()
