"""Read-only reconstruction, split checks and fictional inference replay."""

import json
from itertools import combinations

import torch
from safetensors.torch import load_file

from ml.sk2.source import sha
from ml.sk4.study import load
from ml.sk5.model import batch
from ml.sk5.prepare import DOC, D, J, inventory, project
from ml.sk5.train import checked, inputs, restore
from ml.sk5.walk import pairs
from ml.skills.study import ranks


@torch.no_grad()
def main():
    ref, d = load()
    results = json.loads((DOC / "results.json").read_bytes())
    assert sha(DOC / "lock.json") == results["lock"]
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert sha(DOC / "projection.json") == lock["projection"]
    meta = json.loads((DOC / "projection.json").read_bytes())
    for filename in meta["hashes"]:
        checked(filename)
    codes, keys, ctx, known, edges, parts = project()
    g = load_file(checked("graph.safetensors"))
    assert codes == d["codes"] and keys == json.loads(checked("keys.json").read_bytes())
    assert torch.equal(known, g["known"]) and torch.equal(ctx, g["ctx"])
    assert torch.equal(edges, g["edges"]) and inventory(edges, known.shape[1]) == meta["graph"]
    links = {(j, t) for j, _, t in edges.tolist()}
    groups = []
    sigs = set()
    for label, part in parts.items():
        assert inputs(label) == part
        groups.append({q[0] for rows in part.values() for q in rows})
        for j, t in part["masked"]:
            assert (j, J + D + t) not in links and not ctx[t, j] and known[j, J + D + t]
        for j, x, k, a in part["full"]:
            sig = tuple(sorted(x))
            assert sig not in sigs and all((j, J + i) in links for i in x)
            sigs.add(sig)
            assert all(t < 0 or (j, J + D + t) in links for t in (k, a))
    assert all(not a & b for a, b in combinations(groups, 2))
    x, c, y = batch(parts["dev"]["full"])
    for row in lock["runs"]:
        model = restore(ref, row)
        assert (1 / ranks(model(x, c), y).double()).mean().item() == row["mrr"]
    candidate = restore(ref, lock["runs"][lock["selected"]])
    assert pairs(candidate, d) == results["pairs"]
    print("Verified graph, masks, training boundaries, all development scores and 14 traces.")


if __name__ == "__main__":
    main()
