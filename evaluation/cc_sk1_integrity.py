"""Prepared lab only. Reconstruct graph buffers and differentiate one fictional score."""

import json
from hashlib import sha256

import torch
from safetensors.torch import load_file

from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.skills import features
from ml.skills.data import DOC, WORK, read
from ml.skills.model import projection, restore, triples


def verify():
    torch.set_num_threads(1)
    data = read()
    lock = json.loads((DOC / "lock.json").read_bytes())
    for run in lock["runs"]:
        path = WORK / run["file"]
        assert sha256(path.read_bytes()).hexdigest() == run["sha256"]
        assert all(v.isfinite().all() for v in load_file(path).values())
    metadata = (WORK / "mapping.json").read_bytes()
    assert sha256(metadata).hexdigest() == lock["mapping"]
    assert json.loads(metadata) == {k: data[k] for k in ("generation", "nodes", "codes")}
    model = restore(load_file(WORK / lock["selected"]))
    edges, mask = triples(data)
    means, present = projection(model.entity, edges, len(mask))
    assert torch.equal(means, model.means) and torch.equal(present, model.present)
    claims = json.loads((DOC / "cases.json").read_bytes())["cases"]["software"]["inputs"]
    ids, _ = features(StudentProfile(skills=claims), data["nodes"])
    trace = {}
    scores = model(torch.tensor([list(ids)]), trace)
    fused = torch.cat((trace["gcn"], trace["gmf"]), 2)
    torch.testing.assert_close(scores, model.head(fused).squeeze(2), atol=1e-5, rtol=1e-5)
    scores.max().backward()
    norms = {name: p.grad.norm().item() for name, p in model.named_parameters()}
    assert all(0 < v < float("inf") for v in norms.values())
    print(len(lock["runs"]), "verified. Gradient norms of fictional top logit", norms)


if __name__ == "__main__":
    verify()
