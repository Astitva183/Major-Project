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


def independent(net, x, mode, *, trace=None):
    w = {k: v.numpy().astype(float) for k, v in net.state_dict().items()}

    def affine(name, value):
        return value @ w[name + ".weight"].T + w[name + ".bias"]

    p = affine("student", x)

    def match(actual, expected):
        np.testing.assert_allclose(actual.detach().numpy()[0], expected, atol=5e-6, rtol=1e-6)

    if trace is not None:
        match(trace[1], p)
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
        if trace is not None:
            for actual, expected in zip(trace[2][layer], (energy, a, context, h), strict=True):
                match(actual, expected)
    factors = w.get("factor")
    if mode == "generated":
        factors = np.tanh(affine("generator", (w["entities"][idx] + signed).mean(1)))
    phi = (p * h + p * factors) * 0.5 if mode == "weighted" else np.hstack((p * h, p * factors))
    scores = affine("head", phi).ravel() + w.get("bias", 0)
    cuts = np.r_[0.0, np.cumsum(np.logaddexp(0, w["gaps"]))]
    if trace is not None:
        for actual, expected in zip(trace[3:7], (p * h, p * factors, phi, scores), strict=True):
            match(actual, expected)
        match(trace[0], scores[:, None] - (cuts - cuts.mean()))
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
                answers = [8 - n if j in (3, 6) else n for n in levels for j in range(10)]
                primary = mode == "weighted"
                if primary:
                    # Decode from raw answers independently of score_answers and ORDER.
                    raw = np.array(answers).reshape(6, 10)
                    raw[:, [3, 6]] = 8 - raw[:, [3, 6]]
                    six = raw.mean(1)[[5, 4, 0, 3, 1, 2]]
                    mu, sd = (t.numpy() for t in encoder)
                    encoded = np.r_[(six - mu) / sd, np.zeros(6)]
                    np.testing.assert_allclose(x[0].numpy(), encoded, atol=1e-6, rtol=0)
                with torch.no_grad():
                    ref = independent(
                        net,
                        x[0].numpy().astype(float),
                        mode,
                        trace=net.components(x) if primary else None,
                    )
                actual = frozen.ratings(net, x).numpy()
                np.testing.assert_allclose(ref, actual, atol=1e-6, rtol=0)
                if name == "spatial":
                    require(
                        abs(samples[mode]["rating"] - actual[codes.index("15-2021.00")]) <= 1e-6
                    )
                if api:
                    strategy = "joint_kg_" + mode
                    request = dict(answers=answers, profile={})
                    if not primary:
                        request["strategy"] = strategy
                    response = client.post("/recommendations/learned", json=request)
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
