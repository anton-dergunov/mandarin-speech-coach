"""Read the 15 GB of MagicData-RAMC once, keep the transcripts and a few random conversations.

    nice -n 15 uv run python experiments/test-sets/ramc_stream.py

Nothing else touches the disk. `sets_run.py native` cuts the phrases, and then deletes the
conversations.
"""

import hashlib
import json
import shutil
import tarfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
CONFIG = json.loads((HERE / "config.json").read_text("utf-8"))
FOLDER = HERE.parents[1] / "data" / "experiments" / "test-sets" / "ramc"


def drawn(name: str) -> bool:
    """A conversation is chosen by its name alone, because the stream does not wait."""
    digest = hashlib.sha256(f"{CONFIG['seed']}-{name}".encode()).digest()
    share = int.from_bytes(digest[:8], "big") / 2**64
    return share < CONFIG["ramc"]["conversations"] / CONFIG["ramc"]["of"]


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    started, seen, kept = time.perf_counter(), 0, 0
    with (
        urllib.request.urlopen(CONFIG["ramc"]["archive"], timeout=60) as answer,
        tarfile.open(fileobj=answer, mode="r|gz") as archive,
    ):
        for member in archive:
            # Only the last part of a name from the archive is used, never its path.
            name = Path(member.name).name
            if not member.isfile() or name.startswith("."):
                continue
            seen += 1
            if name.endswith(".wav") and not drawn(name):
                continue
            source = archive.extractfile(member)
            assert source is not None
            with (FOLDER / name).open("wb") as target:
                shutil.copyfileobj(source, target)
            kept += name.endswith(".wav")
            if name.endswith(".wav"):
                took = time.perf_counter() - started
                print(f"{seen} files seen, {kept} conversations, {took:.0f} s", flush=True)
    (FOLDER / "complete").write_text(f"{seen} files, {kept} conversations\n", "utf-8")
    print("complete", seen, kept)


if __name__ == "__main__":
    main()
