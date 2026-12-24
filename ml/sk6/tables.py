"""Rebuild the tables and plot using aggregate records only."""

import json

from ml.sk5.tables import table
from ml.sk6.data import DOC


def plot(z, runs):
    xml = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 680">',
        "<title>CC-SK6 mean reciprocal rank and training history</title>",
        '<rect width="960" height="680" fill="#fafbfc"/>',
        '<g font-family="sans-serif" font-size="15" fill="#142339">',
    ]

    def text(x, y, label):
        xml.append(f'<text x="{x}" y="{y}">{label}</text>')

    text(
        30,
        36,
        "CC-SK6   /   Visible source MRR    ·    509 seen occupations and 213 cold occupations",
    )
    colors = ["#126563", "#ad4b32", "#584697"]
    for i, key in enumerate(
        ["id", "generated", "A", "B", "C", "half", "GCN", "evidence", "matched", "SK4"]
    ):
        y = 80 + i * 29
        text(30, y, key)
        for j, group in enumerate(["seen", "cold"]):
            v = z[group]["full"]["metrics"][key]["mean"][0]
            x = 154 + 395 * j
            xml.append(
                f'<rect x="{x}" y="{y - 13}" width="{300 * v}" height="14" fill="{colors[j]}"/>'
            )
            text(x + 308, y, f"{v:.4f}")
    text(154, 380, "Seen    /    scale 0–1")
    text(549, 380, "Cold    /    scale 0–1")
    selected = [r for r in runs if r["arm"] == z["selected"]]
    for j, title in enumerate(["Training loss", "Development loss", "Development MRR"]):
        x = 30 + j * 312
        series = [[v[j] for v in r["curve"]] for r in selected]
        low = min(map(min, series))
        high = max(map(max, series))
        text(x, 432, f"{title}   [{low:.3f}, {high:.3f}]")
        xml.append(f'<path d="M{x} 451v145h267" stroke="#899" fill="none"/>')
        for k, s in enumerate(series):
            pts = " ".join(
                f"{x + 267 * i / 11},{596 - 145 * (v - low) / (high - low)}"
                for i, v in enumerate(s)
            )
            xml.append(
                f'<polyline points="{pts}" stroke="{colors[k]}" stroke-width="2" fill="none"/>'
            )
        text(x, 618, "Epochs 1–12")
    text(
        30, 654, "Selected half-scale model    ·    teal 6101    /    rust 6102    /    violet 6103"
    )
    (DOC / "study.svg").write_text("\n".join(xml + ["</g></svg>", ""]))


def main():
    z = json.loads((DOC / "results.json").read_bytes())
    runs = json.loads((DOC / "lock.json").read_bytes())["runs"]
    lines = [
        "# SK6 measurements",
        "",
        "[Definitions and limitations](README.md) · [All intervals and seeds](results.json)",
        "",
        "![Full source MRR and curves](study.svg)",
        "",
    ]
    for name in ["seen", "cold"]:
        group = z[name]
        full = group["full"]
        lines += table(
            name + " • visible origins",
            ["Model", *z["fields"], "Coverage"],
            [[k, *r["mean"], r["coverage"]] for k, r in full["metrics"].items()],
        )
        lines += table(
            name + " • incomplete inputs and filtered activity",
            ["Model", "Short RR", "Absent RR", "Masked RR", "Hits@5", "Hits@10"],
            [
                [
                    k,
                    r["mean"][0],
                    group["absent"]["metrics"][k]["mean"][0],
                    *group["masked"]["metrics"].get(k, {"mean": ["—"] * 3})["mean"],
                ]
                for k, r in group["short"]["metrics"].items()
            ],
        )
        lines += table(
            name + " • paired visible MRR",
            ["Contrast", "Δ", "Lower", "Upper"],
            [[k, r["mean"][0], *r["ci"][0]] for k, r in full["paired"].items()],
        )
        arms = ["A", "B", "C", "half", "GCN", "matched", "SK4"]
        lines += table(
            name + " • SOC groups",
            ["SOC", "n", *arms],
            [[k, r["n"], *[r["mrr"][a] for a in arms]] for k, r in sorted(full["groups"].items())],
        )
    lines += table(
        "Run ledger",
        ["Arm", "Seed", "Trainable", "Bytes", "Train seconds", "Dev MRR", "Warm ms"],
        [
            [
                r["arm"],
                r["seed"],
                r["params"],
                r["bytes"],
                r["seconds"],
                r["mrr"],
                z["ms"][r["arm"]][r["seed"] - 6101],
            ]
            for r in runs
        ],
    )
    lines += table(
        "Fictional pairs",
        ["Field", "Reviewed skills", "Activity", "First result", "Score", "DWA row"],
        [
            [
                p["field"],
                p["skills"],
                c["label"],
                r["title"],
                r["score"],
                (r["source"] or {}).get("source_row", "No visible match"),
            ]
            for p in z["pairs"]
            for c in p["cases"]
            for r in c["ranking"][:1]
        ],
    )
    (DOC / "tables.md").write_text("\n".join(lines))
    plot(z, runs)


if __name__ == "__main__":
    main()
