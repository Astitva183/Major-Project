"""Offline API comparison using real checkpoints with scoped candidate injection."""

import json
import logging
from statistics import median
from time import perf_counter
from unittest.mock import patch

import torch
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking import skills
from evaluation.skills_audit import PROFILES
from ml.sk2.fit import checkpoint
from ml.sk2.source import DOC, OLD, WORK, sha
from ml.sk3.fit import historical


@torch.no_grad()
def main():
    logging.disable(logging.INFO)
    torch.set_num_threads(1)
    lock = json.loads((DOC / "lock.json").read_bytes())
    run = next(r for r in lock["runs"] if r["file"] == lock["selected"])
    hashes = json.loads((DOC / "start.json").read_bytes())["files"]
    assert all(sha(OLD / f) == h for f, h in hashes.items())
    model = checkpoint(run)
    mapping = json.loads((OLD / "mapping.json").read_bytes())

    def candidate(generation):
        assert generation == mapping["generation"]
        skills.checked(WORK / run["file"], run["sha"])
        skills.checked(OLD / "mapping.json", hashes["mapping.json"])
        return model, mapping, run["sha"]

    cases = {
        **PROFILES,
        "ai": "Python|TensorFlow|PyTorch|Machine Learning|Programming|Mathematics",
        "civil": "AutoCAD|Autodesk Civil 3D|Autodesk Revit|Mathematics|Science|Operations Analysis",
    }
    cfg = Settings(_env_file=None, llm_api_key="", llm_provider="gemini", llm_model="offline")
    out = {}
    with TestClient(create_app(cfg)) as client:

        def original(generation):
            assert generation == mapping["generation"]
            return baseline, mapping, hashes["joint-44.safetensors"]

        baseline = historical("joint")
        for name, bundle in [("SK1", original), ("SK2", candidate)]:
            with patch.object(skills, "bundle", bundle):
                for domain, names in cases.items():
                    if domain == "conflict":
                        continue
                    rows = [dict(name=n, possession="has_skill") for n in names.split("|") if n]
                    times = []
                    for _ in range(6):
                        start = perf_counter()
                        result = (
                            client.post("/recommendations/skills", json=dict(skills=rows))
                            .raise_for_status()
                            .json()
                        )
                        times.append(1000 * (perf_counter() - start))
                    case = out.setdefault(
                        domain,
                        dict(inputs=names, encoded=result["encoded"], excluded=result["excluded"]),
                    )
                    assert case["encoded"] == result["encoded"]
                    actual, d, digest = bundle(result["generation"])
                    assert digest == result["checkpoint"]
                    found, _ = skills.features(StudentProfile(skills=rows), d["nodes"])
                    if not found:
                        assert not result["suggestions"]
                        continue
                    t = {"full": True}
                    scores = actual(torch.tensor([list(found)]), t)[0]
                    assert [
                        (d["codes"][i], float(scores[i]))
                        for i in scores.argsort(descending=True, stable=True)[:8]
                    ] == [
                        (s["occupation"]["occupation_id"], s["score"])
                        for s in result["suggestions"]
                    ]
                    top = [
                        dict(
                            title=s["occupation"]["title"],
                            score=s["score"],
                            facts=[
                                [r["node_name"], r["source_file"], r["source_row"]]
                                for r in s["reasons"]
                            ],
                        )
                        for s in result["suggestions"][:5]
                    ]
                    if domain == "software":
                        ref = t
                    change = {k: (ref[k] - t[k]).norm().item() for k in ["student", "gcn", "gmf"]}
                    if domain != "software":
                        assert min(change.values()) > 0
                    case[name] = dict(ms=median(times[1:]), top=top, change=change)
                    print(name, domain, top[0]["title"], len(top[0]["facts"]), flush=True)
    (DOC / "cases.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
