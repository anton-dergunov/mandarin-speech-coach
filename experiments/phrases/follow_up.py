"""A second, small run over the recordings of Gemini 3.8, after Whisper has heard them.

    uv run python experiments/phrases/follow_up.py --dry-run        # what it would ask for
    uv run --env-file .env python experiments/phrases/follow_up.py --limit 2

What is not in the app gets up to three more takes. What Whisper doubts, or hears twice, gets two, and
the first that both checks pass replaces it. What has never been recorded is recorded. What to do is
decided once and kept in `data/phrases-3.8/follow-up.json`, so a run that stopped goes on where it was.
`joined.py --set slow` and `--set clear-3.8` have to run first.
"""

import argparse
import json
import sys
import time
from collections.abc import Callable, Sequence
from functools import partial
from typing import Any

from joined import Clip, Heard, check, published, results
from record import (
    LOST,
    REQUEST,
    SECOND,
    SETS,
    TAKES,
    Takes,
    recognize,
    record,
    recorded,
    summary,
)

from mandarin_speech_coach import google_voices
from mandarin_speech_coach.reference import speak

NAMES = ("slow", "clear-3.8")
MORE = TAKES
"""Further takes of what is not in the app."""
AGAIN = 2
"""Further takes of what is in the app but doubted."""
KEPT = SETS["clear-3.8"][0] / "follow-up.json"

Plan = dict[str, Any]
"""`spent` before the run, and `missing` and `again` as rows of phrase, voice and takes in all."""


def plan(takes: Takes, heard: dict[str, Heard]) -> Plan:
    missing, again, unheard = [], [], 0
    for phrase in takes.phrases:
        for voice in takes.voices:
            have = len(takes.of(phrase, voice))
            if not takes.stored(phrase, voice):
                missing.append([phrase, voice.id, have + MORE])
                continue
            row = takes.in_app(phrase, voice)
            if not row:
                continue
            found = heard.get(row["id"])
            unheard += found is None
            if found and (not found.good or found.twice):
                again.append([phrase, voice.id, have + AGAIN])
    # A few may be lost between Whisper's run and this one. Many mean that it has not run.
    if unheard > 100:
        raise ValueError(f"Whisper has not heard {unheard} recordings. Run joined.py first.")
    return {"spent": takes.spent, "missing": missing, "again": again}


def allow(takes: Takes, found: Plan) -> None:
    takes.most = {(phrase, voice): total for phrase, voice, total in found["missing"]}
    takes.again = {(phrase, voice): total for phrase, voice, total in found["again"]}


def replace(
    takes: Takes, found: Plan, listen: Callable[[Sequence[Clip]], dict[str, Heard]]
) -> list[str]:
    """Of what was said again, the first take that both checks pass takes the old one's place."""
    voices = {one.id: one for one in takes.voices}
    candidates: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for phrase, voice, total in found["again"]:
        new = takes.of(phrase, voices[voice])[total - AGAIN :]
        candidates[phrase, voice] = [row for row in new if takes.good(row)]
    clips = [
        Clip(row["id"], phrase, takes.folder / "flac" / f"{row['id']}.flac", voice)
        for (phrase, voice), rows in candidates.items()
        for row in rows
    ]
    heard = listen(clips) if clips else {}
    replaced = []
    for (phrase, voice), rows in candidates.items():
        fine = [row for row in rows if (one := heard.get(row["id"])) and one.good and not one.twice]
        now = takes.in_app(phrase, voices[voice])
        if fine and now and now["id"] not in {row["id"] for row in fine}:
            takes.choose(phrase, voices[voice], fine[0])
            replaced.append(phrase)
    return replaced


def estimate(takes: Takes, found: Plan) -> tuple[int, float]:
    """Requests at most, and dollars."""
    voices = {one.id: one for one in takes.voices}
    requests, dollars = 0, 0.0
    for phrase, voice, total in [*found["missing"], *found["again"]]:
        more = max(0, total - len(takes.of(phrase, voices[voice])))
        requests += more
        dollars += more * (REQUEST + SECOND[voices[voice].model] * 2.0 + LOST / 10)
    return requests, dollars


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--limit", type=float, help="dollars, of this run and its continuations")
    parser.add_argument("--dry-run", action="store_true", help="only say what it would ask for")
    given = parser.parse_args(arguments)
    if not given.dry_run and given.limit is None:
        parser.error("a run needs a --limit in dollars")
    sets = {name: recorded(name) for name in NAMES}
    if KEPT.exists():
        plans = json.loads(KEPT.read_text("utf-8"))
    else:
        plans = {name: plan(one, results(f"{name}-1-99", one)) for name, one in sets.items()}
    for name, takes in sets.items():
        requests, dollars = estimate(takes, plans[name])
        print(
            f"{name}: {len(plans[name]['missing'])} not in the app, {len(plans[name]['again'])} "
            f"doubted; up to {requests} requests, about ${dollars:.2f}",
            flush=True,
        )
    if given.dry_run:
        return
    google_voices.login.headers()  # a wrong login ends it here, before anything is sent
    KEPT.write_text(json.dumps(plans, ensure_ascii=False), "utf-8")
    say = partial(print, flush=True)
    for name, takes in sets.items():
        allow(takes, plans[name])
        others = sum(sets[one].spent - plans[one]["spent"] for one in NAMES if one != name)
        limit = plans[name]["spent"] + given.limit - others
        hear = partial(recognize, folder=takes.folder / "check")
        if reason := record(takes, limit, speak, hear, say=say):
            sys.exit(f"{time.strftime('%H:%M')} {reason}")
        say(f"{time.strftime('%H:%M')} Whisper hears the new takes of {name}.")
        changed = replace(takes, plans[name], partial(check, name=f"{name}-again"))
        say(f"Replaced {len(changed)}: {' '.join(changed)}")
        # So that the marks have heard all that the app now has.
        check(published(takes), f"{name}-1-99")
        say(f"{time.strftime('%H:%M')} {summary(takes)}")
    say(f"{time.strftime('%H:%M')} Done.")


if __name__ == "__main__":
    main()
