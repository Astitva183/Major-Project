"""Offline reconstruction and ID-independence audit. No fitting or selection."""

import json

import torch

from ml.sk2.source import sha
from ml.sk7.data import DOC, build, queries, read
from ml.sk7.model import batch, panel
from ml.sk7.report import gates, locked
from ml.sk7.train import codes
from ml.sk7.walk import probes
from ml.skills.study import ranks


@torch.no_grad()
def main():
    d, e, train, models, sel = locked()
    results = json.loads((DOC / "results.json").read_bytes())
    assert results["lock"] == sha(DOC / "lock.json") and results["checks"] == gates(results)
    data, edges, known = build()
    assert data == d
    sets = queries(d)
    assert all(v == read(k) for k, v in sets.items())
    fit = d["parts"]["seen"] + d["parts"]["visible"]
    assert len(known) == len(fit) == len(e["roots"]) == 690
    assert not set(fit) & set(codes(d, "dev", "strict", "outside"))
    assert edges[:, 0].max() < len(fit) and known[edges[:, 0], edges[:, 2]].all()
    assert set(edges[:, 2].tolist()) == set(range(len(fit), len(fit) + len(d["keys"])))
    assert all(all(i != t for r, i, *_ in data["rows"][j]) for j, t in d["hidden"].items())
    assert all(known[j, len(fit) + d["hidden"][code]] for j, code in enumerate(fit))
    assert set(train.codes) <= set(d["parts"]["seen"])
    sig = [tuple(sorted(x)) for rows in sets.values() for _, x, *_ in rows]
    assert len(sig) == len(set(sig))
    dev = panel(d, e, codes(d, "seen", "visible", "dev"), train.codes, seed=7101)
    x, c, y = batch(sets["dev"], dev)
    lock = json.loads((DOC / "lock.json").read_bytes())
    for arm, ms in models.items():
        for m, row in zip(ms, [r for r in lock["runs"] if r["arm"] == arm], strict=True):
            if arm in ("A", "B"):
                try:
                    m(x, c, dev)
                except ValueError:
                    continue
                raise AssertionError("Unsupported fixed-root inference")
            s = m(x, c, dev)
            assert (1 / ranks(s, y).double()).mean().item() == row["curve"][-1][2]
            torch.testing.assert_close(m(x[:1], c[:1], dev), s[:1], atol=1e-5, rtol=1e-5)
    m = models[sel][0]
    assert not hasattr(m, "table") and not hasattr(m, "residual")
    del e["roots"]
    strict = panel(d, e, codes(d, "seen", "visible", "dev", "strict"))
    saved = json.loads((DOC / "walk.json").read_bytes())
    assert probes(m, d, e, train, strict, sets["strict"]) == saved
    reverse = panel(d, e, strict.codes[::-1])
    baseline = m(x[:1], c[:1], strict)
    other = m(x[:1], c[:1], reverse).flip(1)
    torch.testing.assert_close(baseline, other, atol=1e-5, rtol=1e-5)
    print("Reverse order max absolute delta", (baseline - other).abs().max().item())
    group = [r["code"] for r in saved["records"]]
    small = panel(d, e, group)
    assert m(x[:1], c[:1], small).shape == (1, 6)
    assert not hasattr(small, "roots")
    print("Projection, isolation, hashes, parity and six root-free traces passed.")


if __name__ == "__main__":
    main()
