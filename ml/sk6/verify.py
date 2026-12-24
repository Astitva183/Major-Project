"""Restore all checkpoints and replay the recorded demonstration without optimization."""

import json

import torch

from ml.sk2.source import sha
from ml.sk5.model import batch
from ml.sk6.data import DOC, audit, construct, rows
from ml.sk6.report import gates, locked
from ml.sk6.walk import walkthrough
from ml.skills.study import ranks


@torch.no_grad()
def main():
    ref, d, models, sel, g = locked()
    lock = json.loads((DOC / "lock.json").read_bytes())
    result = json.loads((DOC / "results.json").read_bytes())
    assert result["lock"] == sha(DOC / "lock.json") and result["checks"] == gates(result)
    source, parts = construct()
    assert all(torch.equal(t, source[k]) for k, t in g.items())
    assert all(rows(k) == v for k, v in parts.items())
    audit(g, parts)
    x, c, y = batch(parts["dev"])
    for arm, ms in models.items():
        expected = [r for r in lock["runs"] if r["arm"] == arm]
        for m, r in zip(ms, expected, strict=True):
            scores = m(x, c)
            assert (1 / ranks(scores, y).double()).mean().item() == r["mrr"]
            torch.testing.assert_close(scores[:1], m(x[:1], c[:1]), atol=1e-5, rtol=1e-5)
            if arm in ("A", "C"):
                cold = torch.ones(len(m.roots), dtype=torch.bool)
                cold[m.jobs] = False
                defaults = m.roots if arm == "A" else m.generator(m.means.flatten(1))
                assert torch.equal(m.factors(m.means)[cold], defaults[cold])
    demo = walkthrough(models[sel][0], d, g, result["example"]["query"])
    assert all(result[k] == v for k, v in demo.items())
    print("Verified split, projection, development scores, batch parity and demonstrations.")


if __name__ == "__main__":
    main()
