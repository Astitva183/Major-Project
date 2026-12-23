"""Steward-only preparation, with no free text, demographics or participant IDs exported."""

import csv
import io
import json
import math
from collections import Counter
from statistics import fmean, median, pstdev

from pydantic import Field

from ml.prepare_dataset import Contract, sha256
from ml.scibs.mapping import FEATURES, ID, require


class DuplicateRecords(ValueError):
    """Safe aggregate-only message from the steward preflight."""


class Approval(Contract):
    release_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    mapping_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    evidence_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    reuse_basis: str = Field(min_length=10)
    institutional_decision: str = Field(min_length=3)
    permits_training_and_aggregate_reporting: bool
    deidentified: bool
    unique_person_key_confirmed: bool
    coding_confirmed: bool
    missing_tokens: list[str]
    reviewers: list[str] = Field(min_length=2, max_length=2)


def read(path):
    require(path.is_file() and not path.is_symlink())
    return path.read_bytes()


def write(path, data):
    with path.open("xb") as stream:
        stream.write(data)


def encode(value):
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False).encode()


def authorize(work, audit):
    approval = Approval.model_validate_json(read(work / "approval.json"))
    require(
        all(
            (
                approval.deidentified,
                approval.permits_training_and_aggregate_reporting,
                approval.unique_person_key_confirmed,
                approval.coding_confirmed,
                approval.reuse_basis.strip(),
                approval.institutional_decision.strip(),
            )
        )
    )
    require(sha256(encode(audit)) == approval.mapping_sha256)
    proof = read(work / "authorization.evidence")
    require(bool(proof.strip()) and sha256(proof) == approval.evidence_sha256)
    require(len({name.strip().casefold() for name in approval.reviewers if name.strip()}) == 2)
    decisions = []
    for i, name in enumerate(approval.reviewers, 1):
        review = json.loads(read(work / f"review{i}.json"))
        require(review["reviewer"] == name and review["mapping_sha256"] == approval.mapping_sha256)
        codes = review["decisions"]
        require(codes.keys() == audit["items"].keys())
        for key, item in audit["items"].items():
            require(codes[key] is None or (not item["exclusion"] and codes[key] == item["code"]))
        decisions.append(codes)
    selected = {k: v for k, v in decisions[0].items() if v and decisions[1][k] == v}
    require(len(selected) == len(set(selected.values())) >= 10)
    return approval, selected


def parse(raw, fields, missing):
    require("" in missing)
    for token in missing:
        try:
            number = float(token)
        except ValueError:
            continue
        require(not math.isfinite(number) or not 1 <= number <= 7)
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = [name.strip() for name in next(rows)]
    require(len(header) == len(set(header)) and {ID, *FEATURES, *fields} <= set(header))

    def value(text, maximum):
        if text in missing:
            return None
        x = float(text)
        require(math.isfinite(x) and 1 <= x <= maximum and (maximum != 5 or x.is_integer()))
        return x

    records = []
    for row in rows:
        record = dict(zip(header, map(str.strip, row), strict=True))
        key = record[ID]
        require(key and key not in missing and key.isascii() and key.isdigit())
        records.append(
            (
                str(int(key)),
                [value(record[f], 7) for f in FEATURES],
                {k: value(record[k], 5) for k in fields},
            )
        )
    require(records)
    return records


def summary(rows):
    ids, x, y = zip(*rows, strict=True)
    distributions = {}
    for name, col in zip(FEATURES, zip(*x, strict=True), strict=True):
        observed = [v for v in col if v is not None]
        distributions[name] = dict(
            missing=len(rows) - len(observed),
            stats=[
                min(observed),
                median(observed),
                max(observed),
                fmean(observed),
                pstdev(observed),
            ]
            if observed
            else None,
        )

    def histogram(values):
        counts = Counter(values)
        return {str(k) if k else "missing": counts[k] for k in (1, 2, 3, 4, 5, None)}

    return dict(
        rows=len(rows),
        unique_ids=len(set(ids)),
        duplicate_ids=len(rows) - len(set(ids)),
        duplicate_vectors=len(rows) - len({encode([a, b]) for a, b in zip(x, y, strict=True)}),
        features=distributions,
        ratings=histogram(v for r in y for v in r.values()),
        by_item={k: histogram(r[k] for r in y) for k in y[0]},
    )


def split(rows, selected):
    require(len({r[0] for r in rows}) == len(rows))
    require(len({encode([a, b]) for _, a, b in rows}) == len(rows))
    codes = sorted(selected.values())
    fields = {v: k for k, v in selected.items()}
    ordered = sorted(rows, key=lambda r: sha256(("scibs-v1/42/" + r[0]).encode()))
    pairs = [[x, [ratings[fields[c]] for c in codes]] for _, x, ratings in ordered]
    a, b = round(0.70 * len(rows)), round(0.85 * len(rows))
    require(0 < a < b < len(rows))
    return codes, pairs[:a], pairs[a:b], pairs[b:]


def prepare(source, work, audit):
    approval, selected = authorize(work, audit)
    (file,) = source.glob("*/*SCIBS*.csv")
    require(not file.parent.is_symlink())
    raw = read(file)
    require(sha256(raw) == approval.release_sha256)
    rows = parse(raw, audit["items"], approval.missing_tokens)
    qa = summary(rows)
    if qa["duplicate_ids"] or qa["duplicate_vectors"]:
        raise DuplicateRecords(
            f"Duplicate IDs: {qa['duplicate_ids']}, duplicate vectors: "
            f"{qa['duplicate_vectors']}. Resolve with the steward."
        )
    metadata = dict(
        generation=audit["generation"],
        release=approval.release_sha256,
        mapping=approval.mapping_sha256,
        reviews=[sha256(read(work / f"review{i}.json")) for i in (1, 2)],
        approval=sha256(read(work / "approval.json")),
    )
    return partition(work, rows, selected, qa, metadata)


def partition(work, rows, selected, qa, metadata):
    codes, train, valid, test = split(rows, selected)
    require(all(any(row[1][i] is not None for row in train) for i in range(len(codes))))
    require(all(any(row[0][i] is not None for row in train) for i in range(len(FEATURES))))
    require(any(v is not None for _, y in valid for v in y))
    sealed = encode(dict(test=test, qa=qa))
    development = encode(
        dict(
            train=train,
            valid=valid,
            codes=codes,
            **metadata,
            sealed_sha256=sha256(sealed),
        )
    )
    write(work / "sealed.json", sealed)
    write(work / "development.json", development)
    return dict(train=len(train), validation=len(valid), test=len(test), jobs=len(codes))
