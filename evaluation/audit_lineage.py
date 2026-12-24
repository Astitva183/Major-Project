"""Read-only authorized development audit. No test object, optimization or participant output."""

import csv
import io
import json
import tempfile
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import torch
from safetensors.torch import load

from backend.app.main import app
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.embeddings import read_index
from backend.app.services.graph_service import graph_from_snapshot
from ml.joint import frozen, kg_frozen
from ml.joint import translation as tr
from ml.scibs import mapping
from ml.scibs.data import parse
from ml.scibs.exploratory import RELEASE, panel, representatives
from ml.scibs.mapping import require
from ml.scibs_dev import data, demo
from scripts.import_onet import import_release


def public(snap):
    archive = tr.ROOT / "data/raw/db_31_0_text.zip"
    with tempfile.TemporaryDirectory() as tmp:
        import_release(archive, Path(tmp), snap.source.retrieved_at)
        require(CatalogueRepository(Path(tmp)).snapshot().generation == snap.generation)
    graph = graph_from_snapshot(snap)
    index = read_index(graph, app.state.embedding_path)
    codes = sorted(o.occupation_id for o in snap.summaries)
    fields = [
        "Career Interest Types",
        "Specific Interest Areas",
        "Essential Skills",
        "Transferable Skills",
        "Work Activities",
    ]
    rows = {}
    with ZipFile(archive) as z:
        for i, field in enumerate(fields):
            with z.open("db_31_0_text/" + field + ".txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"), delimiter="\t")
                for n, row in enumerate(reader, 2):
                    if (
                        row["Scale ID"] != ("OI" if i < 2 else "IM")
                        or row.get("Not Relevant") == "Y"
                        or row.get("Recommend Suppress") == "Y"
                    ):
                        continue
                    value = float(row["Data Value"])
                    if value >= (4 if i < 2 else 3):
                        key = row["O*NET-SOC Code"], i, row["Element ID"]
                        require(key not in rows)
                        rows[key] = (value / (7 if i < 2 else 5), row["Element Name"], n, value)
    edges = tr.observations(graph, index)
    actual = {(e.job, e.relation, index.uids[e.concept].split(":")[-1]): e.weight for e in edges}
    require(actual == {k: v[0] for k, v in rows.items()} and len(edges) == len(rows) == 39540)
    return rows, codes, index


def development(snap):
    root = tr.ROOT / "private/neo-lab/scibs"
    selected = panel(mapping.audit(root, snap))
    train, valid, codes, generation = data.development()
    require(
        sorted(selected.values()) == codes == kg_frozen.LOCK["codes"]
        and generation == snap.generation
    )
    require((len(train), len(valid)) == (204, 43))
    # Pinned release only. The existing prefix join verifies the one extra row
    # within the development prefix before any job columns are decoded.
    items = data.questionnaire(root, [x for x, _ in train + valid])
    (path,) = root.glob("*/*SCIBS*.csv")
    raw = path.read_bytes()
    require(tr.digest(raw) == RELEASE)
    header, *lines = raw.splitlines()

    def order(key):
        return tr.digest(("scibs-v1/42/" + str(int(key))).encode())

    by_id = {int(line.partition(b",")[0]): line for line in lines}
    require(len(by_id) == len(lines) == 292)
    prefix = [by_id[k] for k in sorted(by_id, key=order)[:248]]
    records = parse(b"\n".join([header, *prefix]), selected, [""])
    unique = representatives(records, selected)
    keys = sorted(selected, key=selected.get)
    pairs = [
        [x, [ratings[k] for k in keys]]
        for _, x, ratings in sorted(unique, key=lambda r: order(r[0]))
    ]
    require(pairs == train + valid)
    _, _, _, qa = data.features(train, valid, items)
    a, b = [np.array([x for x, _ in group], dtype=float) for group in (train, valid)]
    mu, sd = np.nanmean(a, 0), np.nanstd(a, 0)
    x = np.column_stack((np.nan_to_num((b - mu) / sd), np.isnan(b)))
    truth = np.array([y for _, y in valid], dtype=float)
    require(np.isfinite(truth).sum() == 2056)
    old = demo.read(demo.BUNDLE)
    require(tr.digest(old) == demo.LOCK["sha256"])
    state = load(old)
    raw_items = np.array(items[:204], dtype=float)
    for k, t in dict(
        mu=mu, sd=sd, center=np.nanmean(raw_items, 0), scale=np.nanstd(raw_items, 0)
    ).items():
        np.testing.assert_allclose(state[k].numpy(), t, rtol=0, atol=1e-6)
    print("development rows", len(train), len(valid), "item checks", qa)
    return x, truth, mu, sd


def metrics(pred, truth):
    # Separate scalar reference with stable code-order tie breaking.
    rows = []
    for scores, y in zip(pred, truth, strict=True):
        observed = np.where(np.isfinite(y))[0]
        ranked = sorted(observed, key=lambda j: -scores[j])
        ideal = sorted(observed, key=lambda j: -y[j])

        def dcg(order, k, labels=y):
            return sum((labels[j] - 1) / np.log2(i + 2) for i, j in enumerate(order[:k]))

        err = scores[observed] - y[observed]
        rows.append(
            [
                *(dcg(ranked, k) / dcg(ideal, k) for k in (5, 10)),
                abs(err).mean(),
                np.sqrt((err**2).mean()),
            ]
        )
    return np.mean(rows, 0)


