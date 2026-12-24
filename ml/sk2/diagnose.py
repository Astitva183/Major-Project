"""Starting inventory and development-only probes."""

import json
import subprocess
from collections import Counter

import numpy as np
import torch
from safetensors.torch import load_file
from torch.nn.functional import normalize

from ml.sk2.source import DOC, OLD, ROOT, original_queries, sha, source
from ml.skills.model import restore
from ml.skills.study import ranks


def stats(matrix):
    x = matrix.double()
    z = normalize(x)
    p = torch.linalg.svdvals(x - x.mean(0)).square()
    p = p / p.sum()
    return dict(
        mean_cosine=float((z.sum(0).square().sum() - len(z)) / (len(z) * (len(z) - 1))),
        effective_rank=float((-(p * p.clamp_min(1e-30).log()).sum()).exp()),
        norm=x.norm(dim=1).mean().item(),
    )


def summary(values):
    return np.percentile(values, [0, 25, 50, 75, 100]).tolist()


@torch.no_grad()
def run():
    torch.set_num_threads(1)
    d = source()
    q = original_queries()
    lock = json.loads((DOC.parent / "lock.json").read_bytes())
    files = {
        p.name: sha(p)
        for p in sorted(OLD.iterdir())
        if p.suffix == ".safetensors" or p.name == "mapping.json"
    }
    assert all(files[r["file"]] == r["sha256"] for r in lock["runs"])
    return_data = dict(
        base=subprocess.check_output(["git", "rev-parse", "6f488a7"], cwd=ROOT, text=True).strip(),
        files=files,
        records={p.name: sha(p) for p in DOC.parent.glob("*.json")},
    )
    m = restore(load_file(OLD / lock["selected"]))
    jobs = len(d["codes"])
    deg = torch.bincount(torch.tensor([e[0] for e in d["train"]]))
    edges = {(j, i) for j, _, i, *_ in d["train"]}
    trained = Counter(j for j, _ in q["train"])
    return_data.update(
        degree=summary(deg),
        query_counts=Counter(trained[j] for j in range(jobs)),
        factors=summary(m.factor.norm(dim=1)),
        geometry={
            k: stats(x)
            for k, x in dict(
                skipgram=load_file(OLD / "initial.safetensors")["initial"][:jobs],
                transe=m.entity[:jobs],
                means=m.means[:, :, :32].sum(1) / m.present.sum(1, keepdim=True),
                reverse=m.means[:, :, 32:].sum(1) / m.present.sum(1, keepdim=True),
            ).items()
        },
    )
    for split in ["train", "validation"]:
        rows = q[split]
        info = {}
        for length in [6] if split == "train" else [1, 3, 6]:
            rng = np.random.default_rng(712)
            sample = []
            for _j, ids in rows:
                required = [i for i in ids if d["nodes"][i]["kind"] in ("Software", "Skill")]
                first = int(rng.choice(required))
                sample.append(
                    [
                        first,
                        *rng.choice([i for i in ids if i != first], size=length - 1, replace=False),
                    ]
                )
            y = torch.tensor([j for j, _ in rows])
            x = torch.tensor(sample)
            s = m(x)
            freq = torch.bincount(s.argmax(1), minlength=jobs)
            rr = 1 / ranks(s, y)
            info[length] = dict(
                mrr=rr.mean().item(),
                predicted_distinct=int((freq > 0).sum()),
                most_common_count=int(freq.max()),
                degree_correlation=np.corrcoef(freq, deg)[0, 1],
                target_mean_degree=float(deg[y].float().mean()),
                predicted_mean_degree=float(deg[s.argmax(1)].float().mean()),
                visible=sum(
                    (j, i) in edges for j, ids in zip(y.tolist(), sample, strict=True) for i in ids
                )
                / (length * len(y)),
            )
            if split == "validation" and length == 6:
                trace = {}
                m(x, trace)
                for name in ["graph_score", "gmf_score"]:
                    z = trace[name]
                    info[length][name] = dict(
                        sd=z.std(1).mean().item(),
                        mrr=float((1 / ranks(z, y)).mean()),
                        top_agreement=float((z.argmax(1) == s.argmax(1)).float().mean()),
                    )
                info[length]["aggregate"] = stats(trace["aggregate"].mean(0))
                info[length]["by_soc"] = {
                    code: [len(selected), rr[selected].mean().item()]
                    for code in sorted({c[:2] for c in d["codes"]})
                    if (selected := [k for k, j in enumerate(y) if d["codes"][j][:2] == code])
                }
        return_data[split] = info
    print(json.dumps(return_data, indent=2))


if __name__ == "__main__":
    run()
