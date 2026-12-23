"""Render only aggregate validation statistics, never a participant row or checkpoint."""

import argparse
import csv
import io
import json
from statistics import mean
from xml.sax.saxutils import escape

from evaluation.panel import private_folder
from ml.scibs.data import read, write
from ml.scibs.mapping import require
from ml.scibs_dev.data import DEVELOPMENT
from ml.scibs_dev.experiment import SEEDS, grid

TEAL = "#007565"
ORANGE = "#a34218"
INK = "#19334a"


def start(height, title):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" '
        'font-family="Arial,sans-serif" role="img">',
        f"<title>{escape(title)}</title>",
        '<rect width="100%" height="100%" fill="#fafcfc"/>',
        label(32, 40, title, 23),
        label(
            32,
            68,
            "SCIBS   /   Validation only   ·   43 students   ·   48 provisional occupations",
            15,
        ),
    ]


def label(x, y, title, size=15, color=INK):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{escape(title)}</text>'


def line(x1, y1, x2, y2, color="#d4dfe4", width=1):
    return (
        f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{color}" stroke-width="{width}"/>'
    )


def finish(svg):
    return ("\n".join(svg) + "\n</svg>\n").encode()


def comparison(meta, runs):
    svg = start(675, "How well did each model rank the reported interests?")
    svg.append(
        label(
            32,
            105,
            "NDCG@10   ·   Higher is better   ·   Dots show individual seeds, labels give means",
        )
    )
    rows = [
        ("Original GCN", "gcn"),
        ("Original GMF", "gmf"),
        ("Occupation mean", "item_mean"),
        ("Ridge, six inputs", "ridge_six_0.1"),
        ("GCN, one layer", "one"),
        ("GCN + factors", "factors"),
        ("Full, ordinal", "full"),
        ("Full, combined loss", "combined"),
        ("Centered, graph-free", "center_self"),
        ("Centered, public graph", "combined_center"),
        ("GMF, six inputs", "gmf"),
        ("GMF, 60 items", "gmf_items"),
        ("GMF, both inputs", "gmf_both"),
    ]
    for i in range(8):
        x = 240 + i * 80
        svg.extend([line(x, 130, x, 598), label(x - 10, 622, f"{i / 10:.1f}", 13)])
    for i, (title, k) in enumerate(rows):
        values = [r["n10"] for r in runs[k]] if k in runs else [meta["baselines"][k]["n10"]]
        y = 148 + i * 36
        svg.extend(
            [
                label(32, y + 5, title),
                line(240, y, 240 + 800 * mean(values), y, TEAL, 11),
                label(815, y + 5, f"{mean(values):.4f}"),
            ]
        )
        for v in values:
            svg.append(
                f'<circle cx="{240 + 800 * v:.2f}" cy="{y}" r="4" fill="{INK}" stroke="white"/>'
            )
    svg.append(
        label(
            32,
            651,
            "Original models use seed 42. New neural variants use three seeds.",
            14,
        )
    )
    return finish(svg)


