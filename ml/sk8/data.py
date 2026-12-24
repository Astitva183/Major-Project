"""Grouped occupation folds with a global concept mask and fold-only vocabulary."""

import json
import random
from collections import Counter, defaultdict
from hashlib import sha256
from zipfile import ZipFile

import torch
from safetensors.torch import load_file, save
from torch.nn.functional import normalize

from backend.app.services.context_graph import graph
from ml.joint.translation import private_write
from ml.sk2.source import ROOT, sha
from ml.sk5.prepare import fit, write
from ml.sk7.data import eligible, label_key, source

DOC = ROOT / "docs/skill_model/sk8"
WORK = ROOT / "private/cc-sk8-typed"
FOLDS = range(3)


def hidden(key):
    return key.startswith("DWA:") and int(sha256(key.encode()).hexdigest(), 16) % 3 == 0


def frame():
    facts, nodes, titles, parts = source()
    codes = sorted(set(titles) - set(parts["outside"]))
    random.Random(8100).shuffle(codes)
    assert len(codes) == 920
    masks = {j: sorted(k for k in facts[j] if hidden(k)) for j in codes}
    for j in codes:
        for u, (r, v, *_) in list(facts[j].items()):
            if hidden(u) or (r in (2, 3, 4) and v < 0.6):
                del facts[j][u]
    # The original graph stores OI alongside other scales. Check the raw OI values.
    with ZipFile(ROOT / "data/raw/db_31_0_text.zip") as archive:
        for family in ["Career Interest Types", "Specific Interest Areas"]:
            name = family + ".txt"
            lines = archive.read("db_31_0_text/" + name).decode("utf-8-sig").splitlines()
            col = lines[0].split("\t").index("Data Value")
            for j in codes:
                for u, (_r, _v, f, row) in list(facts[j].items()):
                    if f == name and float(lines[row - 1].split("\t")[col]) < 4:
                        del facts[j][u]
    return codes, facts, nodes, titles, masks


def catalogue_audit(codes, facts):
    outside = set(facts) - set(codes)
    empty = {j for j in outside if not facts[j]}
    counts = {}
    with ZipFile(ROOT / "data/raw/db_31_0_text.zip") as archive:
        for name in archive.namelist():
            if not name.endswith(".txt"):
                continue
            lines = archive.read(name).decode("utf-8-sig").splitlines()
            if not lines[0].startswith("O*NET-SOC Code"):
                continue
            counter = Counter(line.split("\t")[0] for line in lines[1:])
            counts[name.split("/")[-1]] = [
                len(empty & counter.keys()),
                sum(counter[j] for j in empty),
            ]
    return dict(empty=len(empty), other=sorted(outside - empty), source_counts=counts)


def fold(frame, i):
    codes, facts, nodes, titles, masks = frame
    test = codes[i::3]
    train = sorted(set(codes) - set(test))
    freq = Counter(k for j in train for k in facts[j])

    def identity(k):
        return k.startswith(("Knowledge:", "DWA:")), label_key(nodes[k]["name"])

    labels = Counter(identity(k) for k in freq)
    vocab = sorted(k for k in freq if len(nodes[k]["name"]) <= 120 and labels[identity(k)] == 1)
    ids = {k: t for t, k in enumerate(vocab)}
    rows = {
        j: sorted([r, ids[k], v, f, n] for k, (r, v, f, n) in facts[j].items() if k in ids)
        for j in codes
    }
    n = len(train)
    edges = []
    known = torch.zeros(n, n + len(ids), dtype=torch.bool)
    for j, code in enumerate(train):
        for r, t, *_ in rows[code]:
            known[j, n + t] = True
            if freq[vocab[t]] < n:
                edges.append([j, r, n + t])
    assert all(not hidden(k) for k in ids)
    universal = [t for k, t in ids.items() if freq[k] == n]
    edges = torch.tensor(edges)
    assert not known[:, edges[:, 2].unique()].all(0).any()
    assert known[:, n:].any(0).all()
    related = {j: set() for j in train}
    for j in train:
        for item in graph()["rows"][j]:
            code = item["key"].removeprefix("Occupation:")
            if code in related:
                related[j].add(code)
                related[code].add(j)
    d = dict(
        train=train,
        test=test,
        keys=vocab,
        nodes=[nodes[k] for k in vocab],
        titles=titles,
        rows=rows,
        related={j: sorted(v) for j, v in related.items()},
    )
    return d, edges, known, universal


