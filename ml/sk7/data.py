"""Build public observations by UID. Partition before vocabulary, masking and fitting."""

import json
import random
from collections import Counter, defaultdict

import torch
from safetensors.torch import save

from backend.app.services.context_rank import graph, strengths
from ml.joint.translation import private_write
from ml.sk2.source import sha
from ml.sk5.prepare import fit, write
from ml.skills.data import (
    REL,
    ROOT,
    CatalogueRepository,
    get_settings,
    graph_from_snapshot,
    label_key,
)
from ml.skills.data import WORK as FIRST

DOC = ROOT / "docs/skill_model/sk7"
WORK = ROOT / "private/cc-sk7"


def source():
    old = json.loads((FIRST / "mapping.json").read_bytes())
    snap = CatalogueRepository(get_settings().catalogue_path).snapshot()
    assert snap.generation == old["generation"]
    g = graph_from_snapshot(snap)
    jobs = {n["uid"]: n["occupation_id"] for n in g.nodes if n["kind"] == "Occupation"}
    titles = {n["occupation_id"]: n["title"] for n in g.nodes if n["kind"] == "Occupation"}
    nodes = {n["uid"]: n for n in g.nodes if n["kind"] != "Occupation"}
    facts = {k: {} for k in titles}
    for e in g.relationships:
        r = REL.index(e["type"])
        p = e["properties"]
        if (
            p.get("scale_id") not in ("IM", "OI", None)
            or p.get("recommend_suppress")
            or p.get("not_relevant")
        ):
            continue
        uid = e["target_uid"]
        row = facts[jobs[e["source_uid"]]]
        value = p["value"] / 5 if p.get("scale_id") == "IM" else 0.0
        row.setdefault(uid, [r, value, p["source_file"], p["source_row"]])
    for key, col in strengths().items():
        nodes[key] = graph()["nodes"][key]
        for code, (v, p) in col.items():
            if v > 0:
                facts[code][key] = [
                    6 + int(key.startswith("DWA:")),
                    v,
                    p["source_file"],
                    p["source_row"],
                ]
    codes = sorted(old["codes"])
    assert len(codes) == 920 and len(facts) == 1016
    random.Random(7100).shuffle(codes)
    return (
        facts,
        nodes,
        titles,
        dict(
            seen=codes[:552],
            visible=codes[552:690],
            dev=codes[690:782],
            strict=codes[782:],
            outside=sorted(set(facts) - set(codes)),
        ),
    )


def eligible(edges):
    kinds = {v[0] for v in edges}
    return len(edges) >= 12 and len(kinds) >= 2 and bool(kinds & {2, 3, 5, 6, 7})


def build():
    facts, nodes, titles, parts = source()
    train = parts["seen"] + parts["visible"]
    df = Counter(u for j in train for u in facts[j])
    counts = Counter(label_key(nodes[u]["name"]) for u in df)
    vocab = sorted(
        u
        for u, n in df.items()
        if n < len(train)
        and len(nodes[u]["name"]) <= 120
        and counts[label_key(nodes[u]["name"])] == 1
    )
    index = {u: i for i, u in enumerate(vocab)}
    rows = {}
    hidden = {}
    coverage = {}
    rng = random.Random(7100)
    for name, jobs in parts.items():
        by_soc = defaultdict(Counter)
        missing = Counter()
        for j in jobs:
            values = {u: v for u, v in facts[j].items() if u in index}
            missing.update(u for u in facts[j] if u not in index)
            acts = [u for u, v in values.items() if v[0] == 7]
            valid = [u for u in acts if df[u] >= 3]
            if len(acts) >= 2 and valid:
                u = rng.choice(sorted(valid))
                hidden[j] = index[u]
                if name in ("seen", "visible"):
                    df[u] -= 1
                del values[u]
            edges = sorted([r, index[u], v, file, line] for u, (r, v, file, line) in values.items())
            rows[j] = edges
            status = "supported" if eligible(edges) else "partial" if edges else "none"
            by_soc[j[:2]][status] += 1
            if status == "supported" and len(values) + int(j in hidden) < len(facts[j]):
                by_soc[j[:2]]["supportedWithOmissions"] += 1
        coverage[name] = dict(
            total=len(jobs),
            counts=dict(sum(by_soc.values(), Counter())),
            soc=by_soc,
            missingTypes=len(missing),
            missingLinks=sum(missing.values()),
            novel=sum(u not in df for u in missing),
        )
    known = torch.zeros(len(train), len(train) + len(vocab), dtype=torch.bool)
    triples = []
    for j, code in enumerate(train):
        for u in facts[code]:
            if u in index:
                known[j, len(train) + index[u]] = True
        for r, i, *_ in rows[code]:
            triples.append([j, r, len(train) + i])
    assert len(set(t for _, _, t in triples)) == len(vocab)
    assert not known.all(0).any()
    data = dict(
        parts=parts,
        titles=titles,
        rows=rows,
        hidden=hidden,
        keys=vocab,
        nodes=[nodes[u] for u in vocab],
        coverage=coverage,
        ubiquitous=sum(n == len(train) for n in df.values()),
    )
    return data, torch.tensor(triples), known


