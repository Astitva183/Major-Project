"""Explicit, release-specific exploratory path. No approval or reviewer files created."""

from ml.prepare_dataset import sha256
from ml.scibs.data import encode, parse, partition, read, summary
from ml.scibs.mapping import require

MODE = "exploratory-provisional-v1"
NOTICE = "Exploratory SCIBS · Provisional mappings"
# Bind the opt-in to the exact release and panel audited for this experiment.
RELEASE = "a2876b63df1a196f3288781d7ff0fcc661fac3290036d93681991e6715b09e71"
MAPPING = "1e0733324fb04885ed52938caad70b83f5cdd84567a3b45f604d62d86fbff05f"


def panel(mapping):
    require(sha256(encode(mapping)) == MAPPING)
    selected = {k: v["code"] for k, v in mapping["items"].items() if not v["exclusion"]}
    require(len(selected) == len(set(selected.values())) == 48)
    return selected


def representatives(rows, selected):
    """One unit per exact model vector, including the missing-value pattern."""
    require(len({row[0] for row in rows}) == len(rows))
    unique = {}
    for key, x, ratings in sorted(rows, key=lambda row: int(row[0])):
        vector = (tuple(x), tuple(ratings[k] for k in sorted(selected)))
        unique.setdefault(vector, (key, x, ratings))
    return list(unique.values())


def prepare_exploratory(source, work, mapping, selected):
    (file,) = source.glob("*/*SCIBS*.csv")
    require(not file.parent.is_symlink())
    raw = read(file)
    require(sha256(raw) == RELEASE)
    rows = parse(raw, mapping["items"], [""])
    qa = summary(rows)
    units = representatives(rows, selected)
    qa["collapsed"] = len(rows) - len(units)
    return partition(
        work,
        units,
        selected,
        qa,
        dict(
            mode=MODE,
            release=RELEASE,
            mapping=MAPPING,
            generation=mapping["generation"],
            basis="Study owner confirmed reuse authorization. No documentary verification.",
            review="Provisional codebook crosswalk only. No independent reviewer decisions.",
            grouping="One lowest numeric ID per exact six-feature and mapped rating vector.",
        ),
    )
