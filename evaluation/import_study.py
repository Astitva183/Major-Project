"""Steward-only import. Release only the development folder to the training team."""

import argparse
import csv
import json
import tempfile
from pathlib import Path

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.baseline import profile_inputs
from ml.prepare_dataset import (
    SPLITS,
    StudentRecord,
    StudyManifest,
    load_dataset,
    root_path,
    serialized,
    sha256,
)

TEMPLATES = Path(__file__).parent / "templates"


def require(condition):
    if not condition:
        raise ValueError("Study contract not satisfied")


def read(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == (TEMPLATES / name).read_text().strip().split(","))
        for row in reader:
            require(None not in row and all(row.values()))
            yield row


def split_for(student_id):
    bucket = int(sha256(("career-study-v1/" + student_id).encode())[:8], 16) % 100
    return "train" if bucket < 70 else "validation" if bucket < 85 else "test"


def collect(folder, panel):
    people = {}
    for row in read(folder, "participants.csv"):
        uid = row["student_id"]
        require(
            uid not in people
            and row["adult_undergraduate"] == row["research_consent"] == "yes"
            and row["split"] == split_for(uid)
        )
        profile = StudentProfile.model_validate_json(row["profile_json"])
        require(
            profile.model_fields_set <= {"interests", "preferred_activities", "skills", "subjects"}
        )
        require(all(skill.model_fields_set <= {"name", "possession"} for skill in profile.skills))
        require(profile_inputs(profile)[0])
        people[uid] = (profile, {})
    for row in read(folder, "judgments.csv"):
        answers = people[row["student_id"]][1]
        code = row["occupation_id"]
        require(
            row["reviewed"] == "yes"
            and code in panel
            and code not in answers
            and row["response"] in ("yes", "no", "unsure", "skip")
        )
        answers[code] = row["response"]
    groups = {s: [] for s in SPLITS}
    for uid, (profile, answers) in sorted(people.items()):
        require(set(answers) == set(panel))
        judgments = [
            dict(occupation_id=c, relevant=int(v == "yes"))
            for c, v in sorted(answers.items())
            if v in ("yes", "no")
        ]
        require(len(judgments) >= 10)
        split = split_for(uid)
        groups[split].append(
            StudentRecord(student_id=uid, split=split, profile=profile, judgments=judgments)
        )
    return groups


def export(folder, snapshot):
    approval = json.loads((folder / "approval.json").read_bytes())
    panel = approval.pop("panel")
    ref = approval.pop("approval_reference")
    require(
        isinstance(ref, str)
        and ref.strip()
        and isinstance(panel, list)
        and 10 <= len(panel) == len(set(panel))
        and set(panel) <= set(snapshot.offsets)
    )
    require(isinstance(approval["source"], str) and len(approval["source"].strip()) >= 10)
    approval["source"] = (
        ref + " / panel " + sha256(json.dumps(sorted(panel)).encode()) + " / " + approval["source"]
    )
    StudyManifest(**approval, schema_version="student-career-judgment-v1", dataset_sha256="0" * 64)
    require(approval["catalogue_generation"] == snapshot.generation)
    groups = collect(folder, panel)
    output = folder / "release"
    require(not output.exists())
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "release"
        stage.mkdir(mode=0o700)
        for name, development in (("steward", False), ("development", True)):
            target = stage / name
            target.mkdir(mode=0o700)
            payload = serialized(
                {s: v for s, v in groups.items() if not development or s != "test"}
            )
            manifest = StudyManifest(
                **approval,
                schema_version="student-career-judgment-v1",
                development_only=development,
                release_sha256=sha256(serialized(groups)),
                dataset_sha256=sha256(payload),
            )
            data = target / "judgments.jsonl"
            study = target / "study.json"
            data.write_bytes(payload)
            study.write_text(manifest.model_dump_json(indent=2))
            load_dataset(
                data, study, snapshot.generation, snapshot.offsets, development=development
            )
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    args = parser.parse_args()
    try:
        folder = root_path(args.folder)
        require(
            folder.is_relative_to(PROJECT_ROOT / "private")
            or not folder.is_relative_to(PROJECT_ROOT)
        )
        export(folder, CatalogueRepository(get_settings().catalogue_path).snapshot())
    except (OSError, ValueError, KeyError, TypeError, csv.Error):
        parser.error("Import rejected. Check location, approval, consent, splits and judgments.")
    print("Validated. Share only release/development under approved access controls.")


if __name__ == "__main__":
    main()
