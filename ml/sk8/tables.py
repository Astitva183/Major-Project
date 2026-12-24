"""Build the supplement from sealed measurements only."""

from statistics import mean

from ml.sk5.tables import table
from ml.sk8.verify import DOC, record


def curves(runs):
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 810" '
        'font-family="sans-serif" font-size="14">',
        '<rect width="900" height="810" fill="white"/>',
        '<text x="20" y="25">Epoch 1–8 · training objective · folds in teal, purple '
        "and orange · independent vertical scales</text>",
    ]
    for i, arm in enumerate(dict.fromkeys(r["arm"] for _, r in runs)):
        x, y = 20 + 290 * (i % 3), 60 + 190 * (i // 3)
        series = [(j, r["history"]) for j, r in runs if r["arm"] == arm]
        histories = [h for _, h in series]
        a, b = min(map(min, histories)), max(map(max, histories))
        lines.append(f'<text x="{x}" y="{y}">{arm} · {a:.3f} to {b:.3f}</text>')
        for j, h in series:
            points = " ".join(
                f"{x + 34 * k},{y + 20 + 118 * (b - v) / max(b - a, 1e-9):.2f}"
                for k, v in enumerate(h)
            )
            color = ["#087779", "#6142a8", "#c05a0c"][j]
            lines.append(
                f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>'
            )
    (DOC / "loss.svg").write_text("\n".join(lines + ["</svg>"]) + "\n")


def main():
    z = record("results.json")
    runs = [(j, r) for j, f in enumerate(record("typed-lock.json")["folds"]) for r in f["runs"]]
    curves(runs)
    lines = [
        "# Grouped catalogue comparisons",
        "",
        "Means after averaging metrics across seeds. Δ = SK8 minus row, paired 95% percentile "
        "interval for NDCG@5. Common is SK8 on the historical SK4 subset. "
        "See [definitions](README.md) and [all intervals](results.json).",
        "",
        "![Loss histories](loss.svg)",
        "",
    ]
    for task in ["full", "seen", "sparse", "absent"]:
        for kind in ["masked", "visible"]:
            rows = []
            for name, v in z[task].items():
                d = v[kind]
                delta = d.get("delta")
                diff = (
                    "—"
                    if not delta
                    else f"{delta['mean'][0]:.5f} [{delta['ci'][0][0]:.5f}, "
                    f"{delta['ci'][0][1]:.5f}]"
                )
                rows.append([name, d["n"], *d["mean"], diff])
            lines += table(
                f"{task} / {kind}", ["Arm", "n", *z["fields"][: len(d["mean"])], "Δ [95% CI]"], rows
            )
    lines += table(
        "Full queries by fold",
        ["Fold", "Arm", "Masked NDCG5", "Visible NDCG5", "Top five coverage"],
        [
            [j, k, v["masked"][0], v["visible"][0], f["full"]["coverage"].get(k, "—")]
            for j, f in enumerate(z["folds"])
            for k, v in f["full"]["means"].items()
        ],
    )
    lines += table(
        "Fitting and warm forward pass",
        [
            "Fold",
            "Arm",
            "Seed",
            "Parameters",
            "Fit s",
            "Median ms",
            "Mean training loss over epochs",
        ],
        [
            [
                j,
                r["arm"],
                r["seed"],
                r["params"],
                r["seconds"],
                z["folds"][j]["ms"][r["arm"]][r["seed"] - 8101],
                mean(r["history"]),
            ]
            for j, r in runs
        ],
    )
    lines += table(
        "Fictional demonstrations",
        [
            "Field",
            "Preparation",
            "Top occupation",
            "Neural",
            "Evidence before scaling",
            "Score",
            "Top code without context",
        ],
        [
            [
                w["field"],
                w["skills"],
                w["ranking"][0]["title"],
                w["neural"],
                w["direct"] + w["bonus"],
                w["ranking"][0]["score"],
                w["without"][0],
            ]
            for w in record("walk.json")
        ],
    )
    (DOC / "tables.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
