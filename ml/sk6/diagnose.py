"""Audit SK5 using only its training and development records."""

import json

import torch
from safetensors.torch import load_file
from torch.nn.functional import cross_entropy

from ml.sk3.model import standardize
from ml.sk4.study import load
from ml.sk5.model import batch
from ml.sk5.prepare import DOC as OLD
from ml.sk5.prepare import J, write
from ml.sk5.train import checked, inputs, restore
from ml.sk6.data import DOC
from ml.skills.study import ranks


def summary(x):
    x = x.float()
    return [
        x.mean().item(),
        x.std(correction=0).item(),
        *x.quantile(torch.tensor([0.1, 0.5, 0.9])).tolist(),
    ]


def corr(x, y):
    return torch.corrcoef(torch.stack([x.float(), y.float()]))[0, 1].item()


def main():
    ref, _ = load()
    lock = json.loads((OLD / "lock.json").read_bytes())
    m = restore(ref, lock["runs"][lock["selected"]])
    train = inputs("train")["full"]
    x, c, y = batch(train)
    count = y.bincount(minlength=J)
    degree = load_file(checked("graph.safetensors"))["edges"][:, 0].bincount(minlength=J)
    norm = m.factor.detach().norm(dim=1)
    moved = (m.factor.detach() - m.roots).norm(dim=1)
    m.zero_grad()
    mass = torch.zeros(J)
    for ix in torch.arange(len(y)).split(128):
        s = m(x[ix], c[ix])
        mass += s.detach().softmax(1).sum(0)
        (cross_entropy(s, y[ix], reduction="sum") / len(y)).backward()
    grad = m.factor.grad.norm(dim=1)
    out = dict(
        positive_counts=count.bincount().tolist(),
        norm_count=corr(norm, count),
        norm_degree=corr(norm, degree),
        degree_count=corr(degree, count),
    )
    with torch.no_grad():
        x, c, y = batch(inputs("dev")["full"])
        tr = {}
        scores = m(x, c, tr)
        for label, mask in [("positive", count > 0), ("zero", count == 0)]:
            out[label] = {
                k: summary(v[mask])
                for k, v in dict(
                    norm=norm,
                    moved=moved,
                    degree=degree,
                    gradient=grad,
                    score_gradient=(mass - count) / len(train),
                    mean_dev_score=scores.mean(0),
                    mean_dev_mf=tr["mf"].mean(0),
                    mean_dev_neural=tr["neural"].mean(0),
                ).items()
            }
        for label, z in [
            ("in_sample", list({row[0]: row for row in train}.values())),
            ("development", inputs("dev")["full"]),
        ]:
            all_rr = []
            for i in range(0, len(z), 64):
                x, c, y = batch(z[i : i + 64])
                t = {}
                s = m(x, c, t)
                all_rr.append(
                    torch.stack(
                        [
                            1 / ranks(a, y).double()
                            for a in [s, standardize(t["graph"]) + t["evidence"], t["mf"]]
                        ],
                        1,
                    )
                )
            rr = torch.cat(all_rr)
            jobs = torch.tensor([r[0] for r in z])
            out[label] = dict(
                n=len(z),
                mrr=rr.mean(0).tolist(),
                degree_rr=corr(degree[jobs], rr[:, 0]),
                norm_rr=corr(norm[jobs], rr[:, 0]),
                degree_mf_rr=corr(degree[jobs], rr[:, 2]),
            )
    write(DOC / "diagnosis.json", out)


if __name__ == "__main__":
    main()
