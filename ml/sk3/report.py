"""Locked application comparison. No historical test queries."""

import json
from time import perf_counter

import numpy as np
import torch
from safetensors.torch import load_file
from torch.nn.functional import normalize

from backend.app.services.embeddings import encode, local_encoder
from ml.sk2.fit import checkpoint
from ml.sk2.source import OLD, sha
from ml.sk3.data import DOC, WORK, write
from ml.sk3.fit import historical, tensor
from ml.sk3.model import Evidence, Head, Ranker, restore
from ml.skills.model import restore as neural
from ml.skills.study import ranks

KEYS = ["MRR", "R5", "NDCG5", "support", "omitted"]


def top(s, n=5):
    return s.argsort(descending=True, stable=True)[:, :n]


def candidates(count, rare, semantic, latent):
    mask = (count >= 0.5) & rare
    mask.scatter_(1, top(semantic, 60), True)
    mask.scatter_(1, top(latent, 60), True)
    return mask | (torch.zeros_like(mask).scatter_(1, top(count, 60), True) & (count > 0))


def latency(fn, x):
    fn(x[:1])
    times = []
    for _ in range(31):
        start = perf_counter()
        fn(x[:1])
        times.append(1000 * (perf_counter() - start))
    return float(np.median(times))


def measure(s, y, share, omitted):
    rank = ranks(s, y).double()
    hit = (rank <= 5).double()
    ids = top(s)
    keep = ids != y[:, None]
    supported = share.gather(1, ids).mean(1)
    extra = (omitted.gather(1, ids) & keep).sum(1) / keep.sum(1)
    return torch.stack([1 / rank, hit, hit / (rank + 1).log2(), supported, extra], 1).numpy()


def bootstrap(delta, idx):
    return dict(
        zip(KEYS, np.percentile(delta[idx].mean(1), [2.5, 97.5], axis=0).T.tolist(), strict=True)
    )


def compare(rows, x, y, ev, models, v):
    share = ev(x)[:, :, 0]
    omitted = ev.visible[torch.tensor([r[2] for r in rows])]
    roots = normalize(ev.visible.T.float() @ v)

    def semantic(q):
        return normalize(v[q].mean(1)) @ roots.T

    def direct(q):
        return ev.visible[q].float().mean(1)

    def retrieve(q, latent):
        rare = (ev.idf[q] >= (1 + np.log(921 / 93)))[:, :, None]
        return candidates(direct(q), (ev.visible[q] & rare).any(1), semantic(q), latent)

    def shortlist(q):
        latent = models["joint"](q)
        return latent.masked_fill(~retrieve(q, latent), torch.finfo(latent.dtype).min)

    scores = {}
    methods = {}
    values = {}
    for name, fn in {
        **models,
        "direct": direct,
        "MiniLM": semantic,
        "shortlist": shortlist,
    }.items():
        s = fn(x)
        scores[name] = s
        a = measure(s, y, share, omitted)
        values[name] = a
        methods[name] = dict(
            **dict(zip(KEYS, a.mean(0), strict=True)),
            coverage=top(s).unique().numel() / s.size(1),
            ms=latency(fn, x),
        )
    idx = np.random.default_rng(3302).integers(len(y), size=(2000, len(y)))
    for k, a in values.items():
        methods[k]["ci"] = bootstrap(a, idx)
        methods[k]["gain_ci"] = bootstrap(values["SK3"] - a, idx)
    mask = retrieve(x, scores["joint"])
    capture = mask.gather(1, y[:, None]).double()[:, 0].numpy()
    t = {}
    m = models["SK3"]
    m(x, t)
    changes = {}
    for removed, part in [("GMF", "graph_score"), ("GCN", "gmf_score"), ("evidence", None)]:
        s = m.head(t[part], t["student"], t["evidence"]) if part else t["neural"]
        changes[removed] = int((top(s) != top(scores["SK3"])).any(1).sum())
    report = dict(
        n=len(rows),
        methods=methods,
        candidates=mask.sum(1).float().mean().item(),
        candidate_recall=capture.mean(),
        candidate_ci=np.percentile(capture[idx].mean(1), [2.5, 97.5]).tolist(),
        changes=changes,
    )
    print(len(y), report["candidate_recall"], changes, flush=True)
    for name, z in methods.items():
        print(name, *(round(z[k], 5) for k in KEYS), flush=True)
    return report


