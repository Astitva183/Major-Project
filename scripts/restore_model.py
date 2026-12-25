"""Rebuild the deployed CC-SK4 assets from the public O*NET archive and verify every lock.

Training is seeded and single threaded, so the weights can be regenerated instead of
distributed. Committed locks are read, compared and never written. Any difference fails.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/skill_model"
PRIVATE = ROOT / "private"
ARCHIVE = ROOT / "data/raw/db_31_0_text.zip"
CATALOGUE = ROOT / "data/processed/onet-31.0"
# The generation identity covers the original acquisition date, so the replay must reuse it.
RETRIEVED = "2026-12-23"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def untimed(value):
    """Wall-clock seconds are the only recorded field expected to change."""
    if isinstance(value, dict):
        return {k: untimed(v) for k, v in value.items() if k != "seconds"}
    return [untimed(v) for v in value] if isinstance(value, list) else value


def compare(name, record):
    expected = json.loads((DOC / "sk3" / name).read_bytes())
    if untimed(json.loads(json.dumps(record))) != untimed(expected):
        raise SystemExit(f"Replayed {name} differs from the committed lock. Do not serve it.")


def download():
    from urllib.request import urlopen

    from scripts.import_onet import ARCHIVE_SHA256, SOURCE_URL

    if not ARCHIVE.exists():
        with urlopen(SOURCE_URL, timeout=60) as response:
            data = response.read(64_000_000)
        if sha256(data).hexdigest() != ARCHIVE_SHA256:
            raise SystemExit("Downloaded archive does not match the pinned O*NET 31.0 digest.")
        ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
        ARCHIVE.write_bytes(data)
    if sha(ARCHIVE) != ARCHIVE_SHA256:
        raise SystemExit("The local archive does not match the pinned O*NET 31.0 digest.")


def stage(name):
    """Run one training stage in a fresh interpreter so global seeds stay isolated."""
    if name == "sk3.data":
        from ml.sk3 import data

        data.write = compare
        data.main()
    elif name == "sk3.fit":
        from ml.sk3 import fit

        fit.write = compare
        fit.main()


def child(label, *args):
    start = time.perf_counter()
    done = subprocess.run(
        [sys.executable, "-m", *args], cwd=ROOT, capture_output=True, text=True, env=os.environ
    )
    if done.returncode:
        raise SystemExit(f"{label} failed\n{done.stdout[-1500:]}\n{done.stderr[-3000:]}")
    print(f"{label:<34}{time.perf_counter() - start:7.1f} s", flush=True)


def complete(path, digest):
    return path.is_file() and sha(path) == digest


def neural():
    lock = json.loads((DOC / "lock.json").read_bytes())
    selected = next(r for r in lock["runs"] if r["file"] == lock["selected"])
    masked = PRIVATE / "cc-sk1/masked"
    done = all(complete(masked / r["file"], r["sha256"]) for r in lock["runs"])
    if not (done and complete(masked / "mapping.json", lock["mapping"])):
        if (masked / "mapping.json").exists() or (masked / selected["file"]).exists():
            raise SystemExit(f"{masked} holds different or partial files. Move them aside first.")
        child("Skill sets and masked split", "ml.skills.data")
        child("Word2Vec, TransE, GCN + GMF", "ml.skills.study")
    child("Development partition", "ml.sk2.split")
    head = json.loads((DOC / "sk3/lock.json").read_bytes())
    target = PRIVATE / "cc-sk3"
    if not complete(target / "joint.safetensors", head["checkpoint"]):
        if target.exists():
            raise SystemExit(f"{target} holds different or partial files. Move them aside first.")
        child("Evidence probes and controls", "scripts.restore_model", "--stage", "sk3.data")
        child("Evidence head", "scripts.restore_model", "--stage", "sk3.fit")
    if not (target / "mapping.json").exists():
        shutil.copyfile(masked / "mapping.json", target / "mapping.json")


def verify():
    head = json.loads((DOC / "sk3/lock.json").read_bytes())
    graph = json.loads((DOC / "sk4/graph.json").read_bytes())
    for path, digest in [
        (PRIVATE / "cc-sk3/joint.safetensors", head["checkpoint"]),
        (PRIVATE / "cc-sk3/mapping.json", head["mapping"]),
        (PRIVATE / "cc-sk4/context.json.gz", graph["sha256"]),
    ]:
        if not complete(path, digest):
            raise SystemExit(f"{path} does not match its lock.")
        print(f"verified {digest[:16]}  {path.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["sk3.data", "sk3.fit"], help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.stage:
        return stage(args.stage)
    download()
    if not (CATALOGUE / "CURRENT.json").exists():
        child("Occupation catalogue", "scripts.import_onet", "--retrieved-at", RETRIEVED)
    # The context overlay reads only the archive and catalogue, so it can run alongside.
    with ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(neural), pool.submit(child, "Context overlay", "ml.sk4.build")]:
            job.result()
    verify()


if __name__ == "__main__":
    main()
