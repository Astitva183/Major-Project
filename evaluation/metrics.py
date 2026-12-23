"""Paired evaluation on a fixed judged pool per independent unit."""

import json
import math
import platform
import random
import statistics
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from backend.app.core.config import PROJECT_ROOT
from ml.prepare_dataset import root_path, sha256

SEED = 42
REPLICATES = 1000


def interval(values):
    values = [float(v) for v in values if v is not None]
    n = len(values)
    result = {"n": n, "mean": statistics.fmean(values) if n else None, "ci95": None}
    if n > 1:
        rng = random.Random(SEED)
        means = sorted(statistics.fmean(rng.choices(values, k=n)) for _ in range(REPLICATES))
        result["ci95"] = [means[24], means[974]]
    return result


def scores(order, labels, ks):
    if (
        len(set(order)) != len(order)
        or set(order) - labels.keys()
        or any(v not in (0, 1) for v in labels.values())
        or not ks
        or min(ks) < 1
    ):
        raise ValueError("Invalid candidate list")
    positive = sum(labels.values())
    hits = [labels[key] for key in order]
    result = {
        "abstention": int(not order),
        "mrr": next((1 / i for i, v in enumerate(hits, 1) if v), 0) if positive else None,
    }
    for k in ks:
        n = sum(hits[:k])
        result[f"precision@{k}"] = n / k
        result[f"recall@{k}"] = n / positive if positive else None
        ideal = sum(1 / math.log2(i + 2) for i in range(min(k, positive)))
        dcg = sum(h / math.log2(i + 2) for i, h in enumerate(hits[:k]))
        result[f"ndcg@{k}"] = dcg / ideal if ideal else None
    return result


def aggregate(rows):
    return {key: interval([row[key] for row in rows]) for key in rows[0]} if rows else {}


def provenance():
    versions = {}
    for package in (
        "torch",
        "torch-geometric",
        "sentence-transformers",
        "chromadb",
        "numpy",
        "pydantic",
    ):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            pass
    files = sorted(
        p
        for folder in ("evaluation", "backend/app", "ml")
        for p in (PROJECT_ROOT / folder).rglob("*.py")
    )
    return {
        "python": platform.python_version(),
        "platform": platform.system(),
        "machine": platform.machine(),
        "packages": versions,
        "protocol_sha256": sha256(Path(__file__).with_name("protocol.md").read_bytes()),
        "code_sha256": sha256(
            b"".join(str(p.relative_to(PROJECT_ROOT)).encode() + p.read_bytes() for p in files)
        ),
        "bootstrap": {
            "seed": SEED,
            "replicates": REPLICATES,
            "interval": "95% percentile, omitted for n<2",
        },
    }


def write_report(output, report, table):
    target = root_path(output)
    if target.parent != PROJECT_ROOT / "evaluation/results" or target.exists():
        raise ValueError("Choose a new directory under evaluation/results")
    payload = json.dumps({**provenance(), **report}, indent=2, allow_nan=False)
    target.mkdir(mode=0o700)
    (target / "report.json").write_text(payload + "\n")
    (target / "report.md").write_text(
        table
        + "\n\n## Limitations\n\n"
        + report["limitations"]
        + "\n\nSee report.json for provenance, denominators and intervals.\n"
    )