def gate(results):
    z = results["full"]
    base, j = [z["methods"][k] for k in ("joint", "SK3")]
    short = results["short"]["methods"]
    return dict(
        size=z["n"] >= 100,
        support=bool(j["support"] - base["support"] >= 0.10 and base["gain_ci"]["support"][0] > 0),
        mrr=bool(j["MRR"] - base["MRR"] >= 0.05),
        short=bool(short["SK3"]["support"] >= short["joint"]["support"] - 0.02),
        omitted=bool(j["omitted"] >= base["omitted"] - 0.02),
        coverage=j["coverage"] >= 0.9 * base["coverage"],
        participation=min(z["changes"].values()) > 0,
        latency=j["ms"] < 50,
    )


@torch.no_grad()
def main():
    torch.set_num_threads(1)
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert not (DOC / "results.json").exists()
    assert all(
        sha(DOC / f) == lock[k]
        for f, k in [
            ("protocol.md", "protocol"),
            ("profiles.json", "profiles"),
            ("audit.json", "audit"),
        ]
    )
    assert (
        sha(OLD / "mapping.json") == lock["mapping"]
        and sha(WORK / "joint.safetensors") == lock["checkpoint"]
    )
    audit = json.loads((DOC / "audit.json").read_bytes())
    assert all(sha(WORK / k) == h for k, h in audit["files"].items())
    v = torch.tensor(
        encode(
            local_encoder(),
            [n["name"] for n in json.loads((OLD / "mapping.json").read_bytes())["nodes"]],
        )
    )
    models = {a: historical(a) for a in ["joint", "gcn", "gmf", "free", "randomized"]}
    old = json.loads((DOC.parent / "sk2/lock.json").read_bytes())
    models["SK2"] = checkpoint(next(r for r in old["runs"] if r["file"] == old["selected"]))
    frozen = restore(load_file(WORK / "joint.safetensors"))
    ev = frozen.evidence
    models["SK3"] = frozen
    for name, runs in lock["arms"].items():
        for r in runs:
            file = WORK / (r["name"] + ".safetensors")
            assert sha(file) == r["sha"]
            head = Head(name == "gate")
            head.load_state_dict(load_file(file))
            models[r["name"]] = Ranker(models["joint"], ev, head)
    rows = json.loads((WORK / "final.json").read_bytes())
    x, y = tensor(rows)
    results = {
        name: compare(rows, q, y, ev, models, v) for name, q in [("full", x), ("short", x[:, :2])]
    }
    masked = [r for r in rows if r[3]]
    x, y = tensor(masked, 3)
    edges = json.loads((WORK / "dev.json").read_bytes())["graph"]
    links = torch.tensor([[j, i] for j, _, i, *_ in edges]).T
    reduced = Evidence(len(ev.discount), ev.kind, links, ev.im[links[1], links[0]])
    assert not reduced.visible[x, y[:, None]].any()
    controls = {}
    for run in lock["controls"]:
        path = WORK / (run["name"] + ".safetensors")
        assert sha(path) == run["sha"]
        name = run["name"].split("-")[1]
        controls[name] = neural(load_file(path))
        controls[name].arm = name
    controls["SK3"] = Ranker(controls["joint"], reduced, frozen.head)
    results["masked"] = compare(masked, x, y, reduced, controls, v)
    results["checks"] = gate(results)
    print(results["checks"])
    write("results.json", results)


if __name__ == "__main__":
    main()
