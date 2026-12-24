"""Regenerate tables and charts solely from frozen public aggregates."""

import json
from statistics import mean

from ml.sk2.source import DOC


def main():
    def read(f):
        return json.loads((DOC / (f + ".json")).read_bytes())

    lock = read("lock")
    results = read("results")
    rows = lock["runs"]
    out = [
        "# Locked comparisons",
        "",
        "Single recorded origin. Coverage is the fraction of codes appearing at least "
        "once in the first five. Times in ms are warm single-query medians averaged "
        "over runs, excluding sorting. Ablated contributions reuse joint logits.",
        "",
    ]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 1510"><rect '
        'width="100%" height="100%" fill="white"/><g fill="#153049" '
        'font-family="sans-serif" font-size="16">'
    ]

    def label(x, y, t):
        svg.append(f'<text x="{x}" y="{y}">{t}</text>')

    label(
        20,
        30,
        "Masked origin recovery   /   457 queries   /   MRR with paired-query resampling intervals",
    )
    for task in ("final", "visible"):
        out.extend(
            [
                f"## {task}",
                "",
                "Method | P@5 | R@5 | NDCG@5 | P@10 | R@10 | NDCG@10 | MRR | Coverage "
                "| ms | Joint − method MRR 95% CI",
                "---|" * 10 + "---",
            ]
        )
        for i, (name, z) in enumerate(results[task]["summary"].items()):
            lo, hi = z["joint_minus_method"]["MRR"]
            timing = f"{z['ms']:.3f}" if z["ms"] is not None else "—"
            metrics = " | ".join(
                f"{z[k]:.5f}"
                for k in ["P5", "R5", "NDCG5", "P10", "R10", "NDCG10", "MRR", "coverage"]
            )
            out.append(f"{name} | {metrics} | {timing} | [{lo:.5f}, {hi:.5f}]")
            if task == "final":
                y = 63 + 31 * i
                label(20, y, name)
                label(930, y, f"{z['MRR']:.5f}")
                color = "#00756b" if name == "joint" else "#6589aa"
                a, b = z["ci"]["MRR"]
                svg.append(
                    f'<rect x="165" y="{y - 14}" width="{z["MRR"] * 8600}" '
                    f'height="17" fill="{color}"/><path d="M{165 + a * 8600} {y - 6} '
                    f'H{165 + b * 8600}" stroke="#172b39" stroke-width="2"/>'
                )
        out.append("")
    out.extend(
        [
            "## Training ledger",
            "",
            "Design | Arm | Seed | Queries | Active scalars | Epoch | Validation MRR "
            "| Fit seconds | Bytes",
            "---|" * 8 + "---",
        ]
    )
    for r in rows:
        out.append(
            "{design} | {arm} | {seed} | {queries} | {parameters} | {epoch} | "
            "{mrr:.5f} | {seconds:.3f} | {bytes}".format(**r)
        )
    label(
        20,
        465,
        "Training loss (left) and validation MRR (right)   /   14 epochs   /   peak MRR at right",
    )
    label(
        20,
        493,
        "Seed 42 screen followed by three-seed means. Each sparkline spans zero to "
        "its own maximum.",
    )
    series = [(r["design"], [r]) for r in rows[:11]]
    for name in ("reference", "joint", "gcn", "gmf", "free", "randomized"):
        series.append(
            (
                name + " ×3",
                [
                    r
                    for r in rows
                    if r["arm"] == name and r["design"] in ("reference", lock["winner"])
                ],
            )
        )
    for i, (name, group) in enumerate(series):
        y = 547 + 57 * i
        label(20, y - 12, name)
        for k, x, c in [(0, 170, "#875128"), (1, 565, "#006a66")]:
            vals = [mean(r["curve"][epoch][k] for r in group) for epoch in range(14)]
            points = " ".join(
                f"{x + 24 * t},{y - 39 * v / max(vals):.2f}" for t, v in enumerate(vals)
            )
            svg.append(
                f'<path d="M{x} {y} h312" stroke="#bdccd6"/><polyline '
                f'points="{points}" stroke="{c}" stroke-width="2.5" fill="none"/>'
            )
            if k:
                label(930, y - 12, f"{max(vals):.5f}")
    svg.append("</g></svg>")
    (DOC / "comparison.svg").write_text("\n".join(svg) + "\n")
    out.extend(
        [
            "",
            "## Fictional API examples",
            "",
            "Top occupation with count of matching published facts. The columns use "
            "different training graphs. A single observation may recur across "
            "suggested occupations.",
            "",
            "Profile | Encoded | Frozen SK1 | Locked SK2 | Top-five fact counts SK1 → SK2",
            "---|---|---|---|---",
        ]
    )
    for name, c in read("cases").items():
        if "SK2" not in c:
            continue

        def top(k, c=c):
            z = c[k]["top"][0]
            return z["title"] + f" ({len(z['facts'])})"

        def count(k, c=c):
            return sum(len(s["facts"]) for s in c[k]["top"])

        out.append(
            f"{name} | {len(c['encoded'])} | {top('SK1')} | {top('SK2')} | "
            f"{count('SK1')} → {count('SK2')}"
        )
    (DOC / "tables.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
