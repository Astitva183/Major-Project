"""Read-only academic release check. Public graph, locked inference and fictional inputs only."""

import json
from collections import Counter
from dataclasses import fields

import torch
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.embeddings import read_index
from backend.app.services.graph_service import graph_from_snapshot
from ml.joint import frozen
from ml.joint.model import RELATIONS, observations, panel
from ml.joint.trace import trace
from ml.scibs.mapping import require
from ml.scibs.scoring import score_answers


def check():
    frozen.setup()
    raw = (frozen.DIR / "aggregate.json").read_bytes()
    require(frozen.digest(raw) == frozen.LOCK["aggregate"])
    recorded = json.loads(raw)["info"]
    snap = app.state.catalogue.snapshot()
    require(
        snap.generation
        == frozen.LOCK["catalogue_generation"]
        == recorded["graph"]["catalogue_generation"]
    )
    graph = graph_from_snapshot(snap)
    require((len(graph.nodes), len(graph.relationships)) == (10050, 251592))
    index = read_index(graph, app.state.embedding_path)
    require(index.metadata["vectors_sha256"] == recorded["graph"]["embedding_vectors_sha256"])
    edges = observations(graph, index)
    require(
        [Counter(e.relation for e in edges)[i] for i in range(5)] == [1958, 2129, 5909, 6974, 22570]
    )
    model, _, metadata = frozen.restore("ordinal", 42, "spatial")
    codes = metadata["codes"]
    require(len(codes) == 48 and codes == sorted(set(codes)))
    projected = panel(edges, codes, torch.tensor(index.vectors))
    require(projected.mask.shape == (48, 66) and int(projected.mask.sum()) == 2082)
    require(
        Counter(RELATIONS[int(i)] for i in projected.types[projected.mask]) == recorded["counts"]
    )
    for field in fields(projected):
        require(torch.equal(getattr(projected, field.name), getattr(model.data, field.name)))
    require(metadata["names"][66] == "Complex Problem Solving")
    require(int(projected.ids[6, 14]) == 66 and int(projected.types[6, 14]) == 3)
    require(float(projected.values[6, 14]) == float(torch.tensor(0.8)))
    obs = next(v for v in snap.detail("15-2021.00").transferable_skills if v.source_row == 6464)
    require((obs.name, obs.scale_id, obs.value) == ("Complex Problem Solving", "IM", 4.0))

    total = compared = 0
    largest = 0.0
    with TestClient(app) as client:
        for spec in frozen.LOCK["runs"]:
            kind, seed = spec["objective"], spec["seed"]
            for name, levels in frozen.PRESETS.items():
                network, x, idx = frozen.restore(kind, seed, name)
                require(sum(p.numel() for p in network.parameters()) == 14548)
                require(idx["codes"] == codes)
                reference = frozen.ratings(network, x)
                row = trace(network, x, idx)
                torch.testing.assert_close(
                    reference[6], torch.tensor(row["rating"]), rtol=0, atol=1e-6
                )
                if (kind, seed, name) == ("ordinal", 42, "spatial"):
                    require(
                        json.loads(json.dumps(row))
                        == json.loads((frozen.DIR / "spatial.json").read_bytes())
                    )
                total += len(reference)
                if seed != 42:
                    continue
                answers = [8 - n if j in (3, 6) else n for n in levels for j in range(10)]
                require(
                    score_answers(answers)[0][0].tolist() == [levels[i] for i in (5, 4, 0, 3, 1, 2)]
                )
                strategy = f"joint_{kind}"
                response = client.post(
                    "/recommendations/learned",
                    json=dict(profile={}, strategy=strategy, answers=answers),
                )
                require(
                    response.status_code == 200 and response.headers["cache-control"] == "no-store"
                )
                result = response.json()
                require(
                    result["checkpoint"] == frozen.LOCK["sha256"]
                    and result["seed"] == 42
                    and result["gcn_weight"] is None
                    and result["strategy"] == strategy
                )
                for j, item in zip(
                    reference.argsort(descending=True, stable=True),
                    result["suggestions"],
                    strict=True,
                ):
                    require(item["occupation"]["occupation_id"] == codes[j])
                    largest = max(largest, abs(reference[j].item() - item["rating"]))
                    compared += 1
    require(total == 864 and compared == 288 and largest <= 1e-6)
    return dict(
        standalone=total,
        api=compared,
        max_abs_error=largest,
        edges=len(edges),
        panel_edges=int(projected.mask.sum()),
    )


if __name__ == "__main__":
    print(json.dumps(check()))
