"""Read-only fictional walkthrough. No participant dataset, fitting, provider or account access."""

from collections import Counter
from types import SimpleNamespace

import torch
from safetensors.torch import load
from torch.nn import functional as F

from backend.app.schemas.learned import LearnedRequest
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.embeddings import local_encoder, read_index
from backend.app.services.ranking.graph import _graph_index, graph_order
from backend.app.services.ranking.learned import learned_preview
from ml.scibs_dev import demo

# Same keyed domain levels as the original Spatial thinker demonstration.
LEVELS = [4, 3, 4, 6, 7, 6]
ANSWERS = [8 - n if j in (3, 6) else n for n in LEVELS for j in range(10)]
PROFILE = StudentProfile(interests=["writing", "mathematics", "biology", "teaching"])


def vector(t):
    return " ".join(f"{v:.6f}" for v in t.flatten().tolist())


def line(label, t):
    print(f"{label} = {vector(t)}")


def branch(name, w, g, x, k, ratings):
    spec = demo.LOCK["models"][name]
    model = demo.build(demo.Config(**spec["config"]), g, w["indices"], w["means"])
    prefix = f"{name}.{demo.LOCK['demo_seed']}."
    model.load_state_dict({t[len(prefix) :]: v for t, v in w.items() if t.startswith(prefix)})
    model.eval().requires_grad_(False)
    print(f"\n## {name} at the shared winner\n\n```text")
    jobs = model.careers()
    p = model.student(x)
    if model.layers:
        j = model.jobs[k]
        h = model.layers[0](model.first)
        msg = model.adj @ h.relu()
        h2 = h + model.layers[1](msg)
        centered = h2[j] - h2[model.jobs].mean(0)
        torch.testing.assert_close(centered + model.factor[k], jobs[k])
        line("SX first 6", model.first[j, :6])
        line("H1 first 6", h[j, :6])
        line("S ReLU(H1) first 6", msg[j, :6])
        line("H2 first 6", h2[j, :6])
        line("centered H2 first 6", centered[:6])
        line("student hidden ReLU first 6", model.student[:2](x)[0, :6])
        print("graph / factor norms", float(centered.norm()), float(model.factor[k].norm()))
    line("student projection", p)
    prod = p[:, None, :] * jobs
    line("interaction first 6", prod[0, k, :6])
    s = model.head(prod).squeeze(-1) + model.bias
    contributions = prod[0, k] * model.head.weight[0]
    line("weighted product sums by groups of 8", contributions.reshape(4, 8).sum(1))
    line("combined intercept", s[0, k] - contributions.sum())
    if model.layers:
        graph_terms = (model.head.weight[0] * p[0] * (jobs - model.factor)).sum(1)
        line("centered graph part of score", graph_terms[k])
        line("panel SD graph term", graph_terms.std(correction=0))
        line(
            "panel SD factor term",
            (model.head.weight[0] * p[0] * model.factor).sum(1).std(correction=0),
        )
    line("latent score", s[0, k])
    cuts = F.pad(F.softplus(model.gaps).cumsum(0), (1, 0))
    cuts -= cuts.mean()
    logits = model(x, jobs)
    torch.testing.assert_close(s.unsqueeze(-1) - cuts, logits)
    line("centered thresholds", cuts)
    line("logits", logits[0, k])
    line("P(Y > 1,2,3,4)", logits[0, k].sigmoid())
    result = 1 + logits[0, k].sigmoid().sum()
    torch.testing.assert_close(demo.expected(logits)[0], torch.tensor(ratings))
    line("expected rating", result)
    print("```")


