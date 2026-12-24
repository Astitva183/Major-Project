"""Build a local-only, allowlisted public demonstration archive after owner approval."""

import argparse
import hashlib
import json
import os
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.app.core.config import PROJECT_ROOT
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.ranking.skills import ROOT as CURRENT
from backend.app.services.ranking.skills import checked
from ml.skills.data import WORK as ROOT


def main():
    os.umask(0o077)
    catalogue = PROJECT_ROOT / "data/processed/onet-31.0"
    snapshot = CatalogueRepository(catalogue).snapshot()
    parser = argparse.ArgumentParser()
    parser.add_argument("--sk3", action="store_true")
    parser.add_argument("--sk4", action="store_true")
    args = parser.parse_args()
    current = args.sk3 or args.sk4
    label = "CC-SK3" if current else "CC-SK1"
    if args.sk4:
        label = "CC-SK4"
    root = CURRENT if current else ROOT
    docs = PROJECT_ROOT / "docs/skill_model"
    lock = json.loads(((docs / "sk3" if current else docs) / "lock.json").read_bytes())
    if current:
        checkpoint = "joint.safetensors"
        sha = lock["checkpoint"]
    else:
        checkpoint = "joint-44.safetensors"
        assert lock["selected"] == checkpoint
        sha = next(r["sha256"] for r in lock["runs"] if r["file"] == checkpoint)
    mapping = json.loads(checked(root / "mapping.json", lock["mapping"]))
    assert mapping["generation"] == snapshot.generation and len(mapping["codes"]) == 920
    folder = catalogue / snapshot.generation
    manifest = json.loads((folder / "manifest.json").read_bytes())
    target = PROJECT_ROOT / f"artifacts/Career-Compass-{label}-offline-assets.zip"
    target.parent.mkdir(exist_ok=True)
    prefix = "Career-Compass/"
    hashes = {}
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as archive:

        def add(path, content):
            hashes[path] = hashlib.sha256(content).hexdigest()
            archive.writestr(prefix + path, content)
            return hashes[path]

        extras = []
        if args.sk4:
            from backend.app.services.context_graph import DOC, FILE

            extras.append((FILE, json.loads((DOC / "graph.json").read_bytes())["sha256"]))
        for path, expected in (
            *extras,
            (root / checkpoint, sha),
            (root / "mapping.json", lock["mapping"]),
            (folder / "manifest.json", snapshot.generation),
            (folder / "catalogue.jsonl", manifest["outputs"]["catalogue.jsonl"]["sha256"]),
        ):
            if (
                path.resolve() != path
                or add(path.relative_to(PROJECT_ROOT).as_posix(), path.read_bytes()) != expected
            ):
                raise ValueError("Asset mismatch")
        add(
            "data/processed/onet-31.0/CURRENT.json",
            json.dumps(
                {"generation": snapshot.generation, "manifest_sha256": snapshot.generation}
            ).encode(),
        )
        add(
            f"{label}-attribution.txt",
            (
                snapshot.attribution
                + "\n"
                + manifest["license_terms_url"]
                + "\nhttps://creativecommons.org/licenses/by/4.0/\n"
                "Career Compass filtered, mapped and embedded public occupational "
                "observations to learn a source-retrieval ranker. No endorsement implied.\n"
            ).encode(),
        )
        archive.writestr(
            prefix + f"{label}.sha256", "".join(f"{v}  {k}\n" for k, v in hashes.items())
        )
    with zipfile.ZipFile(target) as archive, TemporaryDirectory() as work:
        assert archive.testzip() is None and archive.namelist() == [
            prefix + n for n in [*hashes, f"{label}.sha256"]
        ]
        for name, digest in hashes.items():
            assert hashlib.sha256(archive.read(prefix + name)).hexdigest() == digest
        archive.extractall(work)
        restored = CatalogueRepository(Path(work) / prefix / "data/processed/onet-31.0").snapshot()
        assert restored.generation == snapshot.generation and len(restored.summaries) == 1016
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix(".zip.sha256").write_text(f"{digest}  {target.name}\n")
    print(target.name, digest)


if __name__ == "__main__":
    main()
