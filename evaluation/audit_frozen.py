"""Offline numerical cross-check of both private bundles. No training or student files."""

import hashlib
import json
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from safetensors.numpy import load

from backend.app.main import app
from ml.export_graph import load_graph
from ml.joint.frozen import PRESETS

ROOT = Path(__file__).resolve().parents[1]


def weights(folder, name):
    lock = json.loads((ROOT / "ml" / folder / "freeze.json").read_bytes())
    raw = (ROOT / "private" / f"scibs-{name}-v1.safetensors").read_bytes()
    if hashlib.sha256(raw).hexdigest() != lock["sha256"]:
        raise ValueError("Checkpoint mismatch")
    return load(raw)


def state(bundle, name):
    prefix = name + ".42."
    return {k[len(prefix) :]: v.astype(float) for k, v in bundle.items() if k.startswith(prefix)}


def affine(w, name, x):
    return x @ w[name + ".weight"].T + w[name + ".bias"]


def decode(w, products):
    s = affine(w, "head", products).ravel() + w["bias"]
    c = np.cumsum(np.r_[0.0, np.logaddexp(0, w["gaps"])])
    return 1 + (1 / (1 + np.exp(c - c.mean() - s[:, None]))).sum(1)


def joint(bundle, name, x):
    w = state(bundle, name)
    p = affine(w, "student", x)
    values = bundle["vectors"].astype(float) @ w["semantic.weight"].T
    contexts = []
    # Independently discard padding before softmax, one job at a time.
    for j, valid in enumerate(bundle["mask"]):
        m = values[bundle["ids"][j, valid]] + w["relations"][bundle["types"][j, valid]]
        m += bundle["values"][j, valid, None] * w["scale"]
        e = (m @ p) / np.sqrt(32)
        a = np.exp(e - e.max())
        contexts.append((a / a.sum()) @ m)
    return decode(w, np.column_stack([p * contexts, p * w["factor"]]))


def cold_trace(bundle, codes):
    """Recompute saved scalar arithmetic only. CC-OC1 never saved trained states."""
    record = json.loads((ROOT / "docs/cold_start/aggregate.json").read_bytes())
    t = record["trace"]
    code = t["code"]
    assert code in record["assignments"][0]["held"]
    obs = next(
        o
        for o in app.state.catalogue.snapshot().detail(code).specific_interest_areas
        if o.source_row == 6511
    )
    assert obs.element_id == "1.B.3.p" and obs.scale_id == "OI"
    assert t["concept_uid"].endswith(":" + obs.element_id) and t["relation"] == 1
    assert t["value"] == obs.value / 7 == 0.75
    assert bundle["mask"][codes.index(code)].sum() == t["degree"] == 7
    # Same six-composite training normalization as the released joint model.
    x = (np.array([6, 7, 4, 6, 3, 4]) - bundle["mu"]) / bundle["sd"]
    np.testing.assert_allclose(np.r_[x, np.zeros(6)], t["x"], atol=1e-6)
    # The archived projection uses a single vector GEMV, the message a batched
    # GEMM. Check the float32 results in ULPs rather than as equal real sums.
    np.testing.assert_array_max_ulp(
        np.float32(t["projected"] + t["relation_offset"] + t["scaled"]),
        np.float32(t["message"]),
        maxulp=3,
    )
    np.testing.assert_allclose(
        t["student"][0] * np.array([t["context"], t["factor"]]), t["products"]
    )
    score = sum(t["terms"]) + t["bias"]
    np.testing.assert_allclose(score, t["score"])
    cuts = np.array(t["cuts"])
    assert (np.diff(cuts) > 0).all() and abs(cuts.mean()) < 1e-6
    tails = 1 / (1 + np.exp(cuts - score))
    np.testing.assert_allclose(tails, t["tails"], atol=1e-7)
    ranking = sorted(t["ranking"], key=lambda r: (-r[2], r[0]))
    assert ranking == t["ranking"] and ranking[3][0] == code
    assert sorted(r[0] for r in ranking) == record["assignments"][0]["held"]
    np.testing.assert_allclose(1 + tails.sum(), ranking[3][2], atol=1e-6)
    return float(1 + tails.sum())


def check():
    old = weights("scibs_dev", "demo")
    new = weights("joint", "joint")
    graph = load_graph()
    x = graph.x.numpy().astype(float)
    assert x.shape == (1142, 388) and graph.edge_index.shape == (2, 79080)
    a = np.eye(len(x))
    a[tuple(graph.edge_index.numpy())] = 1
    np.testing.assert_array_equal(a, a.T)
    d = a.sum(1)
    s = a / np.sqrt(np.outer(d, d))
    g = state(old, "combined_center")
    f = state(old, "gmf_both")
    h = affine(g, "layers.0", s @ x)
    h += affine(g, "layers.1", s @ np.maximum(h, 0))
    h = h[graph.occupation_indices.numpy()[old["indices"]]]
    jobs = h - h.mean(0) + g["factor"]
    codes = [graph.occupation_ids[j] for j in old["indices"]]
    assert codes == json.loads(new["index"].tobytes())["codes"]
    errors = {}
    with TestClient(app) as client:
        for levels in PRESETS.values():
            answers = [8 - v if i in (3, 6) else v for v in levels for i in range(10)]
            six = np.array(levels)[[5, 4, 0, 3, 1, 2]]
            u = np.r_[(six - old["mu"]) / old["sd"], np.zeros(6)]
            both = np.r_[u, (np.repeat(levels, 10) - old["center"]) / old["scale"], np.zeros(60)]
            p = affine(g, "student.3", np.maximum(affine(g, "student.0", u), 0))
            gmf = decode(f, affine(f, "student", both) * f["factor"])
            z = np.r_[(six - new["mu"]) / new["sd"], np.zeros(6)]
            expected = dict(
                gcn=decode(g, p * jobs),
                gmf=gmf,
                fusion=gmf,
                joint_ordinal=joint(new, "ordinal", z),
                joint_combined=joint(new, "combined", z),
            )
            for strategy, scores in expected.items():
                response = client.post(
                    "/recommendations/learned",
                    json=dict(profile={}, strategy=strategy, answers=answers),
                )
                response.raise_for_status()
                rows = response.json()["suggestions"]
                order = np.argsort(-scores, kind="stable")
                assert [r["occupation"]["occupation_id"] for r in rows] == [codes[i] for i in order]
                delta = np.abs(scores[order] - [r["rating"] for r in rows])
                np.testing.assert_allclose(delta, 0, atol=1e-5)
                errors[strategy] = max(errors.get(strategy, 0), float(delta.max()))
    return dict(max_abs_error=errors, archived_cold_rating=cold_trace(new, codes))


if __name__ == "__main__":
    print(json.dumps(check()))
