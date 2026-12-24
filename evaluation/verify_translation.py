"""Read-only CC-KG1 audit using public splits, frozen bundles and fictional profiles."""

import json
import sys

import numpy as np
import torch
from fastapi.testclient import TestClient
from safetensors.torch import load

from backend.app.main import app
from ml.joint import frozen, kg_frozen, translation
from ml.joint.kgcn import SERVED, neighborhood
from ml.scibs.mapping import require


def independent(net, x, mode):
    w = {k: v.numpy().astype(float) for k, v in net.state_dict().items()}

    def affine(name, value):
        return value @ w[name + ".weight"].T + w[name + ".bias"]

    p = affine("student", x)
    h = w["entities"]
    for layer, i in enumerate([1, 0]):
        idx = getattr(net, f"idx{i}").numpy()
        rel = getattr(net, f"rel{i}").numpy()
        signed = w["relations"][abs(rel) - 1] * np.sign(rel)[..., None]
        energy = signed @ p
        a = np.exp(energy - energy.max(1, keepdims=True))
        a /= a.sum(1, keepdims=True)
        context = (a[..., None] * h[idx]).sum(1)
        own = h[: len(idx)]
        inp = {"concat": np.hstack((own, context)), "neighbor": context}.get(mode, own + context)
        h = 1 / (1 + np.exp(-affine(f"layers.{layer}", inp)))
    factors = w.get("factor")
    if mode == "generated":
        factors = np.tanh(affine("generator", (w["entities"][idx] + signed).mean(1)))
    phi = (p * h + p * factors) * 0.5 if mode == "weighted" else np.hstack((p * h, p * factors))
    scores = affine("head", phi).ravel() + w.get("bias", 0)
    cuts = np.r_[0.0, np.cumsum(np.logaddexp(0, w["gaps"]))]
    return 1 + (1 / (1 + np.exp(cuts - cuts.mean() - scores[:, None]))).sum(1)


def check(api):
    torch.set_num_threads(1)
    raw = translation.PUBLIC.read_bytes()
    meta = json.loads((translation.DOC / "links.json").read_bytes())
    require(translation.digest(raw) == meta["sha256"])
    data = load(raw)
    _, parts = translation.inputs()
    for key, rows in parts.items():
        require(translation.digest(json.dumps(rows).encode()) == meta["splits"][key]["sha256"])
    train = set(parts["train"])
    require(not train.intersection(parts["valid"] + parts["test"]))
    truth = translation.known(parts["train"] + parts["valid"] + parts["test"])
    for arm in ["word", "standard"]:
        for key in ["valid", "test"]:
            require(
                translation.filtered(
                    parts[key], data[arm + ".entity"], data[arm + ".relation"], truth
                )
                == meta[arm][key]
            )
    codes = kg_frozen.LOCK["codes"]
    ids = sorted(r.occupation_id for r in app.state.catalogue.snapshot().summaries)
    samples = json.loads((translation.DOC / "results.json").read_bytes())["examples"]
    largest = count = 0
    with TestClient(app) as client:
        for mode in SERVED:
            net, encoder, _ = kg_frozen.restore_state(mode)
            graph, _ = neighborhood(data, [ids.index(c) for c in codes], mode)
            require(all(torch.equal(getattr(net, k), v) for k, v in graph.items()))
            for name, levels in frozen.PRESETS.items():
                x = frozen.preset(name, *encoder)
                ref = independent(net, x[0].numpy().astype(float), mode)
                actual = frozen.ratings(net, x).numpy()
                np.testing.assert_allclose(ref, actual, atol=1e-6, rtol=0)
                if name == "spatial":
                    require(
                        abs(samples[mode]["rating"] - actual[codes.index("15-2021.00")]) <= 1e-6
                    )
                if api:
                    answers = [8 - n if j in (3, 6) else n for n in levels for j in range(10)]
                    strategy = "joint_kg_" + mode
                    response = client.post(
                        "/recommendations/learned",
                        json=dict(strategy=strategy, answers=answers, profile={}),
                    )
                    require(
                        response.status_code == 200
                        and response.headers["cache-control"] == "no-store"
                    )
                    body = response.json()
                    require(
                        body["checkpoint"] == kg_frozen.LOCK["sha256"]
                        and body["strategy"] == strategy
                    )
                    for row, j in zip(
                        body["suggestions"], np.argsort(-ref, kind="stable"), strict=True
                    ):
                        require(
                            row["occupation"]["occupation_id"] == codes[j]
                            and row["rating"] == actual[j]
                        )
                count += len(ref)
                largest = max(largest, float(abs(ref - actual).max()))
    print(dict(api=api, ratings=count, max_error=largest))


if __name__ == "__main__":
    check("--standalone" not in sys.argv)
