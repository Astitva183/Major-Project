"""Render the published aggregate alone. No training or private inputs."""

import json
from pathlib import Path
from statistics import mean

from ml.scibs_dev.charts import INK, ORANGE, TEAL, finish, label, line, start

ROOT = Path(__file__).resolve().parents[2] / "docs/methodology/joint"
CONTROLS = {
    "swaps": "Randomized · three draws",
    "graph_free": "Graph-free codes",
    "no_relation": "No relation vector",
    "no_weight": "No edge value",
    "uniform": "Uniform attention",
    "no_semantics": "No name vector",
    "combined": "Combined objective",
    "gmf": "Standalone GMF",
    "optimized": "Optimized GCN",
    "ridge": "Ridge",
}


def groups(data):
    rows = {}
    for r in data["runs"]:
        rows.setdefault(r["name"], []).append(r)
    rows["swaps"] = [
        {
            m: mean(rows[f"swap{draw}"][i][m] for draw in (481, 482, 483))
            for m in ("n5", "n10", "mae", "rmse")
        }
        for i in range(3)
    ]
    return rows


def table(data):
    result = [
        "# Exploratory validation · 43 students",
        "",
        "Values average metrics across seeds. Draws are averaged within seed for swaps. "
        "Δ is joint ordinal minus row NDCG@10. Intervals condition on selected runs.",
        "",
        "| Method | Epochs 42/73/101 | NDCG@5 | NDCG@10 | MAE | RMSE | Δ [95%] |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, runs in groups(data).items():
        epochs = "/".join(str(r["epoch"]) for r in runs if "epoch" in r) or "—"
        scores = " | ".join(f"{mean(r[m] for r in runs):.5f}" for m in ("n5", "n10", "mae", "rmse"))
        d, lo, hi = data["contrasts"][name]
        interval = f"{d:+.5f} [{lo:+.5f}, {hi:+.5f}]" if name != "joint" else "reference"
        result.append(f"| {name} | {epochs} | {scores} | {interval} |")
    result.extend(
        [
            "",
            "[Interpretation and arm definitions](README.md) · "
            "[Per-seed metrics and curves](aggregate.json)",
        ]
    )
    return "\n".join(result) + "\n"


def ablations(data):
    svg = start(586, "Does the joint ordinal model improve ranking?")
    svg.append(
        label(32, 102, "NDCG@10 difference vs each control  ·  95% paired student intervals")
    )
    for t in (-0.03, -0.02, -0.01, 0, 0.01, 0.02):
        x = 590 + t * 10000
        svg.extend(
            [line(x, 124, x, 503, INK if not t else "#d4dfe4"), label(x - 20, 524, f"{t:+.2f}", 13)]
        )
    for i, (k, title) in enumerate(CONTROLS.items()):
        y = 143 + i * 38
        d, lo, hi = data["contrasts"][k]
        color = TEAL if d >= 0 else ORANGE
        svg.extend(
            [
                label(32, y + 5, title),
                line(590 + 10000 * lo, y, 590 + 10000 * hi, y, color, 3),
                f'<circle cx="{590 + 10000 * d:.2f}" cy="{y}" r="5" fill="{color}"/>',
                label(810, y + 5, f"{d:+.4f}", 14),
            ]
        )
    svg.extend(
        [
            label(286, 558, "← Control ahead", 14, ORANGE),
            label(610, 558, "Joint ordinal ahead →", 14, TEAL),
        ]
    )
    return finish(svg)


def curves(data):
    svg = start(625, "Joint training and validation losses")
    svg.extend(
        [
            label(40, 107, "Training before update", 15, TEAL),
            label(270, 107, "Validation after update", 15, ORANGE),
            label(520, 107, "Dashed line = selected by NDCG@10", 15),
        ]
    )
    rows = groups(data)
    for j, name in enumerate(("joint", "combined")):
        runs = rows[name]
        losses = [v for r in runs for point in r["curve"] for v in point[:2]]
        lo, hi = min(losses) - 0.005, max(losses) + 0.005
        y = 171 + j * 236
        width = 226
        svg.append(label(32, y - 29, ["Ordinal BCE", "Half BCE + half pairwise"][j], 17))
        for i, r in enumerate(runs):
            x = 85 + i * 275
            svg.append(label(x + 64, y - 8, f"Seed {r['seed']}  ·  epoch {r['epoch']}", 13))
            for k in range(4):
                svg.append(line(x, y + k * 44, x + width, y + k * 44))
                if i == 0:
                    svg.append(label(x - 46, y + k * 44 + 4, f"{hi - k * (hi - lo) / 3:.3f}", 13))
            for tick in (1, 70, 140):
                svg.append(label(x + (tick - 1) * width / 139 - 7, y + 153, str(tick), 12))
            u = x + (r["epoch"] - 1) * width / 139
            svg.append(f'<path d="M{u} {y}v132" stroke="{INK}" stroke-dasharray="3 3"/>')
            for m, color in enumerate((TEAL, ORANGE)):
                pts = " ".join(
                    f"{x + e * width / 139:.2f},{y + 132 * (hi - p[m]) / (hi - lo):.2f}"
                    for e, p in enumerate(r["curve"])
                )
                svg.append(
                    f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>'
                )
    svg.append(label(32, 602, "Epoch  ·  Curves end at stopping. Compare losses within each row."))
    return finish(svg)


if __name__ == "__main__":
    data = json.loads((ROOT / "aggregate.json").read_text())
    (ROOT / "results.md").write_text(table(data))
    (ROOT / "curves.svg").write_bytes(curves(data))
    (ROOT / "ablations.svg").write_bytes(ablations(data))
