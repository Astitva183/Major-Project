"""Lazy verified summary/byte-offset index; no data reads or writes at startup."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from pydantic import ValidationError

from backend.app.repositories.occupation_facts import OccupationFact, facts_for
from backend.app.schemas.careers import CareerDetail, CareerSummary, OccupationSource


def software_id(category, name):
    return f"sw:{category}:{hashlib.sha256(name.encode()).hexdigest()}"


class CatalogueUnavailable(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class SkillConcept:
    element_id: str
    name: str
    description: str | None


@dataclass(frozen=True)
class Snapshot:
    generation: str
    path: Path
    fingerprint: tuple
    offsets: dict[str, tuple[int, int]]
    summaries: tuple[CareerSummary, ...]
    search_text: dict[str, str]
    source: OccupationSource
    attribution: str
    facts: dict[str, tuple[OccupationFact, ...]]
    skill_concepts: tuple[SkillConcept, ...]
    software_concepts: dict[str, list[SkillConcept]]

    def detail(self, occupation_id):
        offset, length = self.offsets[occupation_id]
        with self.path.open("rb") as stream:
            if file_stamp(self.path) != self.fingerprint:
                raise CatalogueUnavailable("catalogue_corrupt")
            stream.seek(offset)
            record = CareerDetail.model_validate_json(stream.read(length))
        if record.occupation_id != occupation_id or record.source != self.source:
            raise CatalogueUnavailable("catalogue_corrupt")
        return record


def file_stamp(path):
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


class CatalogueRepository:
    def __init__(self, root):
        self.root = Path(root)
        self._lock = Lock()
        self._key = None
        self._snapshot = None
        self._failure = None

    def snapshot(self):
        with self._lock:
            try:
                pointer_bytes = (self.root / "CURRENT.json").read_bytes()
                pointer = json.loads(pointer_bytes)
                generation = pointer["generation"]
                if not isinstance(generation, str) or not re.fullmatch(r"[a-f0-9]{64}", generation):
                    raise ValueError("Invalid generation")
                folder = (self.root / generation).resolve()
                if folder.parent != self.root.resolve():
                    raise ValueError("Generation outside catalogue root")
                manifest_path, path = folder / "manifest.json", folder / "catalogue.jsonl"
                key = (pointer_bytes, file_stamp(manifest_path), file_stamp(path))
                if key != self._key:
                    self._snapshot = None
                    self._failure = None
                    try:
                        self._snapshot = self._load(pointer, manifest_path, path, key[2])
                    except (OSError, ValueError, KeyError, TypeError) as exc:
                        self._failure = CatalogueUnavailable("catalogue_corrupt")
                        self._key = key
                        raise self._failure from exc
                    self._key = key
                if self._failure:
                    raise self._failure
                return self._snapshot
            except FileNotFoundError as exc:
                code = (
                    "catalogue_corrupt"
                    if (self.root / "CURRENT.json").exists()
                    else ("catalogue_missing")
                )
                raise CatalogueUnavailable(code) from exc
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise CatalogueUnavailable("catalogue_corrupt") from exc

    def _load(self, pointer, manifest_path, path, stamp):
        manifest_bytes = manifest_path.read_bytes()
        expected = pointer["manifest_sha256"]
        if (
            expected != pointer["generation"]
            or hashlib.sha256(manifest_bytes).hexdigest() != expected
        ):
            raise ValueError("Manifest checksum mismatch")
        manifest = json.loads(manifest_bytes)
        if manifest["schema_version"] != "1":
            raise ValueError("Unsupported catalogue schema")
        source = OccupationSource.model_validate(manifest["source"])
        attribution = manifest["attribution"]
        if not isinstance(attribution, str) or not attribution:
            raise ValueError("Missing attribution")
        offsets, summaries, search_text, facts = {}, [], {}, {}
        skill_concepts = {}
        software_concepts = {}
        from backend.app.repositories.occupation_facts import label_key

        source_token_cache = {}  # Source text only; never cache student input.
        checksum, position = hashlib.sha256(), 0
        with path.open("rb") as stream:
            for line in stream:
                checksum.update(line)
                career = CareerDetail.model_validate_json(line)
                if career.occupation_id in offsets or career.source != source:
                    raise ValueError("Duplicate ID or conflicting provenance")
                offsets[career.occupation_id] = (position, len(line))
                position += len(line)
                summary = CareerSummary.model_validate(
                    career.model_dump(
                        include={
                            "occupation_id",
                            "title",
                            "description",
                            "source",
                            "source_file",
                        }
                    )
                )
                summaries.append(summary)
                search_text[career.occupation_id] = career.title.casefold()
                facts[career.occupation_id] = facts_for(career, source_token_cache)
                for tool in career.software_skills or []:
                    code = software_id(tool.element_id, tool.workplace_example)
                    choices = software_concepts.setdefault(label_key(tool.workplace_example), [])
                    concept = SkillConcept(code, tool.workplace_example, tool.name)
                    if concept not in choices:
                        choices.append(concept)
                for family in ("essential_skills", "transferable_skills"):
                    for row in getattr(career, family) or []:
                        concept = SkillConcept(row.element_id, row.name, row.description)
                        if skill_concepts.setdefault(row.element_id, concept) != concept:
                            raise ValueError("Conflicting canonical skill definition")
        output = manifest["outputs"]["catalogue.jsonl"]
        if (
            checksum.hexdigest() != output["sha256"]
            or position != output["bytes"]
            or file_stamp(path) != stamp
            or not summaries
            or len(summaries) != manifest["source_files"]["Occupation Data.txt"]["rows"]
        ):
            raise ValueError("Catalogue integrity/count mismatch")
        summaries.sort(key=lambda item: (item.title.casefold(), item.occupation_id))
        return Snapshot(
            pointer["generation"],
            path,
            stamp,
            offsets,
            tuple(summaries),
            search_text,
            source,
            attribution,
            facts,
            tuple(skill_concepts[key] for key in sorted(skill_concepts)),
            software_concepts,
        )

    def detail(self, snapshot, occupation_id):
        try:
            return snapshot.detail(occupation_id)
        except (OSError, ValidationError, ValueError) as exc:
            raise CatalogueUnavailable("catalogue_corrupt") from exc
