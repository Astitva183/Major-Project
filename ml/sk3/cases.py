"""Fictional check against public source rows. Use --api for deployed parity."""

import json
import sys

import torch
from fastapi.testclient import TestClient
from safetensors.torch import load_file

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.skills import features, overlaps
from ml.sk2.source import OLD, sha
from ml.sk3.data import DOC, WORK, write
from ml.sk3.fit import historical
from ml.sk3.model import restore, standardize
from ml.skills.data import CatalogueRepository, GraphIndex, get_settings, graph_from_snapshot


@torch.no_grad()
def main(api):
    torch.set_num_threads(1)
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert sha(DOC / "profiles.json") == lock["profiles"]
    profiles = json.loads((DOC / "profiles.json").read_bytes())
    assert (
        sha(OLD / "mapping.json") == lock["mapping"]
        and sha(WORK / "joint.safetensors") == lock["checkpoint"]
    )
    d = json.loads((OLD / "mapping.json").read_bytes())
    snap = CatalogueRepository(get_settings().catalogue_path).snapshot()
    assert snap.generation == d["generation"]
    graph = GraphIndex.build(graph_from_snapshot(snap))
    titles = {s.occupation_id: s.title for s in snap.summaries}
    models = dict(SK1=historical("joint"), SK3=restore(load_file(WORK / "joint.safetensors")))
    cases = {}
    with TestClient(
        create_app(Settings(_env_file=None, llm_api_key="", llm_model="offline"))
    ) as client:
        for name, strings in profiles.items():
            claims = [dict(name=n, possession="has_skill") for n in strings.split("|")]
            found, excluded = features(StudentProfile(skills=claims), d["nodes"])
            x = torch.tensor([list(found)])
            case = cases[name] = dict(
                encoded=[d["nodes"][i]["name"] for i in found], excluded=excluded
            )
            for method, model in models.items():
                t = {}
                scores = model(x, t)
                ids = scores[0].argsort(descending=True, stable=True)[:8]
                codes = [d["codes"][i] for i in ids]
                top = []
                for code in codes[:5]:
                    facts = [
                        [r.node_name, r.source_file, r.source_row]
                        for r in overlaps(code, graph, d["nodes"], found)
                    ]
                    top.append(dict(code=code, title=titles[code], facts=facts))
                case[method] = dict(top=top, count=sum(len(s["facts"]) for s in top))
                if method == "SK3":
                    if name == "software":
                        ref = t
                    changes = {k: (ref[k] - t[k]).norm().item() for k in ("student", "gcn", "gmf")}
                    if name != "software":
                        assert min(changes.values()) > 0
                    j = ids[0]
                    case["trace"] = dict(
                        change=changes,
                        graph=t["graph_score"][0, j].item(),
                        gmf=t["gmf_score"][0, j].item(),
                        standardized=standardize(t["neural"])[0, j].item(),
                        features=t["evidence"][0, j].tolist(),
                        gate=model.head.gate(t["student"]).sigmoid().item(),
                        bonus=t["bonus"][0, j].item(),
                        score=scores[0, j].item(),
                    )
                    if api:
                        result = (
                            client.post("/recommendations/skills", json=dict(skills=claims))
                            .raise_for_status()
                            .json()
                        )
                        assert (
                            result["checkpoint"] == lock["checkpoint"]
                            and result["method"] == "cc-sk4-context"
                        )
                        assert (
                            result["encoded"] == case["encoded"] and result["excluded"] == excluded
                        )
                        assert [
                            (s["occupation"]["occupation_id"], s["score"])
                            for s in result["suggestions"]
                        ] == list(zip(codes, scores[0, ids].tolist(), strict=True))
                        assert [
                            len(s["reasons"]) for s in result["suggestions"]
                        ] == model.evidence.visible[x[0]][:, ids].sum(0).tolist()
            print(name, case["SK1"]["count"], case["SK3"]["count"], case["SK3"]["top"][0]["title"])
    totals = {
        group: {m: sum(cases[k][m]["count"] for k in names) for m in models}
        for group, names in [
            ("all", list(cases)),
            ("engineering", ["mechanical", "electrical", "electronics", "civil"]),
        ]
    }
    print(totals)
    record = dict(
        totals=totals, cases=cases, passed=all(z["SK3"] >= z["SK1"] for z in totals.values())
    )
    if api:
        assert record == json.loads((DOC / "cases.json").read_bytes())
    else:
        write("cases.json", record)


if __name__ == "__main__":
    main("--api" in sys.argv)