@torch.no_grad()
def check_records(x, truth, mu, sd):
    kg = json.loads((tr.DOC / "results.json").read_bytes())
    joint = json.loads((frozen.DIR / "aggregate.json").read_bytes())
    errors = []
    for mode, seed, loader in [(k, 42, kg_frozen) for k in kg_frozen.SERVED] + [
        (r["objective"], r["seed"], frozen) for r in frozen.LOCK["runs"]
    ]:
        model, enc, info = loader.restore_state(mode, seed)
        require(info["codes"] == kg_frozen.LOCK["codes"])
        for observed, target in zip(enc, (mu, sd), strict=True):
            np.testing.assert_allclose(observed.numpy(), target, atol=1e-6, rtol=0)
        pred = 1 + model(torch.tensor(x, dtype=torch.float32)).sigmoid().sum(-1)
        if loader is kg_frozen:
            row = next(r for r in kg["records"] if r["arm"] == mode and r["seed"] == seed)
            expected = row["metrics"]
        else:
            key = "joint" if mode == "ordinal" else mode
            row = next(r for r in joint["runs"] if r["name"] == key and r["seed"] == seed)
            expected = [row[k] for k in ("n5", "n10", "mae", "rmse")]
        errors.append(max(abs(metrics(pred.numpy(), truth) - expected)))
    print("validation states", len(errors), "max metric error", max(errors))
    require(max(errors) < 1e-6)


def corruptions(parts):
    # Reconstruct the random stream, without initializing or updating a model.
    with torch.random.fork_rng():
        torch.manual_seed(909)
        torch.randn(1142, 32)
        torch.randn(5, 32)
        rows = torch.tensor(parts["train"])
        mask = tr.known(parts["train"])
        freq = torch.zeros_like(mask, dtype=torch.long)
        for _ in range(40):
            h, r, t = tr.corrupt(rows[torch.randperm(len(rows))], mask).T
            freq.index_put_((h, r, t - tr.JOBS), torch.ones_like(h), accumulate=True)
        require(freq[mask].sum() == 0)
        for key in ("valid", "test"):
            counts = freq[tr.known(parts[key])]
            print(
                key,
                "graph corruption draws",
                int(counts.sum()),
                "distinct",
                int((counts > 0).sum()),
            )


def check_links(parts):
    """Reconstruct filtered ranks with sequential float32 sums and sets of true neighbors."""
    from collections import defaultdict

    meta = json.loads((tr.DOC / "links.json").read_bytes())
    raw = tr.PUBLIC.read_bytes()
    require(tr.digest(raw) == meta["sha256"])
    tensors = load(raw)
    for key in ("train", "swap"):
        require(tensors[key].tolist() == [list(row) for row in parts[key]])
    true = set(parts["train"] + parts["valid"] + parts["test"])
    require(len(true) == 39540)
    heads, tails = defaultdict(list), defaultdict(list)
    for i, r, j in true:
        heads[r, j].append(i)
        tails[i, r].append(j)
    discrepancies = 0
    max_change = 0.0
    for arm in ("word", "standard"):
        e = tensors[arm + ".entity"].double().numpy()
        rel = tensors[arm + ".relation"].double().numpy()
        np.testing.assert_allclose(np.linalg.norm(e, axis=1), 1, atol=2e-7)
        for split in ("valid", "test"):

            def rank(center, target, positives, entities):
                diff = np.abs(entities - center)
                # torch.cdist L1 accumulates coordinates left-to-right on this CPU.
                distances = (
                    np.cumsum(diff, axis=1)[:, -1] if entities.dtype == np.float32 else diff.sum(1)
                )
                goal = distances[target]
                distances[positives] = np.inf
                return 1 + (distances < goal).sum() + 0.5 * (distances == goal).sum()

            def ranks_for(entities, relations, rows=parts[split]):
                h, t = [], []
                for i, r, j in rows:
                    h.append(rank(entities[j] - relations[r], i, heads[r, j], entities))
                    t.append(rank(entities[i] + relations[r], j, tails[i, r], entities))
                return {"head": h, "tail": t, "both": h + t}

            native = ranks_for(e.astype(np.float32), rel.astype(np.float32))
            wide = ranks_for(e, rel)
            discrepancies += np.count_nonzero(np.array(native["both"]) != wide["both"])
            for side, values in native.items():
                ranks = np.array(values)
                measured = [np.mean(ranks <= 1), np.mean(ranks <= 10), np.mean(1 / ranks)]
                high = np.array(wide[side])
                max_change = max(max_change, abs(np.mean(1 / high) - measured[2]))
                require(measured[:2] == [np.mean(high <= 1), np.mean(high <= 10)])
                recorded = meta[arm][split][side]
                np.testing.assert_allclose(
                    measured, [recorded[k] for k in ("hits1", "hits10", "mrr")], rtol=0, atol=1e-12
                )
    print(
        "Independent graph ranks verified. Float64 rank differences and max MRR change",
        discrepancies,
        max_change,
    )


if __name__ == "__main__":
    frozen.setup()
    snapshot = app.state.catalogue.snapshot()
    public(snapshot)
    check_records(*development(snapshot))
    parts = tr.inputs()[1]
    corruptions(parts)
    check_links(parts)
