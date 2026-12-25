"""Which question would tell the current careers apart best, and does the answer help?

A trained score defines a distribution over careers. A concept that about half of that
distribution lists is the most informative yes or no question, because its answer has the
highest entropy. No rule mentions a discipline, and nothing is assumed about the answer.
"""

import json
import random

import torch

from ml.representations import digest
from ml.sk10.train import ndcg, without
from ml.sk11.data import DOC, HAVE, KNOW, WANT, WORK, load, pad, partition, probes

KINDS = ("Skill", "Software", "DWA")
COMMON = 5  # A concept fewer careers list cannot be a useful question for most students.


def candidates(nodes, observed):
    kinds = torch.tensor([n["kind"] in KINDS for n in nodes])
    return kinds & (observed.sum(1) >= COMMON)


def questions(scores, observed, allowed, count):
    """Greedy joint entropy: each question splits what the earlier ones leave together."""
    belief = scores.softmax(0)
    groups = [belief]
    chosen = []
    open_ = allowed.clone()
    for _ in range(count):
        gain = torch.zeros(len(observed))
        for g in groups:
            yes = observed @ g
            no = (g.sum() - yes).clamp_min(0)
            gain -= torch.xlogy(yes, yes) + torch.xlogy(no, no)
        best = int(gain.masked_fill(~open_, -torch.inf).argmax())
        chosen.append(best)
        open_[best] = False
        groups = [part for g in groups for part in (g * observed[best], g * (1 - observed[best]))]
    return chosen


@torch.no_grad()
def main():
    from safetensors.torch import load_file

    from ml.sk11.model import restore
    from ml.sk11.report import interval

    torch.set_num_threads(4)
    lock = json.loads((DOC / "lock.json").read_bytes())
    blob = WORK / "model.safetensors"
    assert digest(blob.read_bytes()) == lock["checkpoint"]
    model = restore(load_file(blob))
    panel = load()
    observed = model.graph().observed
    allowed = candidates(panel.nodes, observed)
    origins = partition(len(panel.codes))["development"]
    (held, studied, wanted), y, label = probes(panel, origins, 777)["two"]
    before = model(held, studied, wanted)
    rng = random.Random(781)
    popular = (observed.sum(1) * allowed).topk(200).indices.tolist()
    methods = {
        "informative": lambda s, free: questions(s, observed, free, 3),
        "popular": lambda s, free: [i for i in popular if free[i]][:3],
        "random": lambda s, free: rng.sample(free.nonzero().flatten().tolist(), 3),
    }
    grades = panel.grades[label][y]
    base = ndcg(without(before, y), grades)
    result = {"queries": len(y), "before": base.mean().item()}
    gains = {}
    for name, choose in methods.items():
        rows = []
        yes = 0
        for k in range(len(y)):
            free = allowed.clone()
            free[held[k][held[k] >= 0]] = False
            # The simulated student says yes only to what their own occupation lists.
            told = [i for i in choose(before[k], free) if observed[i, y[k]] > 0]
            yes += len(told)
            have = [i for i in told if panel.nodes[i]["kind"] != "DWA"]
            want = [i for i in told if panel.nodes[i]["kind"] == "DWA"]
            rows.append(([*held[k][held[k] >= 0].tolist(), *have], want))
        student = pad([r[0] for r in rows], HAVE), pad([[]] * len(rows), KNOW)
        after = model(*student, pad([r[1] for r in rows], WANT))
        value = ndcg(without(after, y), grades)
        gains[name] = value - base
        result[name] = dict(ndcg=value.mean().item(), yes_per_student=yes / len(y))

    def by_origin(x):
        return torch.stack([x[y == j].mean() for j in origins if (y == j).any()]).double().numpy()

    result["informative_minus_popular"] = interval(
        by_origin(gains["informative"] - gains["popular"])
    )
    result["informative_minus_before"] = interval(by_origin(gains["informative"]))
    (DOC / "questions.json").write_text(
        json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