@torch.inference_mode()
def main():
    torch.set_num_threads(1)
    cfg = demo.get_settings()
    state = SimpleNamespace(
        catalogue=demo.CatalogueRepository(cfg.catalogue_path), embedding_path=cfg.embedding_path
    )
    snap = state.catalogue.snapshot()
    idx = _graph_index(state.catalogue, snap.generation)
    g = demo.graph()
    runs = {
        m: learned_preview(LearnedRequest(profile=PROFILE, answers=ANSWERS, strategy=m), state)
        for m in ("gcn", "gmf", "fusion", "combined")
    }

    full, notices = graph_order(
        PROFILE,
        snap,
        idx,
        embedding_index=read_index(idx.graph, cfg.embedding_path),
        encoder=local_encoder(),
    )
    data = demo.BUNDLE.read_bytes()
    assert demo.sha256(data) == demo.LOCK["sha256"]
    w = load(data)
    panel = [g.occupation_ids[i] for i in w["indices"]]
    keyed, items = demo.score_answers(ANSWERS)
    six = demo.transform(keyed, (w["mu"], w["sd"]))
    both = torch.cat((six, demo.transform(items, (w["center"], w["scale"]))), 1)
    rows = {m: {r.occupation.occupation_id: r for r in run.suggestions} for m, run in runs.items()}
    assert rows["gmf"] == rows["fusion"]
    winner = next(iter(rows["combined"]))
    print(
        "# Measured walkthrough · fictional Spatial thinker\n\n[Audit and "
        "notation](README.md) · [Generator](../../scripts/audit_methodology.py)\n"
    )
    print(
        "One fictional input, no observed outcomes. Display rounding follows "
        "calculation. All vector positions below are in storage order.\n\n```text"
    )
    print("bundle SHA-256", demo.LOCK["sha256"])
    print("graph nodes", dict(Counter(n["kind"] for n in idx.graph.nodes)))
    print("graph edges", dict(Counter(e["type"] for e in idx.graph.relationships)))
    print(
        "eligible edges", dict(Counter(e["type"] for edges in idx.incoming.values() for e in edges))
    )
    degree = g.edge_index[0].bincount(minlength=len(g.x))
    print(
        "isolated before loops",
        int((degree == 0).sum()),
        "normalized entries",
        demo.adjacency(g)._nnz(),
    )
    j = g.occupation_indices[w["indices"][panel.index(winner)]]
    concept = next(
        i
        for i, n in enumerate(n for n in idx.graph.nodes if n["kind"] != "Software")
        if n.get("kind") == "Skill" and n["name"] == "Mathematics"
    )
    weight = demo.adjacency(g).to_dense()[j, concept]
    assert weight > 0
    print(
        "Winner and Mathematics skill degrees without loops", int(degree[j]), int(degree[concept])
    )
    print(
        "normalized edge, first feature, message component",
        float(weight),
        float(g.x[concept, 0]),
        float(weight * g.x[concept, 0]),
    )
    print("isolated occupations", int((degree[g.occupation_indices] == 0).sum()))
    print("interests", PROFILE.interests)
    print("raw answers", *ANSWERS)
    print("keyed items", *items[0].int().tolist())
    line("reordered means", keyed)
    line("six standardized and flags", six)
    print("GMF appends these 6 blocks then 60 zeros to that 12-vector")
    for block in both[0, 12:72].reshape(6, 10):
        print(vector(block))
    assert not both[0, 72:].any()
    print(
        "shared winner",
        winner,
        "panel index",
        panel.index(winner),
        "graph row",
        int(g.occupation_indices[w["indices"][panel.index(winner)]]),
    )
    print("```")
    for m, n, z in (("gcn", "combined_center", six), ("gmf", "gmf_both", both)):
        branch(n, w, g, z, panel.index(winner), [rows[m][c].rating for c in panel])
    print("\n## Semantic paths for the same occupation\n")
    row = rows["combined"][winner]
    for r in row.reasons:
        similarity = r.similarity if r.similarity is not None else "n/a"
        print(
            f"- {r.input_text} → {r.node_name} ({r.match}, similarity {similarity}) → "
            f"{r.relationship}, {r.scale_id} {r.value}, normalized {r.observation_weight}, "
            f"contribution {r.contribution}. {r.source_file} row {r.source_row}."
        )
    print(
        f"\nAlignment {row.alignment}, preparation {row.preparation}. Mean position "
        f"({row.model_rank} + {row.semantic_rank}) / 2 = {row.mean_rank}. Shared set "
        f"size {len(rows['combined'])}."
    )
    for n in notices:
        print(f"\nInput notice for {n.input_text} — {n.reason}.")
    print("\n## Full-catalogue semantic display\n")
    for i, r in enumerate(full[:8], 1):
        print(
            f"{i}. {r.occupation.occupation_id} {r.occupation.title} "
            f"({r.interest_alignment}, {r.existing_preparation})"
        )
    print(
        "\n## Panel ordered by fusion\n\nParentheses give pure ranks. Shared ranks are "
        "recomputed on the intersection. A dash means no eligible match.\n"
    )
    print(
        "| Code and title | GCN | GMF = fusion | Shared fusion rank | Semantic rank | "
        "Mean | Combined rank |\n|---|---:|---:|---:|---:|---:|---:|"
    )
    for c, f in rows["fusion"].items():
        a = rows["gcn"][c]
        b = rows["combined"].get(c)
        tail = (
            f"{b.model_rank} | {b.semantic_rank} | {b.mean_rank} | {b.rank}"
            if b
            else "— | — | — | —"
        )
        print(
            f"| {c} {f.occupation.title} | {a.rating:.6f} ({a.rank}) | {f.rating:.6f} "
            f"({f.rank}) | {tail} |"
        )
    print(
        "\nOccupation names and reorganized observations from [O*NET "
        "31.0](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY "
        "4.0](https://creativecommons.org/licenses/by/4.0/). No endorsement implied."
    )


if __name__ == "__main__":
    main()
