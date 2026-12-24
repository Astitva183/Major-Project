"""Read-only replay and post-lock audit. No optimizer or model selection."""

import json

import torch

from ml.sk7.model import batch, panel
from ml.sk8.data import DOC, FOLDS, fold, frame, hidden, queries, read, sha
from ml.sk8.report import gates, locked, metric, outcomes, top
from ml.sk8.train import mine
from ml.sk8.walk import replay


def record(name):
    return json.loads((DOC / name).read_bytes())


@torch.no_grad()
def main():
    torch.set_num_threads(1)
    assert record("typed-split.json")["protocol"] == sha(DOC / "protocol.md")
    z = record("results.json")
    assert z["lock"] == sha(DOC / "typed-lock.json") and gates(z) == z["checks"]
    raw = frame()
    seen = set()
    diagnostics = []
    for i in FOLDS:
        d, edges, known, _ = fold(raw, i)
        data, p, ms = locked(i)
        assert json.loads(json.dumps(d)) == data
        cold = set(d["test"])
        assert not cold.intersection(d["train"]) and not cold.intersection(seen)
        seen.update(cold)
        assert not any(map(hidden, d["keys"]))
        assert edges[:, 0].max() < len(d["train"]) <= edges[:, 2].min()
        assert known[edges[:, 0], edges[:, 2]].all()
        groups = queries(d, i)
        keys = set()
        for k, rows in groups.items():
            assert rows == read(i, k)
            for job, x, *_ in rows:
                assert (job in cold) == (k == "cold")
                key = tuple(sorted(x))
                assert key not in keys
                keys.add(key)
        rows = groups["train"]
        tp = panel(d, read(i, "emb.safetensors"), sorted({r[0] for r in rows}), seed=8101)
        samples, audit = mine(d, tp, *batch(rows, tp), i)
        assert audit == record("typed-lock.json")["folds"][i]["audit"]
        overlap = outcomes(tp, raw[-1], samples[2]) > 0
        diagnostics.append([[int((overlap & neg).sum()), int(neg.sum())] for neg in samples[4:]])
        # Audit seed variation and truncated profiles only after verifying the selection lock.
        x, c, y = batch(groups["cold"], p)
        target = outcomes(p, raw[-1], y)
        valid = target.any(1)
        training = {(tuple(sorted(ids)), k, a) for _, ids, k, a in rows}
        sparse = [((ids[0],), k, a) for _, ids, k, a in groups["cold"]]
        assert not training.intersection(sparse)
        by_arm = {}
        for name, models in ms.items():
            by_arm[name] = []
            for m in models:
                score = m(x, c, p)
                reduced = score.scatter(1, y[:, None], -1e20)
                ndcg = metric(reduced[valid], target[valid])[:, 0].mean()
                by_arm[name].append(float(ndcg))
        changes = []
        for m in ms["sk8"]:
            full = top(m(x, c, p))
            changes.append(
                [
                    int((full != top(s)).any(1).sum())
                    for s in (m(x[:, :1], c, p), m(x, torch.full_like(c, -1), p))
                ]
            )
        diagnostics[-1] = dict(
            overlap=diagnostics[-1], sparse_unique=len(set(sparse)), changes=changes, masked5=by_arm
        )
        for name, values in by_arm.items():
            expected = z["folds"][i]["full"]["means"][name]["masked"][0]
            assert abs(sum(values) / len(values) - expected) < 1e-7
        x, c, _ = batch(rows[:4], p)
        for models in ms.values():
            for model in models:
                torch.testing.assert_close(
                    model(x, c, p)[:1], model(x[:1], c[:1], p), rtol=1e-5, atol=1e-5
                )
    assert seen == set(raw[0])
    assert json.loads(json.dumps(replay())) == record("walk.json")
    if (DOC / "diagnostics.json").exists():
        assert diagnostics == record("diagnostics.json")
    print(json.dumps(diagnostics, indent=2))


if __name__ == "__main__":
    main()
