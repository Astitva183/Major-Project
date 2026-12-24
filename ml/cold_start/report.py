"""Regenerate CC-OC1 tables and figures from published aggregates alone."""

import json
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[2] / "docs/cold_start"
ARMS = (
    "graph",
    "randomized",
    "description",
    "title",
    "degree",
    "population",
    "swap601",
    "swap602",
    "swap603",
)


def tables(a):
    s = a["summary"]
    lines = [
        "# CC-OC1 · exploratory development validation",
        "",
        "[Method and interpretation](README.md) · [Locked plan](protocol.md) · [Source "
        "numbers](aggregate.json)",
        "",
        "Intervals are paired across methods using the same student draws. Higher NDCG "
        "and lower errors are better. Randomized averages three swaps at the metric "
        "level. Population uses the real model averaged over training inputs.",
        "",
    ]

    def table(names, rows):
        lines.extend([" | ".join(names), " | ".join(["---"] * len(names))])
        lines.extend(" | ".join(map(str, row)) for row in rows)
        lines.append("")

    metrics = ["NDCG@3", "NDCG@5", "MAE", "RMSE"]
    for title, key, mode in [
        ("Mean and student bootstrap 95% CI", "estimates", "student"),
        ("Graph minus control · paired student 95% CI", "paired", "student"),
        ("Graph minus control · paired student and fold sensitivity 95% CI", "paired", "crossed"),
    ]:
        lines.extend(["## " + title, ""])
        table(
            ["Method", *metrics],
            (
                [name, *(f"{x:.5f} [{lo:.5f}, {hi:.5f}]" for x, lo, hi in s[key][name][mode])]
                for name in ARMS
                if name in s[key]
            ),
        )
    lines.extend(
        [
            "## Cost",
            "",
            f"{a['machine']} CPU, one thread, Python {a['python']}, PyTorch {a['torch']}, "
            f"NumPy {a['numpy']}. Loop through bootstrap took {a['elapsed']:.3f} s after "
            f"public inputs and encoding. Each fit used 50 steps. Batch timing is the "
            f"median of fit medians for 43 students × 8 occupations including expected "
            f"rating, excluding preprocessing and ranking. Population and randomized "
            f"summaries have no separate fits.",
            "",
        ]
    )
    costs = []
    for name in ARMS:
        runs = [r for r in a["records"] if r["arm"] == name]
        if runs:
            costs.append(
                [
                    name,
                    len(runs),
                    f"{sum(r['seconds'] for r in runs):.3f}",
                    f"{median(r['ms'] for r in runs):.4f}",
                    *(f"{mean(r['curve'][i] for r in runs):.6f}" for i in (0, -1)),
                ]
            )
    table(
        ["Arm", "Fits", "Fit total (s)", "Batch (ms)", "Mean loss before step 1", "Before step 50"],
        costs,
    )
    lines.extend(
        [
            "## Occupation blocks",
            "",
            "Each fold has 8,160 possible training ratings and 344 possible validation "
            "ratings. All 43 students contribute to both errors in each fold. NDCG "
            "requires five observations and positive ideal gain. No bootstrap replicate "
            "was omitted.",
            "",
        ]
    )
    table(
        ["Fold", "Train observed", "Validation observed", "NDCG students", "Unseen O*NET codes"],
        (
            [
                d["fold"],
                d["train_ratings"],
                d["observed"],
                s["eligible"][i][1],
                ", ".join(d["held"]),
            ]
            for i, d in enumerate(a["assignments"])
        ),
    )
    for i in range(6):
        lines.extend([f"### Fold {i + 1}", ""])
        table(
            ["Method", *metrics],
            ([name, *(f"{x:.5f}" for x in s["fold_means"][name][i])] for name in ARMS),
        )
    lines.extend(["## Fictional spatial input · fold 1 · graph seed 17", ""])
    table(
        ["Rank", "Code", "Occupation", "Expected interest"],
        (
            [i, code, title, f"{y:.6f}"]
            for i, (code, title, y) in enumerate(a["trace"]["ranking"], 1)
        ),
    )
    return "\n".join(lines)


def figure(a):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 710" '
        'role="img"><title>Development validation, graph contrasts and training '
        'curves</title><rect width="840" height="710" fill="white"/><g '
        'font-family="sans-serif" fill="#17304b">'
    ]

    def label(x, y, value, size=14):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}">{value}</text>')

    def line(x, y, u, v, color, width=1):
        parts.append(f'<path d="M{x} {y} L{u} {v}" stroke="{color}" stroke-width="{width}"/>')

    label(24, 32, "Real graph minus control · development NDCG@5", 22)
    label(
        24,
        57,
        "95% paired student intervals across six blocks. Positive favors graph. Gold marks +0.020.",
    )

    def pos(d):
        return round(420 + 2200 * d, 2)

    for d in [-0.1, -0.05, 0, 0.02, 0.05, 0.1]:
        line(
            pos(d), 78, pos(d), 342, "#b97600" if d == 0.02 else "#243959" if d == 0 else "#dae3ee"
        )
        label(pos(d) - 16, 361, f"{d:.2f}", 12)
    for i, name in enumerate(ARMS[1:]):
        y = 96 + i * 33
        x, lo, hi = a["summary"]["paired"][name]["student"][1]
        label(24, y + 5, name)
        line(pos(lo), y, pos(hi), y, "#087068", 3)
        parts.append(f'<circle cx="{pos(x)}" cy="{y}" r="6" fill="#17304b"/>')
        label(735, y + 5, f"{x:+.5f}")
    label(24, 412, "Training objective · 18 fits per arm and swap", 22)
    label(24, 436, "Mean before each update. No validation selection. Vertical axis truncated.")
    records = a["records"]
    bottom = min(min(r["curve"]) for r in records) - 0.01
    top = max(max(r["curve"]) for r in records) + 0.01

    def height(y):
        return round(650 - 190 * (y - bottom) / (top - bottom), 2)

    for i in range(5):
        y = bottom + (top - bottom) * i / 4
        line(84, height(y), 574, height(y), "#dae3ee")
        label(24, height(y) + 4, f"{y:.3f}")
    for i in (1, 10, 20, 30, 40, 50):
        label(74 + 10 * i, 675, i)
    for i, (name, color) in enumerate(
        zip(ARMS, ["#087068", "#6352aa", "#b14326", "#2462b9", "#ad6800"], strict=False)
    ):
        runs = [
            r["curve"]
            for r in records
            if (r["arm"].startswith("swap") if name == "randomized" else r["arm"] == name)
        ]
        coords = " ".join(
            f"{84 + 10 * j},{height(mean(vals))}" for j, vals in enumerate(zip(*runs, strict=True))
        )
        dash = ' stroke-dasharray="5 3"' if i % 2 else ""
        parts.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="2.5" fill="none"{dash}/>'
        )
        line(610, 490 + i * 29, 650, 490 + i * 29, color, 3)
        label(660, 495 + i * 29, name)
    label(
        24,
        700,
        "Randomized pools 54 fits (18 per swap). Training loss does not measure "
        "unseen-job accuracy.",
        13,
    )
    return "\n".join([*parts, "</g></svg>", ""])


if __name__ == "__main__":
    run = json.loads((ROOT / "aggregate.json").read_text())
    (ROOT / "results.md").write_text(tables(run))
    (ROOT / "comparison.svg").write_text(figure(run))
