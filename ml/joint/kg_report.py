"""Render CC-KG1 tables and loss curves offline from aggregate records alone."""

import json
from pathlib import Path
from statistics import mean, median

DOC = Path(__file__).resolve().parents[2] / "docs/methodology/joint/translation"
COLORS = ("#126355", "#be4b20", "#5148af")
GROUPS = (
    ("Word2Vec", ("word2vec",)),
    ("TransE", ("standard", "word", "rewired")),
    ("Reference models", ("joint", "gcn", "gmf")),
    ("Two-hop aggregators", ("sum", "concat", "neighbor")),
    ("Alternative heads and depth", ("weighted", "generated", "one")),
    ("Representation controls", ("standard", "rewired", "text")),
)


def curves(links, rows):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 860" role="img">',
        "<title>Training losses, public representation and joint interest models</title>",
        '<rect width="920" height="860" fill="white"/>',
        '<g font-family="sans-serif" font-size="14" fill="#153451">',
    ]

    def label(x, y, text, size=14):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{text}</text>')

    label(24, 34, "CC-KG1 · observed training losses", 24)
    label(
        24,
        58,
        "Public models use epoch means. Student losses average three seeds before updates.",
    )
    for i, (title, keys) in enumerate(GROUPS):
        x = 75 + i % 2 * 454
        y = 134 + i // 2 * 255
        label(x - 49, y - 34, title, 18)
        values = [
            links[k]["curve"]
            if i < 2
            else [mean(v) for v in zip(*(r["curve"] for r in rows if r["arm"] == k), strict=True)]
            for k in keys
        ]
        top = max(map(max, values))
        bottom = min(map(min, values))
        if i >= 2:
            top, bottom = 0.72, 0.35
            assert max(map(max, values)) <= top and min(map(min, values)) >= bottom
        for n in range(3):
            h = y + n * 75
            label(x - 49, h + 4, f"{top - n * (top - bottom) / 2:.3f}")
            svg.append(f'<path d="M{x} {h}h350" stroke="#d1dbe7"/>')
        for pos, (key, data) in enumerate(zip(keys, values, strict=True)):
            points = " ".join(
                f"{x + 350 * j / (len(data) - 1):.2f},{y + 150 * (top - v) / (top - bottom):.2f}"
                for j, v in enumerate(data)
            )
            color = COLORS[pos]
            dash = ["none", "6 3", "2 2"][pos]
            svg.append(
                f'<polyline points="{points}" stroke="{color}" stroke-width="2.4" '
                f'stroke-dasharray="{dash}" fill="none"/>'
            )
            left = x + pos * 118
            svg.append(f'<path d="M{left} {y + 191}h20" stroke="{color}" stroke-width="3"/>')
            label(left + 25, y + 195, key)
        label(x, y + 168, 1)
        label(x + 334, y + 168, len(values[0]))
    return "\n".join([*svg, "</g></svg>", ""])


def tables(links, d):
    lines = [
        "# CC-KG1 · measured comparisons",
        "",
        "[Methods](README.md) · [Graph record](links.json) · [Student record](results.json)",
        "",
        "## Filtered public graph link recovery",
        "",
    ]

    def table(headers, rows):
        lines.extend([" | ".join(headers), " | ".join(["---"] * len(headers))])
        lines.extend(" | ".join(map(str, row)) for row in rows)
        lines.append("")

    rows = []
    for key in ("standard", "word"):
        for split in ("valid", "test"):
            for side, row in links[key][split].items():
                rows.append(
                    [
                        key,
                        split,
                        side,
                        row["queries"],
                        *(f"{row[k]:.6f}" for k in ("hits1", "hits10", "mrr")),
                    ]
                )
    table(["Initialization", "Graph split", "Predict", "Queries", "Hits@1", "Hits@10", "MRR"], rows)
    table(
        ["Public stage", "Fit seconds", "First loss", "Last loss"],
        (
            [
                k,
                f"{links[k]['seconds']:.4f}",
                f"{links[k]['curve'][0]:.6f}",
                f"{links[k]['curve'][-1]:.6f}",
            ]
            for k in ("word2vec", "standard", "word", "rewired")
        ),
    )
    s = d["summary"]
    lines.extend(
        [
            "## Student interest · 43 reused validation students",
            "",
            "Mean over three seeds. CPU fit seconds sum all three runs. Batch ms is the "
            "median of seed medians for 43 × 48 warm predictions excluding input preparation. "
            "Parameter counts exclude frozen public embeddings.",
            "",
        ]
    )
    metrics = ["NDCG@5", "NDCG@10", "MAE", "RMSE"]
    rows = []
    for k, v in s["estimates"].items():
        runs = [r for r in d["records"] if r["arm"] == k]
        rows.append(
            [
                k,
                *(f"{x:.5f}" for x in v[0]),
                runs[0]["parameters"],
                f"{sum(r['seconds'] for r in runs):.3f}",
                f"{median(r['ms'] for r in runs):.4f}",
            ]
        )
    table(["Arm", *metrics, "Parameters", "Fit s", "Batch ms"], rows)
    for key, title in [
        ("paired", "Sum minus comparator · paired 95% intervals"),
        ("estimates", "Arm estimates · 95% intervals"),
    ]:
        lines.extend(
            [
                "### " + title,
                "",
                "Positive differences favor Sum for ranking, negative differences for errors. "
                "Intervals condition on fitted models and this panel.",
                "",
            ]
        )
        table(
            ["Arm", *metrics],
            (
                [k, *(f"{a:.5f} [{b:.5f}, {c:.5f}]" for a, b, c in zip(*v, strict=True))]
                for k, v in s[key].items()
            ),
        )
    lines.extend(["![Measured training losses](loss.svg)", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    links = json.loads((DOC / "links.json").read_bytes())
    data = json.loads((DOC / "results.json").read_bytes())
    (DOC / "results.md").write_text(tables(links, data))
    (DOC / "loss.svg").write_text(curves(links, data["records"]))