def queries(data):
    rng = random.Random(7100)
    used = set()
    result = {"train": []}

    def draw(pool, n):
        for _ in range(100):
            x = rng.sample(pool, min(n, len(pool)))
            key = tuple(sorted(x))
            if key not in used:
                used.add(key)
                return x

    for name in ["seen", "dev", "visible", "strict"]:
        result[name] = []
        for j in data["parts"][name]:
            edges = data["rows"][j]
            skills = [i for r, i, *_ in edges if r in (2, 3, 5)]
            k = [i for r, i, *_ in edges if r == 6]
            a = [i for r, i, *_ in edges if r == 7]
            if not eligible(edges) or len(skills) < 3 or not k or not a:
                continue
            x = draw(skills, 3)
            if not x:
                continue
            if name == "seen":
                start = len(result["train"])
                for n in (2, 4, 5, 6):
                    s = draw(skills, n)
                    if s:
                        result["train"].append(
                            [
                                j,
                                s,
                                rng.choice(k) if rng.random() >= 0.3 else -1,
                                rng.choice(a) if rng.random() >= 0.3 else -1,
                            ]
                        )
                if len(result["train"]) == start:
                    continue
            result[name].append([j, x, rng.choice(k), rng.choice(a)])
    return result


def artifact(name):
    meta = json.loads((DOC / "split.json").read_bytes())
    assert meta["protocol"] == sha(DOC / "protocol.md")
    path = WORK / name
    assert sha(path) == meta["files"][name]
    return path


def read(name):
    return json.loads(artifact(name + ".json").read_bytes())


def main():
    torch.set_num_threads(1)
    data, edges, known = build()
    q = queries(data)
    stats = {k: [len(v), len({x[0] for x in v})] for k, v in q.items()}
    print(stats, len(data["keys"]), edges.shape, flush=True)
    WORK.mkdir(mode=0o700)
    for k, v in dict(q, data=data).items():
        private_write(WORK / (k + ".json"), json.dumps(v).encode())
    emb, history = fit(edges, known, 32)
    private_write(
        WORK / "fit.safetensors",
        save(
            dict(
                concepts=emb["e"][len(known) :].contiguous(),
                roots=emb["e"][: len(known)].contiguous(),
                relation=emb["r"],
            )
        ),
    )
    write(
        DOC / "split.json",
        dict(
            protocol=sha(DOC / "protocol.md"),
            coverage=data["coverage"],
            ubiquitous=data["ubiquitous"],
            vocab=len(data["keys"]),
            relations=edges[:, 1].bincount().tolist(),
            masked={k: sum(j in data["hidden"] for j in v) for k, v in data["parts"].items()},
            queries=stats,
            history=history,
            files={p.name: sha(p) for p in sorted(WORK.iterdir())},
        ),
    )


if __name__ == "__main__":
    main()
