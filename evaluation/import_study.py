"""Steward-only import. Release only the development folder to the training team."""

import argparse
import csv
import json
import tempfile
from pathlib import Path

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.baseline import profile_inputs
from evaluation.panel import private_folder, read, require, select
from ml.prepare_dataset import (
    SPLITS,
    Exclusions,
    StudentRecord,
    StudyManifest,
    load_dataset,
    serialized,
    sha256,
    split_for,
)


def collect(folder, panel):
    people = {}
    for row in read(folder, "participants.csv"):
        uid = row["student_id"]
        require(
            uid not in people
            and row["adult_undergraduate"]
            == row["research_consent"]
            == row["model_evaluation_consent"]
            == "yes"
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
    missing = {s: {"skip": 0, "unsure": 0} for s in SPLITS}
    for uid, (profile, answers) in sorted(people.items()):
        require(set(answers) == set(panel))
        judgments = [
            dict(occupation_id=c, relevant=int(v == "yes"))
            for c, v in sorted(answers.items())
            if v in ("yes", "no")
        ]
        require(len(judgments) >= 10)
        split = split_for(uid)
        for value in answers.values():
            if value in missing[split]:
                missing[split][value] += 1
        groups[split].append(
            StudentRecord(student_id=uid, split=split, profile=profile, judgments=judgments)
        )
    return groups, missing


def reviewed_inputs(folder, snapshot):
    require(not (folder / "approval.json").is_symlink())
    approval = json.loads((folder / "approval.json").read_bytes())
    panel = approval.pop("panel")
    ref = approval.pop("approval_reference")
    require(
        isinstance(ref, str)
        and ref.strip()
        and isinstance(panel, list)
        and 10 <= len(panel) == len(set(panel))
        and sorted(panel) == select(folder, snapshot)
    )
    require(isinstance(approval["source"], str) and len(approval["source"].strip()) >= 10)
    approval["source"] = (
        ref + " / panel " + sha256(json.dumps(sorted(panel)).encode()) + " / " + approval["source"]
    )
    require(approval["catalogue_generation"] == snapshot.generation)
    groups, missing = collect(folder, panel)
    exclusions = approval.pop("excluded_by_reason")
    Exclusions.model_validate(exclusions)
    StudyManifest(**approval, schema_version="student-career-judgment-v1", dataset_sha256="0" * 64)
    require(
        all(
            {j.relevant for j in row.judgments} == {0, 1}
            for rows in groups.values()
            for row in rows
        )
    )
    return approval, panel, groups, missing, exclusions


def pilot_check(folder, snapshot):
    """Check collection feasibility even when a small pilot cannot support fitting."""
    _, panel, groups, missing, exclusions = reviewed_inputs(folder, snapshot)
    students = sum(map(len, groups.values()))
    require(students)
    items = {
        s: {j.occupation_id for row in rows for j in row.judgments} for s, rows in groups.items()
    }
    return {
        "scope": "private feasibility check only",
        "included": students,
        "excluded": sum(exclusions.values()),
        "panel_size": len(panel),
        "completed_slots": sum(len(row.judgments) for rows in groups.values() for row in rows),
        "unsure": sum(row["unsure"] for row in missing.values()),
        "skip": sum(row["skip"] for row in missing.values()),
        "all_splits_present": all(groups.values()),
        "train_covers_other_splits": (items["validation"] | items["test"]) <= items["train"],
    }


def export(folder, snapshot):
    approval, panel, groups, missing, exclusions = reviewed_inputs(folder, snapshot)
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
                panel=sorted(panel),
                screening_sha256=sha256((folder / "screening.csv").read_bytes()),
                missing={s: v for s, v in missing.items() if not development or s != "test"},
                excluded_by_reason=None if development else exclusions,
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
    parser.add_argument("--pilot-check", action="store_true")
    args = parser.parse_args()
    try:
        folder = private_folder(args.folder)
        snapshot = CatalogueRepository(get_settings().catalogue_path).snapshot()
        if args.pilot_check:
            print(json.dumps(pilot_check(folder, snapshot), indent=2))
            return
        export(folder, snapshot)
    except (OSError, ValueError, KeyError, TypeError, csv.Error):
        parser.error("Import rejected. Check location, approval, consent, splits and judgments.")
    print("Validated. Share only release/development under approved access controls.")


if __name__ == "__main__":
    main()
