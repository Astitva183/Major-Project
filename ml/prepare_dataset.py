"""Strict gate for explicitly judged, permissioned, student-disjoint research data."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError, field_validator

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.profiles import StudentProfile

DATA_SCHEMA = "student-career-judgment-v1"
SPLITS = ("train", "validation", "test")


class DataError(ValueError):
    pass


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Judgment(Contract):
    occupation_id: str = Field(pattern=r"^\d{2}-\d{4}\.\d{2}$")
    relevant: StrictInt = Field(ge=0, le=1)


class StudentRecord(Contract):
    student_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")
    split: Literal["train", "validation", "test"]
    profile: StudentProfile
    judgments: list[Judgment] = Field(min_length=2, max_length=10000)


Count = Annotated[int, Field(ge=0)]


class Missing(Contract):
    skip: Count
    unsure: Count


class Exclusions(Contract):
    ineligible: Count
    declined_or_withdrawn: Count
    incomplete: Count
    insufficient_inputs: Count
    insufficient_judgments: Count
    single_class: Count


class StudyManifest(Contract):
    panel: list[str] | None = None
    screening_sha256: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")
    missing: dict[str, Missing] | None = None
    excluded_by_reason: Exclusions | None = None
    schema_version: Literal["student-career-judgment-v1"]
    dataset_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    catalogue_generation: str = Field(pattern=r"^[0-9a-f]{64}$")
    development_only: bool = False
    release_sha256: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")
    source: str = Field(min_length=10, max_length=2000)
    label_protocol: str = Field(min_length=20, max_length=4000)
    permissions_confirmed: Literal[True]
    deidentified_confirmed: Literal[True]
    independent_splits_confirmed: Literal[True]

    @field_validator(
        "permissions_confirmed",
        "deidentified_confirmed",
        "independent_splits_confirmed",
        mode="before",
    )
    @classmethod
    def require_true(cls, value):
        if value is not True:
            raise ValueError("Explicit true attestation required")
        return value


def root_path(value):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else PROJECT_ROOT / path).resolve()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def split_for(student_id):
    bucket = int(sha256(("career-study-v1/" + student_id).encode())[:8], 16) % 100
    return "train" if bucket < 70 else "validation" if bucket < 85 else "test"


def validate_release(study, groups, known):
    from backend.app.services.ranking.baseline import profile_inputs

    panel = set(study.panel or [])
    if (
        not study.screening_sha256
        or len(panel) < 10
        or sorted(panel) != study.panel
        or not panel <= known
        or len({code[:2] for code in panel}) != len(panel)
        or set(study.missing or {}) != set(groups)
        or (study.excluded_by_reason is None) != study.development_only
    ):
        raise DataError("Missing or incompatible study screening metadata")
    for split, rows in groups.items():
        missing = study.missing[split]
        slots = missing.skip + missing.unsure
        for row in rows:
            if (
                split_for(row.student_id) != split
                or len(row.judgments) < 10
                or not profile_inputs(row.profile)[0]
                or any(j.occupation_id not in panel for j in row.judgments)
            ):
                raise DataError("Frozen assignment, profile or panel mismatch")
            slots += len(row.judgments)
        if slots != len(rows) * len(panel):
            raise DataError("Judged and missing counts do not reconcile")


def load_dataset(
    dataset_path, study_path, catalogue_generation, occupation_ids, *, development=False
):
    """Validate without assigning splits, inventing negatives or writing raw records."""
    try:
        study = StudyManifest.model_validate_json(root_path(study_path).read_bytes())
    except (OSError, ValidationError) as exc:
        raise DataError("Dataset/study manifest is missing or invalid") from exc
    if (development and not study.release_sha256) or (
        not development and study.release_sha256 and study.release_sha256 != study.dataset_sha256
    ):
        raise DataError("Invalid frozen release fingerprint")
    if study.development_only != development:
        raise DataError(
            "Use the separate development export for fitting and full export for evaluation"
        )
    try:
        payload = root_path(dataset_path).read_bytes()
    except OSError as exc:
        raise DataError("Dataset unavailable") from exc
    if (
        study.dataset_sha256 != sha256(payload)
        or study.catalogue_generation != catalogue_generation
    ):
        raise DataError("Dataset checksum or catalogue generation mismatch")
    splits = SPLITS[:2] if development else SPLITS
    known, seen, groups = set(occupation_ids), set(), {split: [] for split in splits}
    for line_number, line in enumerate(payload.splitlines(), 1):
        try:
            record = StudentRecord.model_validate_json(line)
        except ValidationError as exc:
            raise DataError(f"Invalid dataset record at line {line_number}") from exc
        if record.split not in groups or record.student_id in seen:
            raise DataError("Duplicate student ID; potential split leakage")
        seen.add(record.student_id)
        ids = [j.occupation_id for j in record.judgments]
        if len(set(ids)) != len(ids) or set(ids) - known:
            raise DataError("Duplicate or unknown occupation judgment")
        if {j.relevant for j in record.judgments} != {0, 1}:
            raise DataError("Each student needs explicit positive and negative judgments")
        groups[record.split].append(record)
    if any(not groups[split] for split in splits):
        raise DataError("Required splits must all contain distinct students")
    if study.release_sha256:
        validate_release(study, groups, known)
    train_items = {j.occupation_id for record in groups["train"] for j in record.judgments}
    for split in splits[1:]:
        evaluated = {j.occupation_id for record in groups[split] for j in record.judgments}
        if evaluated - train_items:
            raise DataError("Closed-catalogue evaluation requires train-observed occupation IDs")
    return study, groups, tuple(sorted(train_items))


def serialized(groups):
    return b"".join(r.model_dump_json().encode() + b"\n" for rows in groups.values() for r in rows)


def development_summary(study, groups):
    dev = {s: groups[s] for s in SPLITS[:2]}
    return summarize(
        study.model_copy(
            update={
                "development_only": True,
                "dataset_sha256": sha256(serialized(dev)),
                "excluded_by_reason": None,
                "missing": {s: study.missing[s] for s in dev} if study.missing else None,
            }
        ),
        dev,
    )


def summarize(study, groups):
    return {
        "schema": DATA_SCHEMA,
        "release_sha256": study.release_sha256,
        "panel_size": len(study.panel) if study.panel else None,
        "screening_sha256": study.screening_sha256,
        "missing": study.model_dump()["missing"],
        "excluded_by_reason": study.model_dump()["excluded_by_reason"],
        "study_sha256": sha256(study.model_dump_json().encode()),
        "dataset_sha256": study.dataset_sha256,
        "catalogue_generation": study.catalogue_generation,
        "students": {split: len(rows) for split, rows in groups.items()},
        "judgments": {split: sum(len(r.judgments) for r in rows) for split, rows in groups.items()},
        "split_sha256": {
            split: sha256("\n".join(sorted(r.student_id for r in rows)).encode())
            for split, rows in groups.items()
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--study", required=True)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args(argv)
    snapshot = CatalogueRepository(get_settings().catalogue_path).snapshot()
    try:
        study, groups, _ = load_dataset(
            args.dataset,
            args.study,
            snapshot.generation,
            snapshot.offsets,
            development=args.development,
        )
    except DataError as exc:
        parser.error(str(exc))
    print(json.dumps(summarize(study, groups), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
