"""Offline, strict O*NET 31.0 text-release importer; independent of application startup."""

import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "31.0"
SOURCE_URL = "https://www.onetcenter.org/dl_files/database/db_31_0_text.zip"
ARCHIVE_SHA256 = "6883548adf5fde64cf6f801b35d15519c9225f2732c3cab0e281c652d16b23a9"
DICTIONARY_URL = "https://www.onetcenter.org/dictionary/31.0/excel/"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = (
    "Contains information from the O*NET 31.0 Database by the U.S. Department of Labor, "
    "Employment and Training Administration (USDOL/ETA), used under CC BY 4.0. "
    "O*NET® is a trademark of USDOL/ETA. This project has normalized and reorganized "
    "selected files. USDOL/ETA has not approved, endorsed, or tested these modifications."
)
CODE = "O*NET-SOC Code"
ELEMENT = "Element ID"
RATING = [CODE, ELEMENT, "Element Name", "Scale ID", "Data Value"]
TAIL = ["Date", "Domain Source"]
STATS = [
    "N",
    "Standard Error",
    "Lower CI Bound",
    "Upper CI Bound",
    "Recommend Suppress",
    "Not Relevant",
]
GROUPS = {
    "Career Interest Types.txt": ("career_interest_types", {"OI", "IH"}, "1.B.1."),
    "Specific Interest Areas.txt": ("specific_interest_areas", {"OI", "DS"}, "1.B.3."),
    "Essential Skills.txt": ("essential_skills", {"IM", "LV"}, "2.A."),
    "Transferable Skills.txt": ("transferable_skills", {"IM", "LV"}, "2.B."),
    "Work Activities.txt": ("work_activities", {"IM", "LV"}, "4.A."),
}
HEADERS = {
    "Occupation Data.txt": [CODE, "Title", "Description"],
    "Content Model Reference.txt": [ELEMENT, "Element Name", "Description"],
    "Scales Reference.txt": ["Scale ID", "Scale Name", "Minimum", "Maximum"],
    **{
        name: RATING + (STATS if "IM" in scales else []) + TAIL
        for name, (_, scales, _) in GROUPS.items()
    },
    "Software Skills.txt": [
        CODE,
        "Workplace Example",
        ELEMENT,
        "Element Name",
        "Hot Technology",
        "In Demand",
    ],
}
OPTIONAL = {
    "Content Model Reference.txt": {"Description"},
    **{name: set(STATS) if "IM" in scales else set() for name, (_, scales, _) in GROUPS.items()},
}


