"""Prepare blank screening forms and reproduce the proposed panel from reviewer decisions."""

import argparse
import csv
import json
from pathlib import Path

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from ml.prepare_dataset import root_path, sha256

TEMPLATES = Path(__file__).parent / "templates"


def require(condition):
    if not condition:
        raise ValueError("Study contract not satisfied")


def private_folder(path):
    folder = root_path(path)
    require(
        folder.is_relative_to(PROJECT_ROOT / "private") or not folder.is_relative_to(PROJECT_ROOT)
    )
    return folder


def read(folder, name):
    path = folder / name
    require(not path.is_symlink())
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == (TEMPLATES / name).read_text().strip().split(","))
        for row in reader:
            require(None not in row and all(row.values()))
            yield row


def prepare(folder, snapshot):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (folder / "screening.csv").open("x", newline="") as stream:
        stream.write((TEMPLATES / "screening.csv").read_text())
        writer = csv.writer(stream)
        for code in sorted(snapshot.offsets):
            writer.writerow([snapshot.generation, code, ""])


def select(folder, snapshot):
    reviewed = set()
    eligible = {}
    for row in read(folder, "screening.csv"):
        code = row["occupation_id"]
        require(
            row["catalogue_generation"] == snapshot.generation
            and code in snapshot.offsets
            and code not in reviewed
            and row["eligible"] in ("yes", "no")
        )
        reviewed.add(code)
        if row["eligible"] == "yes":
            eligible.setdefault(code[:2], []).append(code)
    require(reviewed == set(snapshot.offsets) and len(eligible) >= 10)
    return [
        min(eligible[group], key=lambda c: sha256(("panel-v1/" + c).encode()))
        for group in sorted(eligible)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "select"])
    parser.add_argument("folder")
    args = parser.parse_args()
    try:
        folder = private_folder(args.folder)
        snapshot = CatalogueRepository(get_settings().catalogue_path).snapshot()
        if args.action == "prepare":
            prepare(folder, snapshot)
        else:
            print(
                json.dumps(
                    dict(catalogue_generation=snapshot.generation, panel=select(folder, snapshot)),
                    indent=2,
                )
            )
    except (OSError, ValueError, csv.Error):
        parser.error("Check private path, generation and complete screening decisions.")


if __name__ == "__main__":
    main()
