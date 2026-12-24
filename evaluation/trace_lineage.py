"""Fictional paired walkthrough. Print selected activations, never a serialized model."""

import json

import torch
from fastapi.testclient import TestClient
from safetensors.torch import load

from backend.app.main import app
from evaluation.audit_lineage import public
from ml.joint import frozen, kg_frozen
from ml.joint import translation as tr
from ml.joint.kgcn import sample
from ml.joint.model import RELATIONS
from ml.scibs.mapping import require

JOB = "15-2021.00"


def vec(t):
    return [round(v, 7) for v in t.flatten().tolist()]


@torch.no_grad()
def trace():
    frozen.setup()
    rows, ids, index = public(app.state.catalogue.snapshot())
    raw = tr.PUBLIC.read_bytes()
    require(tr.digest(raw) == json.loads((tr.DOC / "links.json").read_bytes())["sha256"])
    data = load(raw)
    codes = kg_frozen.LOCK["codes"]
    j = codes.index(JOB)
    levels = frozen.PRESETS["spatial"]
    answers = [8 - n if i in (3, 6) else n for n in levels for i in range(10)]
    result = dict(answers=answers, job=JOB)
    _, nodes = sample(data["train"].tolist(), [ids.index(c) for c in codes])
    with TestClient(app) as client:
        for strategy in ("joint_combined", "joint_kg_weighted"):
            original = strategy == "joint_combined"
            loader = frozen if original else kg_frozen
            net, enc, panel = loader.restore_state(strategy[6:], 42)
            require(codes == panel["codes"])
            x = frozen.encode_answers(answers, *enc)
            result["x"] = vec(x)
            if original:
                z, p, m, w, h, a, b, s = net.components(x)
                valid = net.data.mask[j]
                neigh = net.data.ids[j, valid]
                types = net.data.types[j, valid]
                attention = w[j, 0, valid]
                scores = m[j, valid] @ p[0] / 32**0.5
                joined = torch.cat((a[0, j], b[0, j]))
                info = dict(context=vec(h[0, j]), degree=len(neigh))
            else:
                z, p, steps, a, b, f, s, _ = net.components(x)
                scores, attention = steps[0][0][0, j], steps[0][1][0, j]
                neigh = [nodes[k] - tr.JOBS for k in net.idx0[j]]
                types = net.rel0[j] - 1
                joined = f[0, j]
                torch.testing.assert_close(net.entities, data["word.entity"][nodes])
                first = nodes[net.idx0[j, 0]]
                info = dict(
                    word2vec=vec(data["text"][first, :4]),
                    occupation_text=vec(data["text"][ids.index(JOB), :4]),
                    occupation_transe=vec(net.entities[j, :4]),
                    concept_transe=vec(data["word.entity"][first, :4]),
                    relation_start=vec(data["word.relation"][types[0], :4]),
                    relation_final=vec(net.relations[types[0], :4]),
                    layers=[
                        dict(summary=vec(step[2][0, j]), output=vec(step[3][0, j]))
                        for step in steps
                    ],
                )
            neighbors = []
            for k, r, u, v in zip(neigh, types, scores, attention, strict=True):
                concept = index.uids[k].split(":")[-1]
                weight, name, line, value = rows[JOB, int(r), concept]
                neighbors.append(
                    [RELATIONS[r], concept, name, line, value, weight, float(u), float(v)]
                )
            logits = z[0, j]
            info.update(
                student=vec(p),
                neighbors=neighbors,
                factor_first=vec(net.factor[j, :4]),
                graph_product=vec(a[0, j]),
                gmf_product=vec(b[0, j]),
                fused=vec(joined),
                linear=float(net.head.weight[0] @ joined),
                bias=float(net.bias[j] + net.head.bias[0]),
                score=float(s[0, j]),
                cuts=vec(s[0, j] - logits),
                logits=vec(logits),
                tails=vec(logits.sigmoid()),
            )
            pred = frozen.ratings(net, x)
            response = client.post(
                "/recommendations/learned",
                json=dict(strategy=strategy, answers=answers, profile={})
                if original
                else dict(answers=answers, profile={}),
            )
            response.raise_for_status()
            require(response.json()["strategy"] == strategy)
            ranked = response.json()["suggestions"]
            for q, item in zip(pred.argsort(descending=True, stable=True), ranked, strict=True):
                require(
                    codes[q] == item["occupation"]["occupation_id"]
                    and item["rating"] == float(pred[q])
                )
            info["ranking"] = [
                [r["rank"], r["occupation"]["occupation_id"], r["occupation"]["title"], r["rating"]]
                for r in ranked
            ]
            result[strategy] = info
    return result


if __name__ == "__main__":
    print(json.dumps(trace(), indent=2, allow_nan=False))