class ImportFailure(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(json.dumps(report.get("errors", []), ensure_ascii=False))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def read_tables(archive):
    """Read selected members without extracting paths; reject headers and ambiguous members."""
    tables, metadata = {}, {}
    with zipfile.ZipFile(archive) as source:
        for name, headers in HEADERS.items():
            member = f"db_31_0_text/{name}"
            matches = [info for info in source.infolist() if info.filename == member]
            if len(matches) != 1:
                raise ImportFailure({"errors": [f"Expected one archive member: {member}"]})
            raw = source.read(matches[0])
            reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t", strict=True)
            actual = next(reader, None)
            if actual != headers:
                raise ImportFailure(
                    {
                        "errors": [
                            f"Unexpected source schema in {name}: expected {headers}, got {actual}"
                        ]
                    }
                )
            rows = []
            for line, values in enumerate(reader, 2):
                if len(values) != len(headers):
                    raise ImportFailure({"errors": [f"{name}:{line}: wrong column count"]})
                rows.append(dict(zip(headers, values, strict=True)))
            if not rows:
                raise ImportFailure({"errors": [f"{name}: empty required source table"]})
            tables[name] = rows
            metadata[name] = {"sha256": digest(raw), "bytes": len(raw), "rows": len(rows)}
    return tables, metadata


def build_catalogue(tables, provenance):
    """Validate source keys/references/values, preserving occupational observations, not scores."""
    errors, examples = Counter(), []

    def error(kind, where):
        errors[kind] += 1
        if len(examples) < 20:
            examples.append(f"{kind}: {where}")

    def number(value, where, integer=False):
        if value is None:
            return None
        try:
            parsed = float(value)
            if not math.isfinite(parsed) or (integer and not parsed.is_integer()):
                raise ValueError
            return int(parsed) if integer else parsed
        except ValueError:
            error("invalid_number", where)
            return None

    missing, clean = {}, {}
    for name, headers in HEADERS.items():
        if name not in tables or not tables[name]:
            error("missing_table", name)
        missing[name], clean[name] = dict.fromkeys(headers, 0), []
        for line, original in enumerate(tables.get(name, []), 2):
            if set(original) != set(headers):
                error("unexpected_schema", f"{name}:{line}")
                continue
            row = {}
            for key, value in original.items():
                value = " ".join(value.split())
                if value in {"", "n/a"}:
                    value = None
                    missing[name][key] += 1
                    if key not in OPTIONAL.get(name, set()):
                        error("missing_required_field", f"{name}:{line}:{key}")
                row[key] = value
            clean[name].append((line, row))

    def index(name, key):
        result = {}
        for line, row in clean[name]:
            identifier = row[key]
            if identifier is not None:
                if identifier in result:
                    error("duplicate_id", f"{name}:{line}:{identifier}")
                else:
                    result[identifier] = row
        return result

    occupations = index("Occupation Data.txt", CODE)
    elements = index("Content Model Reference.txt", ELEMENT)
    scales = index("Scales Reference.txt", "Scale ID")
    for identifier in occupations:
        if not re.fullmatch(r"\d{2}-\d{4}\.\d{2}", identifier):
            error("invalid_occupation_id", identifier)
    for identifier, scale in scales.items():
        for key in ["Minimum", "Maximum"]:
            scale[key] = number(scale[key], f"scale:{identifier}:{key}", integer=True)
        if (
            scale["Minimum"] is not None
            and scale["Maximum"] is not None
            and scale["Minimum"] > scale["Maximum"]
        ):
            error("invalid_scale_range", identifier)
    families = [group[0] for group in GROUPS.values()] + ["software_skills"]
    records = {
        identifier: {
            "occupation_id": identifier,
            "title": row["Title"],
            "description": row["Description"],
            "source": provenance,
            "source_file": "Occupation Data.txt",
            **{family: [] for family in families},
        }
        for identifier, row in occupations.items()
    }
    imported = {
        "Occupation Data.txt": len(records),
        "Content Model Reference.txt": len(elements),
        "Scales Reference.txt": len(scales),
    }
    for name in [*GROUPS, "Software Skills.txt"]:
        seen, imported[name] = set(), 0
        for line, row in clean[name]:
            where = f"{name}:{line}"
            occupation, element = row[CODE], row[ELEMENT]
            if occupation not in records or element not in elements:
                error("broken_relationship", where)
                continue
            if row["Element Name"] != elements[element]["Element Name"]:
                error("inconsistent_element_name", where)
            software = name == "Software Skills.txt"
            key = (occupation, element, row["Workplace Example"] if software else row["Scale ID"])
            if key in seen:
                error("duplicate_relationship", where)
                continue
            seen.add(key)
            relation = {
                "element_id": element,
                "name": row["Element Name"],
                "description": elements[element]["Description"],
                "source_file": name,
                "source_row": line,
            }
            if software:
                family = "software_skills"
                relation["workplace_example"] = row["Workplace Example"]
                if not element.startswith("2.E."):
                    error("unexpected_element_domain", where)
                for column in ["Hot Technology", "In Demand"]:
                    if row[column] not in {"Y", "N"}:
                        error("invalid_flag", where + ":" + column)
                    relation[column.lower().replace(" ", "_")] = (
                        None if row[column] is None else row[column] == "Y"
                    )
            else:
                family, allowed_scales, prefix = GROUPS[name]
                scale_id = row["Scale ID"]
                if scale_id not in scales:
                    error("broken_scale_relationship", where)
                    continue
                if scale_id not in allowed_scales or not element.startswith(prefix):
                    error("unexpected_element_or_scale", where)
                value = number(row["Data Value"], where + ":Data Value")
                scale = scales[scale_id]
                if (
                    value is not None
                    and scale["Minimum"] is not None
                    and scale["Maximum"] is not None
                    and not scale["Minimum"] <= value <= scale["Maximum"]
                ):
                    error("rating_outside_scale", where)
                relation.update(
                    {
                        "scale_id": scale_id,
                        "scale_name": scale["Scale Name"],
                        "value": value,
                        "date": row["Date"],
                        "domain_source": row["Domain Source"],
                    }
                )
                if row["Date"] and not re.fullmatch(r"(0[1-9]|1[0-2])/\d{4}", row["Date"]):
                    error("invalid_date", where)
                for column in STATS if "IM" in allowed_scales else []:
                    raw = row[column]
                    if column in {"Recommend Suppress", "Not Relevant"}:
                        if raw not in {None, "Y", "N"}:
                            error("invalid_flag", where + ":" + column)
                        value = None if raw is None else raw == "Y"
                    else:
                        value = number(raw, where + ":" + column, integer=column == "N")
                        if value is not None and column in {"N", "Standard Error"} and value < 0:
                            error("negative_statistic", where + ":" + column)
                    relation[column.lower().replace(" ", "_")] = value
            records[occupation][family].append(relation)
            imported[name] += 1
    report = {
        "status": "failed" if errors else "validated",
        "source_record_counts": {name: len(tables.get(name, [])) for name in HEADERS},
        "imported_record_counts": imported,
        "missing_field_counts": missing,
        "error_counts": dict(errors),
        "errors": examples,
    }
    if errors:
        raise ImportFailure(report)
    ordered = [records[key] for key in sorted(records)]
    for record in ordered:
        for family in families:
            record[family] = (
                sorted(
                    record[family],
                    key=lambda r: (
                        r["element_id"],
                        r.get("scale_id", ""),
                        r.get("workplace_example", ""),
                    ),
                )
                or None
            )
    report["occupations_missing_relationships"] = {
        family: sum(record[family] is None for record in ordered) for family in families
    }
    report["soc_major_groups"] = {
        group: {
            "occupation_count": sum(r["occupation_id"].startswith(group) for r in ordered),
            "examples": [
                {"occupation_id": r["occupation_id"], "title": r["title"]}
                for r in ordered
                if r["occupation_id"].startswith(group)
            ][:2],
        }
        for group in sorted({r["occupation_id"][:2] for r in ordered})
    }
    report["limitations"] = [
        "U.S. occupational taxonomy; not evidence of Indian entry requirements.",
        "Missing relationships mean unavailable source information, not absence or zero.",
        "Ratings describe occupations, not student skills, aptitude or career success.",
        "SOC groups/title examples are not validated academic-discipline coverage.",
        "Selected tables only; tasks, detailed activities and entry rules are not imported.",
    ]
    return ordered, elements, scales, report


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def import_release(archive, output, retrieved_at):
    """Publish an immutable complete generation before atomically switching CURRENT.json."""
    output.mkdir(parents=True, exist_ok=True)
    try:
        archive_hash = digest(archive.read_bytes())
        if archive_hash != ARCHIVE_SHA256:
            raise ImportFailure({"errors": ["Archive checksum differs from pinned O*NET 31.0"]})
        tables, metadata = read_tables(archive)
        provenance = {
            "publisher": "USDOL/ETA",
            "release": RELEASE,
            "release_date": "August 2026",
            "source_url": SOURCE_URL,
            "archive_sha256": archive_hash,
            "retrieved_at": retrieved_at,
            "jurisdiction": "US",
            "india_pathway_applicability": "unassessed",
            "license_url": LICENSE_URL,
        }
        records, elements, scales, coverage = build_catalogue(tables, provenance)
        payloads = {
            "catalogue.jsonl": b"".join(
                (json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n").encode() for r in records
            ),
            "elements.json": encode(elements),
            "scales.json": encode(scales),
            "coverage.json": encode(coverage),
        }
        manifest = {
            "schema_version": "1",
            "importer_sha256": digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
            "source": provenance,
            "dictionary_url": DICTIONARY_URL,
            "advertised_text_dictionary_url": "https://www.onetcenter.org/dictionary/31.0/text/",
            "license_terms_url": "https://www.onetcenter.org/license_db.html",
            "attribution": ATTRIBUTION,
            "transformations": [
                "Selected nine tables",
                "Whitespace normalized",
                "n/a/blank to null",
                "Ratings retained on original scales",
                "Sorted by source IDs",
            ],
            "source_files": metadata,
            "outputs": {
                name: {"sha256": digest(data), "bytes": len(data)}
                for name, data in payloads.items()
            },
        }
        payloads["manifest.json"] = encode(manifest)
        generation = digest(payloads["manifest.json"])
        destination = output / generation
        if destination.exists():
            if any(
                not (destination / name).is_file() or (destination / name).read_bytes() != data
                for name, data in payloads.items()
            ):
                raise ImportFailure({"errors": ["Existing generation is corrupt; not overwritten"]})
        else:
            with tempfile.TemporaryDirectory(prefix=".import-", dir=output) as stage:
                staged = Path(stage) / "generation"
                staged.mkdir()
                for name, data in payloads.items():
                    (staged / name).write_bytes(data)
                os.replace(staged, destination)
        atomic_write(
            output / "CURRENT.json",
            encode(
                {
                    "generation": generation,
                    "manifest_sha256": digest(payloads["manifest.json"]),
                }
            ),
        )
        (output / "validation_failure.json").unlink(missing_ok=True)
        return coverage, destination
    except (ImportFailure, OSError, UnicodeError, csv.Error, zipfile.BadZipFile) as exc:
        report = exc.report if isinstance(exc, ImportFailure) else {"errors": [str(exc)]}
        report = {"status": "failed", **report, "source_url": SOURCE_URL, "release": RELEASE}
        atomic_write(output / "validation_failure.json", encode(report))
        raise ImportFailure(report) from exc


def resolve_path(value):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else ROOT / path).resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-zip", default="data/raw/db_31_0_text.zip")
    parser.add_argument("--output-dir", default="data/processed/onet-31.0")
    parser.add_argument(
        "--retrieved-at",
        required=True,
        type=date.fromisoformat,
        help="Actual download date, YYYY-MM-DD; retained as provenance",
    )
    args = parser.parse_args()
    archive, output = resolve_path(args.source_zip), resolve_path(args.output_dir)
    if archive == output or output in archive.parents:
        parser.error("Output directory must not contain the source archive")
    try:
        coverage, destination = import_release(archive, output, args.retrieved_at.isoformat())
    except ImportFailure as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "validated",
                "generation": str(destination),
                "imported_counts": coverage["imported_record_counts"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
