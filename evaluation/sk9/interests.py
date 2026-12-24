"""Descriptive counterfactual only. No further adoption candidates."""

import torch

from backend.app.services.context_graph import GEN
from backend.app.services.ranking.skills import bundle, features
from evaluation.discipline_audit import profile

from .policy import compare
from .study import write


@torch.no_grad()
def main():
    torch.set_num_threads(1)
    m, d, _ = bundle(GEN)
    codes = d["codes"]
    p = profile("Python|SQL", None)
    ids = list(features(p, d["nodes"])[0])
    base, t = compare(m, codes, ids, [])
    records = []
    for i, node in enumerate(d["nodes"]):
        if node["kind"] != "Interest" or not node["element_id"].startswith("1.B.1."):
            continue
        declared = p.model_copy(update={"interests": [node["name"]]})
        mixed, excluded = features(declared, d["nodes"])
        assert set(mixed) == {i, *ids} and not excluded
        trace = {}
        legacy = m(torch.tensor([list(mixed)]), trace)[0]
        support = m.evidence.visible[i].float()
        # Descriptive sensitivity to a confirmed type, kept outside preparation.
        direction = 8 * (1 - 0.5 * support.mean()) * support
        separated = torch.from_numpy(base["frequency"]) + direction
        record = dict(
            name=node["name"],
            element=node["element_id"],
            df=int(support.sum()),
            legacy_encoder_change=float((trace["student"] - t["student"]).norm()),
        )
        for method, scores in (("legacy", legacy), ("separate", separated)):
            record[method] = [
                dict(code=codes[j], match=bool(support[j]), score=float(scores[j]))
                for j in scores.argsort(descending=True, stable=True)[:5].tolist()
            ]
        records.append(record)
    assert len(records) == 6
    write("interests", dict(preparation=[d["nodes"][i]["name"] for i in ids], probes=records))


if __name__ == "__main__":
    main()
