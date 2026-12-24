"""Generate new occupational probes from the retained graph only."""

import json
import random
from collections import Counter
from itertools import combinations

import torch
from safetensors.torch import save

from ml.joint.translation import private_write
from ml.sk2.pretrain import development, encode
from ml.sk2.source import ROOT, sha
from ml.sk3.model import Evidence
from ml.skills.data import CatalogueRepository, GraphIndex, get_settings, graph_from_snapshot

DOC = ROOT / "docs/skill_model/sk3"
WORK = ROOT / "private/cc-sk3"


def public(d):
    snapshot = CatalogueRepository(get_settings().catalogue_path).snapshot()
    assert snapshot.generation == d["generation"]
    graph = GraphIndex.build(graph_from_snapshot(snapshot))
    jobs = {code: j for j, code in enumerate(d["codes"])}
    observations = {}
    for i, node in enumerate(d["nodes"]):
        assert graph.nodes[node["uid"]] == node
        for edge in graph.incoming[node["uid"]]:
            code = graph.nodes[edge["source_uid"]]["occupation_id"]
            if code in jobs:
                p = edge["properties"]
                value = 0.0
                if p.get("scale_id") == "IM" and not p.get("recommend_suppress"):
                    value = p["value"] / 5
                    assert 0 <= value <= 1 and node["kind"] != "Software"
                observations.setdefault((jobs[code], i), value)
    assert len(observations) == 68308
    return observations


def matrix(d, obs):
    kind = torch.tensor([{"Skill": 0, "Software": 1}.get(n["kind"], 2) for n in d["nodes"]])
    return Evidence(
        len(d["codes"]),
        kind,
        torch.tensor(list(obs)).T.contiguous(),
        torch.tensor(list(obs.values()), dtype=torch.float),
    )


def partition(d):
    rng = random.Random(3301)
    jobs = [[] for _ in d["codes"]]
    for j, _, i, *_ in d["train"]:
        jobs[j].append(i)
    order = list(range(len(jobs)))
    rng.shuffle(order)
    skills = {i for i, n in enumerate(d["nodes"]) if n["kind"] in ("Skill", "Software")}
    seen = set()
    pairs = set()
    freq = Counter(i for ids in jobs for i in ids)
    q = {name: [] for name in ["train", "validation", "final"]}
    for pos, j in enumerate(order):
        name = "train" if pos < 552 else "validation" if pos < 736 else "final"
        terms = [i for i in jobs[j] if i in skills]
        if len(terms) < 4 or len(jobs[j]) < 7:
            continue
        for _ in range(6 if name == "train" else 1):
            for _attempt in range(100):
                rng.shuffle(terms)
                omitted = terms[0]
                core = terms[1:5]
                pool = [i for i in jobs[j] if i not in core and i != omitted]
                ids = core + rng.sample(pool, 6 - len(core))
                subsets = set(combinations(sorted(ids), 5))
                if seen & subsets:
                    continue
                seen.update(subsets)
                masked = []
                if name != "train" and len(jobs[j]) >= 9:
                    options = [i for i in terms if i != omitted and freq[i] > 2]
                    if len(options) >= 3:
                        masked = rng.sample(options, 3)
                        pairs.update((j, i) for i in masked)
                        freq.subtract(masked)
                q[name].append([j, ids, omitted, masked])
                break
    reduced = [r for r in d["train"] if (r[0], r[2]) not in pairs]
    return q, reduced


def write(name, z):
    with (DOC / name).open("x") as f:
        f.write(json.dumps(z, indent=2) + "\n")


def main():
    torch.set_num_threads(1)
    d, _, _ = development()
    obs = public(d)
    q, rows = partition(d)
    stats = {}
    prior = set()
    edges = {(j, i) for j, _, i, *_ in rows}
    for k, items in q.items():
        jobs = {r[0] for r in items}
        assert not jobs & prior
        prior.update(jobs)
        stats[k] = dict(
            origins=len(jobs), profiles=len(items), masked=sum(bool(r[3]) for r in items)
        )
        for j, ids, out, masked in items:
            assert len(set([*ids, out])) == 7 and all((j, i) in obs for i in [*ids, out])
            assert all((j, i) not in edges for i in masked)
            if k == "train":
                assert all((j, i) in edges for i in ids)
    WORK.mkdir(parents=True, exist_ok=True)
    private_write(WORK / "final.json", json.dumps(q.pop("final")).encode())
    private_write(WORK / "dev.json", json.dumps(dict(**q, graph=rows)).encode())
    full = matrix(d, obs)
    private_write(WORK / "public.safetensors", save(full.state_dict()))
    d["train"] = rows
    jobs = len(d["codes"])
    triples = torch.tensor([[j, r, jobs + i] for j, r, i, *_ in rows])
    mask = torch.cat([torch.zeros(jobs, jobs, dtype=torch.bool), full.visible.T], 1)
    e, r, curves = encode(d, triples, mask, "sorted")
    private_write(WORK / "pre.safetensors", save(dict(entity=e, relation=r)))
    write(
        "audit.json",
        dict(
            counts=stats,
            reduced=len(rows),
            curves=curves,
            files={p.name: sha(p) for p in sorted(WORK.iterdir())},
        ),
    )


if __name__ == "__main__":
    main()
