"""Offline, document-level evaluation of unconfirmed canonical résumé skill suggestions."""

import argparse
import json
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from pydantic import Field

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.routes.resumes import MAX_BYTES, review
from evaluation.metrics import interval, write_report
from evaluation.panel import private_folder, require
from ml.prepare_dataset import Contract, sha256


class Reference(Contract):
    document: str = Field(pattern=r"^[a-z0-9_-]{1,48}\.(pdf|docx)$")
    sha256: str = Field(pattern="^[0-9a-f]{64}$")
    permitted: bool
    independently_reviewed: bool
    skills: list[str] = Field(max_length=500)


class Manifest(Contract):
    purpose: Literal["designed_cases", "approved_study"]
    catalogue_generation: str
    approval_ref: str | None
    references: list[Reference] = Field(min_length=1, max_length=10000)


def counts(predicted, reference):
    return len(predicted & reference), len(predicted - reference), len(reference - predicted)


def metrics(tp, fp, fn):
    def ratio(a, b):
        return a / b if b else None

    return {
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def aggregate(rows):
    tp, fp, fn = map(sum, zip(*rows, strict=True))
    micro = metrics(tp, fp, fn)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "no_predictions": sum(a + b == 0 for a, b, _ in rows),
        "micro": micro,
        "macro": {k: interval(metrics(*row)[k] for row in rows) for k in micro},
    }


def read(path, limit):
    require(path.is_file() and not path.is_symlink())
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(0 < len(data) <= limit)
    return data


def evaluate(folder, repository):
    folder = private_folder(folder)
    raw = read(folder / "manifest.json", 8 * 1024**2)
    manifest = Manifest.model_validate_json(raw)
    snapshot = repository.snapshot()
    vocabulary = {c.element_id for c in snapshot.skill_concepts}
    refs = manifest.references
    require(
        manifest.catalogue_generation == snapshot.generation
        and (
            bool((manifest.approval_ref or "").strip())
            if manifest.purpose == "approved_study"
            else manifest.approval_ref is None
        )
        and len({r.document for r in refs}) == len({r.sha256 for r in refs}) == len(refs)
    )
    # Check every attestation before opening any document.
    for r in refs:
        require(
            r.permitted
            and r.independently_reviewed
            and set(r.skills) <= vocabulary
            and len(r.skills) == len(set(r.skills))
        )
    exact, candidates = [], []
    for r in refs:
        data = read(folder / r.document, MAX_BYTES)
        require(sha256(data) == r.sha256)
        result = review(data, Path(r.document).suffix[1:], repository)
        require(result.generation == snapshot.generation)
        ids = {s.mapping.canonical_element_id for s in result.skills if s.mapping.status == "exact"}
        options = {c.element_id for s in result.skills for c in s.mapping.candidates}
        exact.append(counts(ids, set(r.skills)))
        candidates.append(counts(ids | options, set(r.skills)))
    return {
        "purpose": manifest.purpose,
        "manifest_sha256": sha256(raw),
        "rubric_sha256": sha256(Path(__file__).with_suffix(".md").read_bytes()),
        "catalogue_generation": snapshot.generation,
        "parser_versions": {p: version(p) for p in ("defusedxml", "pypdf", "psutil")},
        "documents": len(refs),
        "methods": {"exact": aggregate(exact), "all_options": aggregate(candidates)},
        "limitations": (
            "Designed software cases only. No population accuracy inference. "
            if manifest.purpose == "designed_cases"
            else "Applies only to the approved cohort and supported text documents. "
        )
        + "Unique canonical IDs per document before confirmation. Options include alternatives. "
        "Macro intervals resample documents and require independent authors. "
        "Undefined denominators are omitted from macro means. No proficiency assessment.",
    }


def table(report):
    lines = [
        f"# Skill extraction · {report['purpose']} · {report['documents']} documents",
        f"\nCatalogue generation {report['catalogue_generation']}\n",
        "| Predictions | TP | FP | FN | Micro precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in report["methods"].items():
        values = ["—" if x is None else f"{x:.4f}" for x in row["micro"].values()]
        lines.append(
            f"| {name} | {row['tp']} | {row['fp']} | {row['fn']} | " + " | ".join(values) + " |"
        )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", action="store_true")
    parser.add_argument("--folder")
    parser.add_argument("--output")
    args = parser.parse_args()
    if args.schema:
        print(json.dumps(Manifest.model_json_schema(), indent=2))
        return
    if not args.folder or not args.output:
        parser.error("Provide --folder and --output.")
    try:
        report = evaluate(args.folder, CatalogueRepository(get_settings().catalogue_path))
        write_report(args.output, report, table(report))
    except Exception:
        # Never print validation payloads, paths or parser errors from private documents.
        parser.exit(1, "No valid report. Check permissions, manifest, files, parser and paths.\n")


if __name__ == "__main__":
    main()
