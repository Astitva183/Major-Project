"""Fictional fold-zero sensitivity probes. No expected occupation labels."""

import torch

from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.skills import features
from backend.app.services.software import identifier
from ml.sk3.report import top
from ml.sk5.prepare import write
from ml.sk8.data import DOC
from ml.sk8.report import locked

CASES = [
    (
        "Software engineering",
        "Programming, Python, SQL",
        "Computers and Electronics",
        "Develop software or computer applications.",
    ),
    (
        "Data science",
        "Programming, Python, SQL",
        "Mathematics",
        "Analyze operational or research data.",
    ),
    (
        "Mechanical engineering",
        "Science, Mathematics, MATLAB",
        "Mechanical",
        "Test mechanical equipment to ensure proper functioning.",
    ),
    (
        "Electrical engineering",
        "Science, Mathematics, MATLAB",
        "Physics",
        "Test electrical equipment or systems to ensure proper functioning.",
    ),
    (
        "Electronics",
        "Science, Mathematics, MATLAB",
        "Computers and Electronics",
        "Create schematic drawings for electronics.",
    ),
    (
        "Civil engineering",
        "Mathematics, AutoCAD, Science",
        "Building and Construction",
        "Design civil structures or systems.",
    ),
    (
        "Commerce",
        "Mathematics, SQL, Microsoft Excel",
        "Economics and Accounting",
        "Analyze budgetary or accounting data.",
    ),
    (
        "Healthcare",
        "Programming, Python, SQL",
        "Medicine and Dentistry",
        "Analyze health-related data.",
    ),
    (
        "Creative",
        "Mathematics, Programming",
        "Fine Arts",
        "Create images or other visual displays.",
    ),
]


def skills(profile, d):
    subset = [i for i, u in enumerate(d["keys"]) if not u.startswith(("DWA:", "Knowledge:"))]
    found, missing = features(profile, [d["nodes"][i] for i in subset])
    if not found:
        raise ValueError("No supported confirmed term")
    return [subset[i] for i in found], missing


@torch.no_grad()
def replay():
    torch.set_num_threads(1)
    d, p, models = locked(0)
    model = models["sk8"][0]
    labels = {(n["kind"], n["name"]): i for i, n in enumerate(d["nodes"])}
    out = []
    for name, text, k, a in CASES:
        profile = StudentProfile(
            skills=[dict(name=s, possession="has_skill") for s in text.split(", ")]
        )
        ids, excluded = skills(profile, d)
        assert not excluded
        resume = StudentProfile(
            skills=[
                dict(
                    name=d["nodes"][i]["name"],
                    possession="has_skill",
                    source="resume_self_reported",
                    canonical_element_id=identifier(d["nodes"][i]),
                )
                for i in ids
            ]
        )
        assert skills(resume, d)[0] == ids
        x = torch.tensor([ids])
        c = torch.tensor([[labels["Knowledge", k], labels["DWA", a]]])
        t = {}
        s = model(x, c, p, trace=t)
        blank = {}
        empty = model(x, torch.full_like(c, -1), p, trace=blank)
        j = top(s)[0, 0].item()
        weights = t["w"][0] * p.mask[j] / t["z"][0, j]
        agg = t["root"][j] + weights @ t["messages"][j]
        gcn = agg * t["unit"][0]
        gmf = t["factor"][j] * t["unit"][0]
        torch.testing.assert_close(gcn @ model.head[0], t["graph"][0, j])
        torch.testing.assert_close(gmf @ model.head[1], t["mf"][0, j])
        ranking = []
        for b in top(s)[0].tolist():
            code = p.codes[b]
            matches = [
                [d["keys"][i], d["nodes"][i]["name"], v, f, n]
                for r, i, v, f, n in d["rows"][code]
                if i in ids + c[0].tolist()
            ]
            ranking.append(
                dict(code=code, title=d["titles"][code], score=s[0, b].item(), matches=matches)
            )
        out.append(
            dict(
                field=name,
                skills=text,
                knowledge=k,
                activity=a,
                canonical=[d["keys"][i] for i in ids + c[0].tolist()],
                ranking=ranking,
                without=[p.codes[b] for b in top(empty)[0]],
                delta={
                    key: (t[key] - blank[key]).abs().max().item()
                    for key in ["skill", "student", "graph", "mf"]
                },
                weights=weights.tolist(),
                aggregate=agg.tolist(),
                gcn=gcn.tolist(),
                gmf=gmf.tolist(),
                **{key: t[key][0].tolist() for key in ["skill", "context", "student", "unit"]},
                **{key: t[key][j].tolist() for key in ["root", "factor"]},
                **{
                    key: t[key][0, j].item() for key in ["graph", "mf", "neural", "direct", "bonus"]
                },
                scale=t["scale"].item(),
            )
        )
    return out


if __name__ == "__main__":
    write(DOC / "walk.json", replay())
