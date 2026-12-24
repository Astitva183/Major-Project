"""Inspect the released SK4 computation on one public fictional example. No fitting."""

import json
import re
from zipfile import ZipFile

import torch
from safetensors.torch import load_file

from backend.app.schemas.profiles import StudentProfile
from backend.app.services.context_graph import DOC, GEN, graph, unique, zone_reference
from backend.app.services.context_rank import adjustment, coefficient
from backend.app.services.ranking.inspection import decompose
from backend.app.services.ranking.skills import bundle, features
from ml.sk2.source import OLD, ROOT, sha, source
from ml.sk3.data import public
from ml.sk3.fit import historical
from ml.skills.data import REL, CatalogueRepository, GraphIndex, get_settings, graph_from_snapshot
from ml.skills.model import projection


def verify_sources(model, d):
    data = source()
    assert all(data[k] == v for k, v in d.items())
    assert all(
        torch.equal(v, model.neural.state_dict()[k])
        for k, v in historical("joint").state_dict().items()
    )
    snap = CatalogueRepository(get_settings().catalogue_path).snapshot()
    index = GraphIndex.build(graph_from_snapshot(snap))
    by_code = {code: j for j, code in enumerate(d["codes"])}
    available = set()
    for i, node in enumerate(d["nodes"]):
        for edge in index.incoming[node["uid"]]:
            code = index.nodes[edge["source_uid"]]["occupation_id"]
            if code in by_code:
                props = edge["properties"]
                available.add(
                    (
                        by_code[code],
                        REL.index(edge["type"]),
                        i,
                        props["source_file"],
                        props["source_row"],
                    )
                )
    assert all(tuple(row) in available for row in data["train"])
    obs = public(d)
    assert int(model.evidence.visible.sum()) == len(obs)
    assert all(
        model.evidence.visible[i, j] and abs(model.evidence.im[i, j].item() - v) < 1e-6
        for (j, i), v in obs.items()
    )
    jobs = len(d["codes"])
    names = [n["name"] for n in d["nodes"]]
    docs = [[] for _ in range(jobs)]
    triples = []
    for j, r, i, *_ in data["train"]:
        docs[j].append(names[i])
        triples.append([j, r, i + jobs])
    edge = torch.tensor(triples)
    means, present = projection(model.neural.entity, edge, jobs)
    assert torch.equal(means, model.neural.means) and torch.equal(present, model.neural.present)
    tokens = [re.findall(r"[^\W_]+", s.casefold()) for s in [" ".join(row) for row in docs] + names]
    stats = json.loads((DOC.parent / "lock.json").read_bytes())["skipgram"]
    assert len({w for row in tokens for w in row}) == stats["vocabulary"]
    assert sum(map(len, tokens)) == stats["tokens"]
    assert sum(2 * (max(len(t) - 1, 0) + max(len(t) - 2, 0)) for t in tokens) == stats["pairs"]
    init = load_file(OLD / "initial.safetensors")["initial"]
    assert init.shape == model.neural.entity.shape
    torch.testing.assert_close(init.norm(dim=1), torch.ones(len(init)))
    archive = ROOT / "data/raw/db_31_0_text.zip"
    assert sha(archive) == json.loads((DOC / "graph.json").read_bytes())["archive"]
    with ZipFile(archive) as z:
        zones = z.read("db_31_0_text/Job Zone Reference.txt").decode().splitlines()
    g = graph()
    count = 0
    for code in g["rows"]:
        for r, n in unique(g, code):
            if n["kind"] == "JobZone":
                zone = zone_reference(r, n)
                assert [zone[k] for k in ("name", "experience", "education", "training")] == zones[
                    zone["row"] - 1
                ].split("\t")[1:5]
                count += 1
    assert count == 923
    return data, init, count


def run(audit=False):
    torch.set_num_threads(1)
    fixture = json.loads((DOC / "workflow.json").read_bytes())
    profile = StudentProfile.model_validate(fixture["fictional"])
    model, d, digest = bundle(GEN)
    ids, excluded = features(profile, d["nodes"])
    assert not excluded
    x = torch.tensor([list(ids)])
    points = coefficient() * adjustment([(c.role, c.key) for c in profile.contexts], d["codes"])
    trace = {}
    scores = model(x, trace)[0] + points
    assert len(scores) == 920 and scores.isfinite().all()
    ordered = scores.argsort(stable=True, descending=True)
    with torch.no_grad():
        plain = model(x)[0] + points
        assert torch.equal(plain, scores)
        assert torch.equal(ordered, plain.argsort(stable=True, descending=True))
        rows = [
            decompose(model, trace, d["nodes"], ids, code, i, points[i].item(), scores[i].item())
            for i, code in enumerate(d["codes"])
        ]
        for key, part in (("gcn", 0), ("gmf", 1)):
            w = model.neural.head.weight.chunk(2, 1)[part]
            torch.testing.assert_close(
                trace[key] @ w.T,
                trace["graph_score" if part == 0 else "gmf_score"].unsqueeze(-1),
                rtol=1e-5,
                atol=2e-5,
            )
    j = int(ordered[0])
    best = rows[j]
    assert (
        best.occupation_id == fixture["top"]["occupation"]["occupation_id"]
        and best.score == fixture["top"]["score"]
    )
    gradients = torch.autograd.grad(
        scores[j],
        (
            model.neural.head.weight,
            model.neural.factor,
            model.neural.forward_map.weight,
            model.neural.project.weight,
            model.neural.relation,
        ),
    )
    # Analytic derivative of the selected z-score with respect to every logit.
    raw = trace["neural"]
    centered = (raw - raw.mean(1, True)) / raw.std(1, correction=0, keepdim=True)
    derivative = -(1 + centered[0, j] * centered[0]) / len(rows)
    derivative[j] += 1
    derivative = derivative / raw.std(correction=0)
    both = torch.cat([trace["gcn"][0], trace["gmf"][0]], 1)
    torch.testing.assert_close(derivative @ both, gradients[0][0], atol=1e-5, rtol=1e-5)
    norms = [t.norm().item() for t in (*gradients[0].chunk(2, 1), *gradients[1:])]
    assert all(v > 0 for v in norms)
    result = dict(
        checkpoint=digest,
        raw_derivative=derivative[j].item(),
        encoded=[d["nodes"][i]["name"] for i in ids],
        top=best.model_dump(),
        max_error=max(abs(r.reconstructed - r.score) for r in rows),
        gradient_norms=dict(
            zip(
                ["graph_head", "gmf_head", "factor", "forward", "student", "relation"],
                norms,
                strict=True,
            )
        ),
    )
    if audit:
        data, init, count = verify_sources(model, d)
        sample = next(row for row in data["train"] if row[0] == j and row[2] in ids)
        _, r, i, file, line = sample
        tail = i + len(rows)
        result.update(
            zones=count,
            initial_sha=sha(OLD / "initial.safetensors"),
            triple=[j, r, tail],
            concept=d["nodes"][i]["name"],
            source=[file, line],
            initial_root=init[j, :4].tolist(),
            trained_root=model.neural.entity[j, :4].tolist(),
            trained_tail=model.neural.entity[tail, :4].tolist(),
        )
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--audit", action="store_true", help="Also verify private training lineage and raw archive"
    )
    print(json.dumps(run(parser.parse_args().audit), indent=2))
