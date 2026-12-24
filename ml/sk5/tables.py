"""Render only the archived measurements, without recomputing rankings."""

import json

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.graph_service import graph_from_snapshot
from ml.sk5.prepare import DOC


def table(title, labels, rows):
    return [
        f"## {title}",
        "",
        " | ".join(labels),
        " | ".join(["---"] * len(labels)),
        *[" | ".join(f"{x:.5f}" if isinstance(x, float) else str(x) for x in row) for row in rows],
        "",
    ]


def plot(results, meta, lock):
    colors = ["#126365", "#ab4932", "#4f49a0"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 780">',
        "<title>Public catalogue source retrieval and training losses</title>",
        '<rect width="980" height="780" fill="#fafaf8"/>',
        '<g font-family="sans-serif" fill="#142932" font-size="15">',
    ]

    def text(x, y, s):
        svg.append(f'<text x="{x}" y="{y}">{s}</text>')

    text(
        32,
        35,
        "CC-SK5    /    Exploratory source recovery    ·    206 visible queries    ·    920 jobs",
    )
    for i, name in enumerate(
        [
            "SK4",
            "evidence-5102",
            "evidenceOnly",
            "dropGMF",
            "dropGCN",
            "gcn-5102",
            "joint-5102",
            "enriched",
            "MiniLM",
        ]
    ):
        r = results["full"][name]
        y = 76 + i * 33
        text(32, y, name)
        m = r["mean"][0]
        lo, hi = r["ci"][0]
        color = colors[int(i == 1)]
        svg.append(f'<rect x="200" y="{y - 14}" width="{650 * m}" height="16" fill="{color}"/>')
        svg.append(
            f'<path d="M{200 + 650 * lo} {y - 6}H{200 + 650 * hi}" '
            'stroke="#131822" stroke-width="3"/>'
        )
        text(876, y, f"{m:.4f}")
    text(
        200, 380, "Mean reciprocal rank    ·    scale 0 to 1    ·    95% origin bootstrap intervals"
    )
    reps = meta["representations"]
    for i, phase in enumerate(["skipgram", "transe", "source CE"]):
        x = 40 + 315 * i
        text(x, 445, phase)
        series = (
            [reps[k][phase] for k in ["full", "wide", "six"]]
            if i < 2
            else [[v[j] for v in lock["runs"][lock["selected"]]["curve"]] for j in [0, 1]]
        )
        maxval = max(map(max, series))
        text(x, 481, f"{maxval:.2f}")
        text(x, 665, "0")
        svg.append(f'<path d="M{x + 40} 477v180h220" stroke="#678" fill="none"/>')
        for k, vals in enumerate(series):
            p = " ".join(
                f"{x + 40 + 220 * j / (len(vals) - 1)},{657 - 180 * v / maxval}"
                for j, v in enumerate(vals)
            )
            svg.append(
                f'<polyline points="{p}" fill="none" stroke="{colors[k]}" stroke-width="3"/>'
            )
        text(x + 40, 683, f"Epochs 1–{len(series[0])}")
    text(40, 734, "Embedding loss     teal 32    /    rust 64    /    violet six relations")
    text(670, 734, "CE    teal train    /    rust dev")
    (DOC / "study.svg").write_text("\n".join(svg + ["</g></svg>", ""]))


def main():
    results, meta, lock = [
        json.loads((DOC / f"{k}.json").read_bytes()) for k in ("results", "projection", "lock")
    ]
    graph = graph_from_snapshot(CatalogueRepository(get_settings().catalogue_path).snapshot())
    titles = {n["occupation_id"]: n["title"] for n in graph.nodes if "occupation_id" in n}
    selected = results["selected"]
    lines = [
        "# Exploratory occupational recovery",
        "",
        "[Definitions and limitations](README.md) · [Paired intervals](results.json)",
        "",
        "![Comparison and curves](study.svg)",
        "",
    ]
    for key, label in [
        ("full", "Four skills and context"),
        ("short", "One skill and context"),
        ("absent", "Four skills alone"),
    ]:
        lines += table(
            label,
            ["Method", *results["fields"], "Coverage", "Δ MRR [95%]"],
            [
                [
                    name,
                    *v["mean"],
                    v["coverage"],
                    f"{v['delta']['mean'][0]:.4f} [{v['delta']['ci'][0][0]:.4f}, "
                    f"{v['delta']['ci'][0][1]:.4f}]",
                ]
                for name, v in results[key].items()
            ],
        )
    lines += table(
        "Masked DWA only · 230 origins",
        ["Arm", "MRR", "H1", "H5", "H10"],
        [[name, *v["mean"]] for name, v in results["masked"].items()],
    )
    a, b = [results["full"][k]["groups"] for k in ("SK4", selected)]
    lines += table(
        "Major SOC groups · full",
        ["SOC", "n", "SK4 MRR", "SK5 MRR", "SK4 context", "SK5 context"],
        [[k, v[0], v[1], b[k][1], v[-1], b[k][-1]] for k, v in sorted(a.items())],
    )
    lines += table(
        "Training and warm inference",
        ["Run", "Seed", "Development MRR", "Train s", "Median ms", "Bytes"],
        [
            [
                r["arm"],
                r["seed"],
                r["mrr"],
                r["seconds"],
                results["latency"][r["file"].split(".")[0]],
                r["bytes"],
            ]
            for r in lock["runs"]
        ],
    )
    lines += table(
        "Fictional activities · adjacent rows share skills",
        ["Skills", "Confirmed activity", "First title", "Score", "Task mapping row"],
        [
            [
                ", ".join(p["skills"]),
                c["input"]["name"],
                titles[j["code"]],
                j["score"],
                (j["activity"] or {}).get("source_row", "No visible path"),
            ]
            for p in results["pairs"]
            for c in p["cases"]
            for j in c["ranking"][:1]
        ],
    )
    (DOC / "tables.md").write_text("\n".join(lines))
    plot(results, meta, lock)


if __name__ == "__main__":
    main()
