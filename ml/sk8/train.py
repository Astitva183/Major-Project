"""Fixed-horizon graded and source objectives. No outer queries here."""

from time import perf_counter

import torch
from safetensors.torch import load_file, save
from torch.nn.functional import cross_entropy, normalize

from backend.app.services.embeddings import encode, local_encoder
from ml.joint.translation import private_write
from ml.sk2.source import sha
from ml.sk5.prepare import write
from ml.sk7.model import Joint, batch, panel
from ml.sk8.data import DOC, FOLDS, path, read
from ml.sk8.model import Graded, objective, proxy

PRIMARY = ["sk8", "sk7", "GCN"]
ARMS = PRIMARY + [
    "gcn",
    "gmf",
    "free",
    "shuffle",
    "list",
    "pair",
    "contrast",
    "uniform",
    "original",
]


def mine(d, p, x, c, y, i):
    grades, low, score = proxy(x, c, p)
    names = [v["name"] for v in d["nodes"]]
    vectors = torch.tensor(encode(local_encoder(), names))
    semantic = normalize(p.evidence.visible.T.float() @ vectors)
    skills = normalize((p.evidence.visible & (p.evidence.kind < 2)[:, None]).T.float())
    codes = p.codes
    related = torch.tensor([[o in d["related"][j] or j == o for o in codes] for j in codes])
    same = torch.tensor([[o[:2] == j[:2] for o in codes] for j in codes])
    eligible = low & ~related[y] & (grades == 0)
    assert not (low & (grades > 0)).any()
    gen = torch.Generator().manual_seed(8100 + i)
    random = torch.rand(low.shape, generator=gen)

    def select(priority, valid, n):
        ids = priority.masked_fill(~valid, -torch.inf).topk(n, 1).indices
        return torch.zeros_like(valid).scatter_(1, ids, True) & valid

    mixed = torch.zeros_like(low)
    counts = {}
    for key, order, valid in [
        ("family", random, same[y]),
        ("semantic", (semantic @ semantic.T)[y], eligible),
        ("graph", (skills @ skills.T)[y], eligible),
        ("random", random, eligible),
    ]:
        take = select(order, valid & eligible & ~mixed, 4)
        mixed |= take
        counts[key] = int(take.sum())
    uniform = select(random, eligible, 16)
    keep = (grades > 0).any(1) & mixed.any(1)
    assert not ((mixed | uniform) & (~low | related[y] | (grades > 0))).any()
    positives = grades > 0
    alt = positives.clone()
    alt.scatter_(1, y[:, None], False)
    audit = dict(
        queries=len(y),
        usable=int(keep.sum()),
        grades=grades.flatten().bincount().tolist(),
        alternatives=int(alt.any(1).sum()),
        mean_alternatives=alt.float().sum(1).mean().item(),
        origin_positive=int(positives.gather(1, y[:, None]).sum()),
        counts=counts,
        sampled=int(mixed[keep].sum()),
        uniform=int(uniform[keep].sum()),
        max_negative=score[mixed | uniform].max().item(),
        positive_min=score[positives].min().item(),
        degree_positive_corr=torch.corrcoef(
            torch.stack([skills_count(p), positives.float().sum(0)])
        )[0, 1].item(),
    )
    return (x[keep], c[keep], y[keep], grades[keep], mixed[keep], uniform[keep]), audit


def skills_count(p):
    return p.evidence.visible.float().sum(0)


def make(arm, emb, seed):
    torch.manual_seed(seed)
    return Joint("C", emb) if arm == "sk7" else Graded(arm, emb)


def restore(i, row, emb):
    f = path(i, row["file"])
    assert sha(f) == row["sha"]
    model = make(row["arm"], emb, row["seed"])
    model.load_state_dict(load_file(f))
    return model.eval()


def fit(i, arm, seed, emb, p, inputs):
    model = make(arm, emb, seed)
    opt = torch.optim.AdamW(model.parameters(), lr=0.005, weight_decay=0.01)
    rng = torch.Generator().manual_seed(seed)
    x, c, y, grades, mixed, uniform = inputs
    neg = uniform if arm == "uniform" else mixed
    history = []
    start = perf_counter()
    for epoch in range(8):
        total = 0
        for b in torch.randperm(len(y), generator=rng).split(128):
            if arm == "sk7":
                loss = cross_entropy(model(x[b], c[b], p), y[b])
            else:
                scores = model(x[b], c[b], p, mask=(grades[b] > 0) | neg[b])
                loss = objective(scores, grades[b], neg[b], arm)
            opt.zero_grad()
            loss.backward()
            if epoch == 0 and not total:
                grad = {
                    k: v.grad.norm().item()
                    for k, v in model.named_parameters()
                    if v.grad is not None
                }
                grad["branches"] = model.head.grad.norm(dim=1).tolist()
                if arm == "sk8":
                    assert all(grad["branches"]) and all(
                        grad[k] > 0
                        for k in [
                            "skill.weight",
                            "context.weight",
                            "query.weight",
                            "message.weight",
                            "root.weight",
                            "factor.weight",
                        ]
                    )
            opt.step()
            total += loss.item() * len(b)
        history.append(total / len(y))
    elapsed = perf_counter() - start
    name = f"{arm.lower() if arm != 'GCN' else 'graph-evidence'}-{seed}.safetensors"
    file = path(i, name)
    state = model.state_dict()
    if file.exists():
        old = load_file(file)
        assert all(torch.equal(v, old[k]) for k, v in state.items())
    else:
        private_write(file, save(state))
    record = dict(
        arm=arm,
        seed=seed,
        file=name,
        sha=sha(file),
        bytes=file.stat().st_size,
        params=sum(v.numel() for v in model.parameters() if v.requires_grad),
        seconds=elapsed,
        history=history,
        grad=grad,
    )
    with torch.no_grad():
        s = model(x[:4], c[:4], p)
        assert torch.isfinite(s).all() and torch.equal(s, restore(i, record, emb)(x[:4], c[:4], p))
    print(i, arm, seed, round(elapsed, 2), history[-1], flush=True)
    return record


def main():
    torch.set_num_threads(1)
    assert not (DOC / "typed-lock.json").exists()
    folds = []
    for i in FOLDS:
        d, emb, rows = read(i, "data"), read(i, "emb.safetensors"), read(i, "train")
        jobs = sorted({r[0] for r in rows})
        assert set(jobs) <= set(d["train"]) and not set(jobs) & set(d["test"])
        p = panel(d, emb, jobs, seed=8101)
        samples, audit = mine(d, p, *batch(rows, p), i)
        print(i, audit, flush=True)
        runs = [
            fit(i, arm, seed, emb, p, samples)
            for arm in ARMS
            for seed in ([8101, 8102, 8103] if arm in PRIMARY else [8101])
        ]
        folds.append(dict(audit=audit, runs=runs))
    write(
        DOC / "typed-lock.json",
        dict(split=sha(DOC / "typed-split.json"), selected="sk8", epoch=8, folds=folds),
    )


if __name__ == "__main__":
    main()
