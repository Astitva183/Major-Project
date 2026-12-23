"""Offline SCIBS study. Map and preflight never open participant files."""

import argparse
import io
import json
import os
import sys

import torch

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from evaluation.metrics import provenance
from evaluation.panel import private_folder
from ml.export_graph import load_graph
from ml.prepare_dataset import sha256
from ml.scibs.data import Approval, DuplicateRecords, authorize, encode, prepare, read, write
from ml.scibs.exploratory import MAPPING, MODE, RELEASE, panel, prepare_exploratory
from ml.scibs.mapping import audit, require
from ml.scibs.models import fit, inputs, predictors
from ml.scibs.report import chart, evaluate, report


def verify(dev, approval, selected, work, graph):
    require(
        dev["release"] == approval.release_sha256
        and dev["reviews"] == [sha256(read(work / f"review{i}.json")) for i in (1, 2)]
        and dev["approval"] == sha256(read(work / "approval.json"))
        and dev["mapping"] == approval.mapping_sha256
        and dev["codes"] == sorted(selected.values())
        and dev["generation"] == graph.metadata["catalogue_generation"]
    )
    inputs(graph, dev["codes"])


def train(dev, graph, work, digest):
    weights, info = fit(dev, graph)
    buf = io.BytesIO()
    torch.save(weights, buf)
    checkpoint = buf.getvalue()
    meta = dict(
        **provenance(),
        graph=graph.metadata,
        selection=info,
        development_sha256=digest,
        checkpoint_sha256=sha256(checkpoint),
        threads=torch.get_num_threads(),
        training=len(dev["train"]),
        validation=len(dev["valid"]),
        jobs=len(dev["codes"]),
    )
    if dev.get("mode") == MODE:
        meta["study"] = {
            k: dev[k] for k in ("mode", "basis", "review", "grouping", "mapping", "release")
        }
    write(work / "ordinal.pt", checkpoint)
    write(work / "curves.svg", chart(info, exploratory="study" in meta))
    frozen = encode(meta)
    write(work / "frozen.json", frozen)
    return dict(frozen_sha256=sha256(frozen))


def final(dev, graph, work, digest, fingerprint):
    raw = read(work / "frozen.json")
    require(sha256(raw) == fingerprint)
    frozen = json.loads(raw)
    require(frozen["development_sha256"] == digest and frozen["graph"] == graph.metadata)
    require(all(frozen[k] == v for k, v in provenance().items()))
    weights = read(work / "ordinal.pt")
    require(sha256(weights) == frozen["checkpoint_sha256"])
    methods = predictors(
        torch.load(io.BytesIO(weights), map_location="cpu", weights_only=True), graph, dev["codes"]
    )
    require((work / "sealed.json").is_file() and not (work / "sealed.json").is_symlink())
    write(work / "opened.lock", fingerprint.encode())
    sealed = read(work / "sealed.json")
    require(sha256(sealed) == dev["sealed_sha256"])
    bundle = json.loads(sealed)
    result = evaluate(methods, bundle["test"])
    result.update(qa=bundle["qa"], frozen=frozen)
    write(work / "report.json", encode(result))
    write(work / "report.md", report(result))
    write(work / "comparison.svg", chart(None, result, exploratory="study" in frozen))
    return dict(students=result["students"], observed=result["observed"])


def preflight(work, mapping):
    """Report only fixed gate filenames and counts. Never access survey rows."""
    required = ("approval.json", "authorization.evidence", "review1.json", "review2.json")
    missing = [
        name
        for name in required
        if (work / name).is_symlink()
        or not (work / name).is_file()
        or not (work / name).stat().st_size
    ]
    if missing:
        return {"status": "blocked", "missing_or_unusable": missing}
    _, selected = authorize(work, mapping)
    return {"status": "contracts_checked", "agreed_codes": len(selected)}


def run(args):
    require(args.exploratory == args.confirm_reuse)
    require(not args.exploratory or args.action in ("prepare", "train", "final"))
    work = private_folder(args.work)
    source = private_folder(args.source)
    require(work != source)
    snapshot = CatalogueRepository(get_settings().catalogue_path).snapshot()
    mapping = audit(source, snapshot)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if args.action == "map":
        graph = load_graph()
        require(graph.metadata["catalogue_generation"] == mapping["generation"])
        codes = [v["code"] for v in mapping["items"].values() if not v["exclusion"]]
        inputs(graph, codes)
        work.mkdir(mode=0o700, parents=True, exist_ok=True)
        raw = encode(mapping)
        write(work / "mapping.json", raw)
        template = dict(
            reviewer="",
            mapping_sha256=sha256(raw),
            decisions=dict.fromkeys(mapping["items"], "REVIEW"),
        )
        write(work / "blank-review.json", encode(template))
        write(work / "approval.schema.json", encode(Approval.model_json_schema()))
        return dict(
            proposed=len(codes),
            excluded=len(mapping["items"]) - len(codes),
            mapping_sha256=sha256(raw),
        )
    require(read(work / "mapping.json") == encode(mapping))
    if args.action == "preflight":
        return preflight(work, mapping)
    if args.exploratory:
        selected = panel(mapping)
        require(
            not any(
                (work / name).exists()
                for name in (
                    "approval.json",
                    "authorization.evidence",
                    "review1.json",
                    "review2.json",
                )
            )
        )
    if args.action == "prepare":
        sizes = (
            prepare_exploratory(source, work, mapping, selected)
            if args.exploratory
            else prepare(source, work, mapping)
        )
        return dict(**sizes, development_sha256=sha256(read(work / "development.json")))
    if not args.exploratory:
        approval, selected = authorize(work, mapping)
    raw = read(work / "development.json")
    require(sha256(raw) == args.development_sha256)
    dev = json.loads(raw)
    graph = load_graph()
    if args.exploratory:
        require(
            dev.get("mode") == MODE
            and dev["mapping"] == MAPPING
            and dev["release"] == RELEASE
            and dev["codes"] == sorted(selected.values())
            and dev["generation"] == graph.metadata["catalogue_generation"]
        )
        inputs(graph, dev["codes"])
    else:
        require("mode" not in dev)
        verify(dev, approval, selected, work, graph)
    require(not (work / "opened.lock").exists())
    if args.action == "train":
        require(not (work / "frozen.json").exists())
        return train(dev, graph, work, args.development_sha256)
    return final(dev, graph, work, args.development_sha256, args.finalize_sha256)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["map", "preflight", "prepare", "train", "final"])
    parser.add_argument("--source", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument(
        "--exploratory", action="store_true", help="Use the pinned provisional panel"
    )
    parser.add_argument(
        "--confirm-reuse",
        action="store_true",
        help="Explicit owner confirmation of reuse authorization for this exploratory run",
    )
    parser.add_argument("--development-sha256")
    parser.add_argument("--finalize-sha256")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        result = run(args)
        print(json.dumps(result))
        if result.get("status") == "blocked":
            parser.exit(1)
    except Exception as exc:
        # Never echo source paths, validation payloads, student IDs or private values.
        if isinstance(exc, DuplicateRecords):
            print(str(exc), file=sys.stderr)
        parser.exit(1, "SCIBS stage blocked. Check the private contracts and frozen digests.\n")


if __name__ == "__main__":
    main()
