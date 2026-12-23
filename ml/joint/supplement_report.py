"""Render the bounded supplement from aggregate measurements alone."""

import json
from pathlib import Path

from ml.scibs_dev.charts import INK, ORANGE, TEAL, finish, label, line, start

ROOT = Path(__file__).resolve().parents[2] / "docs/methodology/joint"
NAMES = dict(
    real="Real graph", randomized="Randomized", graph_free="Graph-free", degree="Degree only"
)
LABELS = ("NDCG@5", "NDCG@10", "MAE", "RMSE")


def table(data, paired):
    header = (
        "| " + ("Real minus control" if paired else "Method") + " | " + " | ".join(LABELS) + " |"
    )
    lines = [header, "|---|---:|---:|---:|---:|"]
    for name, values in data.items():
        fmt = "+.5f" if paired else ".5f"
        cells = [f"{m:{fmt}} [{lo:{fmt}}, {hi:{fmt}}]" for m, lo, hi in zip(*values, strict=True)]
        lines.append("| " + NAMES[name] + " | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def forest(data, paired):
    title = "Real graph minus matched controls" if paired else "Combined loss across graph inputs"
    svg = start(780, title)
    svg.append(
        label(
            32,
            96,
            "Paired differences   ·   positive favors real for NDCG, negative for errors"
            if paired
            else "Mean per student   ·   higher NDCG and lower errors are better",
            15,
            TEAL,
        )
    )
    for i, metric in enumerate(LABELS):
        top = 140 + 151 * i
        rows = {k: [x[i] for x in v] for k, v in data.items()}
        bounds = [x for v in rows.values() for x in v]
        if paired:
            bounds.append(0)
            if i == 1:
                bounds.append(0.020)
        a, b = min(bounds), max(bounds)

        def pos(x, a=a, b=b):
            return 204 + 382 * (x - a) / (b - a)

        svg.append(label(32, top, metric, 18))
        svg.append(line(150, top - 4, 865, top - 4))
        if paired:
            svg.append(line(pos(0), top + 7, pos(0), top + 102, INK))
            if i == 1:
                svg.append(line(pos(0.020), top + 7, pos(0.020), top + 102, ORANGE, 2))
                svg.append(label(pos(0.020) - 42, top + 120, "+0.020 margin", 12, ORANGE))
        for j, (name, (m, lo, hi)) in enumerate(rows.items()):
            y = top + 23 + 27 * j
            svg.append(label(32, y + 5, NAMES[name]))
            svg.append(line(pos(lo), y, pos(hi), y, TEAL, 3))
            svg.append(f'<circle cx="{pos(m):.2f}" cy="{y}" r="5" fill="{INK}"/>')
            svg.append(label(610, y + 5, f"{m:.5f}  [{lo:.5f}, {hi:.5f}]", 14))
    svg.append(
        label(
            32,
            754,
            "95% student bootstrap intervals   ·   "
            "separate scales per metric   ·   exploratory, reused validation",
            14,
        )
    )
    return finish(svg)


def render(data):
    lines = [
        "# Combined-loss supplement · exploratory development validation",
        "[Interpretation and limitations](README.md#10-objective-matched-supplement) "
        "· [Locked plan](supplement-plan.md) · [Aggregates](supplement.json)",
        "Cells show means and 95% student bootstrap intervals. "
        "Paired differences use real minus control. Higher NDCG and lower errors are better. "
        "Complete-panel analysis uses a subset of the same students.",
    ]
    for key, title in (
        ("validation", "All eligible students"),
        ("complete", "Complete panels only"),
    ):
        block = data[key]
        lines.extend(
            [
                f"## {title} (n = {block['students']})",
                table(block["estimates"], False),
                table(block["paired"], True),
            ]
        )
    lines.extend(
        [
            "## NDCG@10 by initialization",
            "| Method | 42 | 73 | 101 |\n|---|---:|---:|---:|\n"
            + "\n".join(
                "| " + NAMES[k] + " | " + " | ".join(f"{x[1]:.6f}" for x in rows) + " |"
                for k, rows in data["by_seed"].items()
            ),
        ]
    )
    return {
        "supplement.md": ("\n\n".join(lines) + "\n").encode(),
        "supplement-scores.svg": forest(data["validation"]["estimates"], False),
        "supplement-paired.svg": forest(data["validation"]["paired"], True),
    }


if __name__ == "__main__":
    for filename, content in render(json.loads((ROOT / "supplement.json").read_text())).items():
        (ROOT / filename).write_bytes(content)
