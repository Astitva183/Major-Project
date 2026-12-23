"""Exact development-file boundary and optional, predictor-only questionnaire join."""

import json
from pathlib import Path

import torch

from backend.app.core.config import PROJECT_ROOT
from ml.prepare_dataset import sha256
from ml.scibs.data import read
from ml.scibs.exploratory import MAPPING, MODE, RELEASE
from ml.scibs.mapping import DICTIONARY, FEATURES, ID, require, sheet
from ml.scibs.models import tensors, transform
from ml.scibs.scoring import ORDER

DEVELOPMENT = "8a2a4135172003f9bea449bf252525162c93c07f0501394425af156911059c5a"


def development():
    raw = read(PROJECT_ROOT / "private/scibs-exploratory-v1/development.json")
    require(sha256(raw) == DEVELOPMENT)
    d = json.loads(raw)
    require(d["mode"] == MODE and d["release"] == RELEASE and d["mapping"] == MAPPING)
    return d["train"], d["valid"], d["codes"], d["generation"]


def align(keys, known, items):
    """Require a unique predictor sequence in a sorted prefix containing one extra row."""
    require(len(keys) == len(known) + 1)
    skips = [i for i in range(len(keys)) if keys[:i] + keys[i + 1 :] == known]
    require(skips and skips[-1] < len(known) and len(keys) == len(items))
    require(all(items[i] == items[skips[0]] for i in skips))
    return items[: skips[0]] + items[skips[0] + 1 :]


def questionnaire(root: Path, known):
    (book,) = root.glob("*/*SCIBS*.xlsx")
    rows = list(sheet(book, DICTIONARY))
    names = [r["A"] for r in rows[3:63]]
    anchors = {
        r["A"]: (r["C"], rows[i + 6]["C"])
        for i, r in enumerate(rows)
        if i >= 264 and r.get("A") in names
    }
    for i, name in enumerate(names):
        ends = ("Completely false", "Completely true")
        require(anchors[name] == (ends[::-1] if i % 10 in (3, 6) else ends))
    (file,) = root.glob("*/*SCIBS*.csv")
    raw = read(file)
    require(sha256(raw) == RELEASE)
    header, *lines = raw.splitlines()
    columns = header.decode("utf-8-sig").split(",")
    require(
        len(columns) == 261 and columns[:61] == [ID, *names] and tuple(columns[245:251]) == FEATURES
    )

    # Rank by original ID only. Never tokenize the middle block of career responses.
    def position(line):
        key = str(int(line.partition(b",")[0]))
        return sha256(("scibs-v1/42/" + key).encode())

    prefix = sorted(lines, key=position)[: len(known) + 1]

    def number(v):
        return float(v) if v.strip() else None

    keys = [[number(v) for v in line.rsplit(b",", 16)[1:7]] for line in prefix]
    items = [[number(v) for v in line.split(b",", 61)[1:61]] for line in prefix]
    require(
        all(len(row) == 60 and all(v is None or v in range(1, 8) for v in row) for row in items)
    )
    return align(keys, known, items)


def features(train, valid, items):
    x, y = tensors(train)
    v, z = tensors(valid)
    raw, _ = tensors([(r, [0]) for r in items])
    # Verify direction and means against training composites only.
    blocks = raw[: len(x)].reshape(-1, 6, 10)
    target = x[:, ORDER]
    flipped = blocks.clone()
    flipped[:, :, [3, 6]] = 8 - flipped[:, :, [3, 6]]

    def matches(b):
        return int(torch.isclose(b.nanmean(2), target, atol=1e-5, equal_nan=True).sum())

    qa = dict(
        matches=matches(blocks),
        observed_composites=int(target.isfinite().sum()),
        observed_matches=int(
            (torch.isclose(blocks.nanmean(2), target, atol=1e-5) & target.isfinite()).sum()
        ),
        double_reversed=matches(flipped),
        total=target.numel(),
        missing_train=int(raw[: len(x)].isnan().sum()),
        missing_valid=int(raw[len(x) :].isnan().sum()),
    )
    require(
        qa["matches"] > qa["double_reversed"]
        and qa["observed_matches"] == qa["observed_composites"]
    )

    def scale(a, b):
        mu = a.nanmean(0)
        require(mu.isfinite().all())
        sd = (a - mu).square().nanmean(0).sqrt()
        enc = mu, torch.where(sd > 0, sd, 1.0)
        return transform(a, enc), transform(b, enc)

    a, b = scale(x, v)
    c, d = scale(raw[: len(x)], raw[len(x) :])
    return (
        {"six": (a, b), "items": (c, d), "both": (torch.cat([a, c], 1), torch.cat([b, d], 1))},
        y,
        z,
        qa,
    )
