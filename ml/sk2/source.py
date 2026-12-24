"""Exclude CC-SK1 reservations. No decoding of prior evaluation queries."""

import hashlib
import json
import mmap
from pathlib import Path

from ml.skills.data import WORK as OLD

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/skill_model/sk2"
WORK = ROOT / "private/cc-sk2"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def split_artifact(doc: Path, work: Path, name: str) -> Path:
    """Verify the calling study's protocol and named file against its split manifest."""
    meta = json.loads((doc / "split.json").read_bytes())
    assert meta["protocol"] == sha(doc / "protocol.md")
    path = work / name
    assert sha(path) == meta["files"][name]
    return path


def source():
    lock = json.loads((DOC.parent / "lock.json").read_bytes())
    assert sha(OLD / "mapping.json") == lock["mapping"]
    with (
        (OLD / "split.json").open("rb") as f,
        mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m,
    ):
        end = m.find(b', "reserved":')
        assert end > 0
        d = json.loads(m[:end] + b"}")
    assert {k: d[k] for k in ("generation", "codes", "nodes")} == json.loads(
        (OLD / "mapping.json").read_bytes()
    )
    assert len(d["train"]) == 62788
    return d


def original_queries():
    # Only the development sections.
    with (
        (OLD / "split.json").open("rb") as f,
        mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m,
    ):
        i = m.find(b'"queries": ') + len(b'"queries": ')
        j = m.find(b', "test":', i)
        assert j > i
        return json.loads(m[i:j] + b"}")
