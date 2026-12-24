"""Regenerate submission tables and figure from archived measurements alone."""

import json

from ml.sk5.tables import table
from ml.sk7.data import DOC


def plot(z, runs):
    xml = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 630">',
        "<title>Strict occupation retrieval and model C learning curves</title>",
        '<rect width="960" height="630" fill="#fbfbfa"/>',
        '<g font-family="sans-serif" font-size="15" fill="#142339">',
    ]

    def text(x, y, label):
        xml.append(f'<text x="{x}" y="{y}">{label}</text>')

    text(
        30,
        35,
        "Strict source MRR    /    136 origins, 920 candidates    /    95% paired origin bootstrap",
    )
    colors = ["#126563", "#ad4b32", "#584697"]
    for i, key in enumerate(
        ["C", "D", "shared", "GCN", "evidence", "direct", "shuffle", "gcn", "gmf", "MiniLM"]
    ):
        y = 70 + i * 26
        v = z["strict"]["full"]["metrics"][key]
        text(30, y, key)
        width = v["mean"][0] * 680
        lo, hi = v["ci"][0]
        xml.append(f'<rect x="150" y="{y - 12}" width="{width}" height="14" fill="#448885"/>')
        xml.append(
            f'<path d="M{150 + 680 * lo} {y - 5}H{150 + 680 * hi}" stroke="#123" stroke-width="3"/>'
        )
        text(745, y, format(v["mean"][0], ".5f"))
    text(
        30,
        343,
        "MRR scale 0–1    /    GCN includes evidence, lowercase gcn and gmf are neural only",
    )
    selected = [r for r in runs if r["arm"] == z["selected"]]
    for j, title in enumerate(["Training loss", "Development loss", "Development MRR"]):
        x = 30 + j * 312
        series = [[v[j] for v in r["curve"]] for r in selected]
        low = min(map(min, series))
        high = max(map(max, series))
        text(x, 386, f"{title}   [{low:.3f}, {high:.3f}]")
        xml.append(f'<path d="M{x} 405v145h267" stroke="#899" fill="none"/>')
        for k, s in enumerate(series):
            pts = " ".join(
                f"{x + 267 * i / 11},{550 - 145 * (v - low) / (high - low)}"
                for i, v in enumerate(s)
            )
            xml.append(
                f'<polyline points="{pts}" fill="none" stroke="{colors[k]}" stroke-width="2"/>'
            )
        text(x, 570, "Epochs 1–12")
    text(30, 603, "Model C    ·    teal 7101    /    rust 7102    /    violet 7103")
    (DOC / "study.svg").write_text("\n".join(xml + ["</g></svg>", ""]))


def main():
    z, lock, w, split = [
        json.loads((DOC / f"{k}.json").read_bytes()) for k in ["results", "lock", "walk", "split"]
    ]
    lines = [
        "# SK7 occupational retrieval",
        "",
        "[Methods and limitations](README.md) · [Intervals and seeds](results.json)",
        "",
        "![Measured curves](study.svg)",
        "",
    ]
    for label in ["seen", "visible", "strict"]:
        group = z[label]
        f = group["full"]
        lines += table(
            f"{label} · {group['n']} queries, {group['candidates']} candidates",
            ["Arm", *z["fields"], "Coverage", "Δ MRR C minus arm [95%]"],
            [
                [name, *v["mean"], v["coverage"], "—" if name == "C" else delta(f["paired"][name])]
                for name, v in f["metrics"].items()
            ],
        )
        lines += table(
            label + " · incomplete inputs and hidden DWA",
            ["Arm", "One skill MRR", "No context MRR", "Masked MRR", "Hits@5", "Hits@10"],
            [
                [
                    name,
                    v["mean"][0],
                    group["absent"]["metrics"][name]["mean"][0],
                    *group["masked"]["metrics"].get(name, {"mean": ["—"] * 3})["mean"],
                ]
                for name, v in group["short"]["metrics"].items()
            ],
        )
        lines += table(
            label + " · major SOC groups",
            ["SOC", "n", "C", "GCN", "Evidence", "Direct"],
            [
                [soc, v["n"], *[v["mrr"][arm] for arm in ["C", "GCN", "evidence", "direct"]]]
                for soc, v in f["soc"].items()
            ],
        )
    lines += table(
        "Coverage by origin split",
        ["Split", "All", "Eligible", "Partial", "No usable links", "Novel terms", "Missing links"],
        [
            [
                k,
                v["total"],
                v["counts"]["supported"],
                v["counts"].get("partial", 0),
                v["counts"].get("none", 0),
                v["novel"],
                v["missingLinks"],
            ]
            for k, v in split["coverage"].items()
        ],
    )
    lines += table(
        "Training and warm inference on graph-visible panel",
        ["Arm", "Seed", "Params", "Bytes", "Training seconds", "Median ms"],
        [
            [
                r["arm"],
                r["seed"],
                r["params"],
                r["bytes"],
                r["seconds"],
                z["visible"]["latency"][r["arm"]][r["seed"] - 7101],
            ]
            for r in lock["runs"]
        ],
    )
    lines += table(
        "Strict and external traces",
        ["Code", "Title", "Supported links", "Panel", "Score", "Rank"],
        [
            [r["code"], r["title"], len(r["observations"]), r["candidates"], r["score"], r["rank"]]
            for r in w["records"]
        ],
    )
    lines += table(
        "Fictional diagnostics on expanded panel",
        [
            "Field",
            "Skills submitted",
            "Omitted",
            "Activity",
            "First title",
            "DWA row",
            "Best external rank",
        ],
        [
            [
                p["field"],
                p["skills"],
                ", ".join(p["excluded"]) or "—",
                c["activity"],
                r["title"],
                r["activity"][1] if r["activity"] else "—",
                min(c["external"].values()),
            ]
            for p in w["pairs"]
            for c in p["cases"]
            for r in c["ranking"][:1]
        ],
    )
    (DOC / "tables.md").write_text("\n".join(lines))
    plot(z, lock["runs"])


def delta(row):
    lo, hi = row["ci"][0]
    return f"{row['mean'][0]:.5f} [{lo:.5f}, {hi:.5f}]"


if __name__ == "__main__":
    main()