def queries(d, i):
    rng = random.Random(8110 + i)
    pool = set()
    groups = defaultdict(list)

    def draw(items, n, force=None):
        for _ in range(40):
            left = dict(items)
            choices = []
            if force:
                term = rng.choice(force)
                choices.append(term)
                del left[term]
            while len(choices) < n and left:
                t = rng.choices(list(left), weights=list(left.values()))[0]
                choices.append(t)
                del left[t]
            key = tuple(sorted(choices))
            if key not in pool:
                pool.add(key)
                return choices

    def channel(j, r):
        return [t for k, t, *_ in d["rows"][j] if k == r]

    for part in ["train", "test"]:
        for j in d[part]:
            items = {t: v if r != 5 else 1 for r, t, v, *_ in d["rows"][j] if r in (2, 3, 5)}
            k, a = channel(j, 6), channel(j, 7)
            if not eligible(d["rows"][j]) or len(items) < 3 or not k or not a:
                continue
            x = draw(items, 3)
            if not x:
                continue
            query = [j, x, rng.choice(k), rng.choice(a)]
            if part == "test":
                groups["cold"].append(query)
                continue
            start = len(groups["train"])
            for n in [1, 4, 5, 7]:
                software = channel(j, 5)
                s = draw(items, n, software if n == 5 else None)
                if not s:
                    continue
                domain = rng.choice(k) if n in (4, 7) else -1
                activity = rng.choice(a) if n == 5 else -1
                if n == 7:
                    other = rng.choice([o for o in d["train"] if o[:2] != j[:2] and channel(o, 7)])
                    activity = rng.choice(channel(other, 7))
                groups["train"].append([j, s, domain, activity])
            if len(groups["train"]) > start:
                groups["seen"].append(query)
    return dict(groups)


def path(i, name):
    return WORK / f"{i}-{name}"


def read(i, name):
    p = path(i, name)
    assert sha(p) == json.loads((DOC / "typed-split.json").read_bytes())["folds"][i]["hashes"][name]
    return load_file(p) if name.endswith("safetensors") else json.loads(p.read_bytes())


def main():
    torch.set_num_threads(1)
    raw = frame()
    report = dict(protocol=sha(DOC / "protocol.md"), catalogue=catalogue_audit(*raw[:2]), folds=[])
    WORK.mkdir(mode=0o700)
    for i in FOLDS:
        d, edges, known, universal = fold(raw, i)
        q = queries(d, i)
        print(
            i,
            len(d["keys"]),
            edges.shape,
            len(universal),
            {k: len(v) for k, v in q.items()},
            flush=True,
        )
        artifacts = dict(data=d, **q)
        for k, v in artifacts.items():
            private_write(path(i, k), json.dumps(v).encode())
        fitted, history = fit(edges, known, 32)
        e = fitted["e"][len(known) :].clone()
        if universal:
            e[universal] = normalize(fitted["e"][: len(known)].mean(0), dim=0)
        private_write(path(i, "emb.safetensors"), save(dict(concepts=e, relation=fitted["r"])))
        report["folds"].append(
            dict(
                fit=len(d["train"]),
                held=len(d["test"]),
                supported=sum(eligible(d["rows"][j]) for j in d["test"]),
                vocab=len(e),
                universal=[d["nodes"][t]["name"] for t in universal],
                history=history,
                queries={k: len(v) for k, v in q.items()},
                sizes=dict(Counter(len(r[1]) for r in q["train"])),
                hashes={k: sha(path(i, k)) for k in [*artifacts, "emb.safetensors"]},
            )
        )
    write(DOC / "typed-split.json", report)


if __name__ == "__main__":
    main()