def curves(runs, chosen):
    svg = start(790, "Training dynamics and validation ranking")
    svg.extend(
        [
            label(32, 101, "Training objective", 15, TEAL),
            label(224, 101, "Validation objective", 15, ORANGE),
            label(470, 101, "Dashed line marks the selected epoch", 14),
        ]
    )
    for col, name in enumerate(chosen):
        row = runs[name][0]
        x = 81 + 430 * col
        data = row["curve"]
        svg.append(label(x, 145, name + "   /   seed 42", 18))
        for y, indices, title in [
            (200, (0, 1), "Objective loss"),
            (505, (2,), "Validation NDCG@10"),
        ]:
            values = [d[i] for d in data for i in indices]
            low, high = min(values), max(values)
            high = max(high, low + 0.001)
            svg.append(label(x, y - 19, title))
            for step in range(5):
                yy = y + step * 52
                svg.extend(
                    [
                        line(x, yy, x + 340, yy),
                        label(x - 48, yy + 4, f"{high - (high - low) * step / 4:.3f}", 13),
                    ]
                )
            for i, color in zip(
                indices, (TEAL, ORANGE) if len(indices) == 2 else (INK,), strict=True
            ):
                pts = " ".join(
                    f"{x + 340 * j / (len(data) - 1):.2f},"
                    f"{y + 208 * (high - d[i]) / (high - low):.2f}"
                    for j, d in enumerate(data)
                )
                svg.append(
                    f'<polyline points="{pts}" stroke="{color}" stroke-width="2" fill="none"/>'
                )
            xx = x + 340 * (row["epoch"] - 1) / (len(data) - 1)
            svg.append(f'<path d="M{xx:.2f} {y}v208" stroke="#526b7a" stroke-dasharray="4 4"/>')
            svg.append(label(x, y + 232, f"Epochs 1–{len(data)}   ·   selected {row['epoch']}", 14))
    svg.append(
        label(
            32,
            770,
            "Axes vary by panel. Compare losses only within the same objective.",
            14,
        )
    )
    return finish(svg)


def render(root):
    def load(name):
        return json.loads(read(root / (name + ".json")))

    meta = load("setup")
    sel = load("selection")
    names = list(grid())
    require(meta["development"] == DEVELOPMENT and set(names) == set(meta["configs"]))
    runs = {k: load(k) for k in names}
    require(all([r["seed"] for r in rows] == list(SEEDS) for rows in runs.values()))
    write(root / "comparison.svg", comparison(meta, runs))
    write(root / "curves.svg", curves(runs, [sel["gcn"], sel["gmf"]]))
    lines = [
        "# Development sweep",
        "",
        "Validation means across seeds 42, 73 and 101. Epochs follow seed order. "
        "The final column is mean absolute occupation bias. All variants use the same respondents.",
        "",
        "| Configuration | Selected epochs | NDCG@5 | NDCG@10 | MAE | RMSE | Bias |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for k, rows in runs.items():
        epochs = ", ".join(str(r["epoch"]) for r in rows)
        values = " | ".join(
            f"{mean(r[m] for r in rows):.4f}" for m in ("n5", "n10", "mae", "rmse", "item_error")
        )
        lines.append(f"| `{k}` | {epochs} | {values} |")
    lines.extend(
        [
            "",
            "## Fusion validation NDCG@10",
            "",
            "| GCN weight | Logits | Expected ratings |",
            "|---:|---:|---:|",
        ]
    )
    for i in range(11):
        scores = [
            mean(r["n10"] for r in sel["fusion"][f"{rule}_{i / 10}"])
            for rule in ("logits", "ratings")
        ]
        lines.append(f"| {i / 10:.1f} | {scores[0]:.4f} | {scores[1]:.4f} |")
    lines.extend(
        [
            "",
            "## Development baselines",
            "",
            "Original ordinal models use the previous validation loss criterion. "
            "Ridge names include the predictor set and penalty.",
            "",
            "| Method | NDCG@5 | NDCG@10 | MAE | RMSE |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for name, stats in meta["baselines"].items():
        values = " | ".join(f"{stats[k]:.4f}" for k in ("n5", "n10", "mae", "rmse"))
        lines.append(f"| `{name}` | {values} |")
    buf = io.StringIO()
    fields = [
        "variant",
        *sorted(meta["configs"]["plain"]),
        "seed",
        "epoch",
        "stopped",
        "n5",
        "n10",
        "mae",
        "rmse",
        "spread",
        "item_error",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for k, rows in runs.items():
        for r in rows:
            stats = {key: value for key, value in r.items() if key != "curve"}
            writer.writerow(dict(variant=k, **meta["configs"][k], **stats, stopped=len(r["curve"])))
    write(root / "parameters.csv", buf.getvalue().encode())
    write(root / "sweep.md", ("\n".join(lines) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    render(private_folder(parser.parse_args().run))
