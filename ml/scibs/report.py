"""Equal student weighting and deterministic bootstrap intervals for interest prediction."""

import math
from statistics import fmean, median
from time import perf_counter_ns

import torch

from evaluation.metrics import interval
from ml.scibs.exploratory import NOTICE
from ml.scibs.mapping import FEATURES, require
from ml.scibs.models import tensors

METRICS = ("ndcg@5", "ndcg@10", "mae", "rmse", "latency_ms")


def student(predicted, actual):
    # Columns in SOC order provide a fixed, outcome-independent tiebreak.
    pairs = [(p, r) for p, r in zip(predicted, actual, strict=True) if math.isfinite(r)]
    if not pairs:
        return {}
    require(all(math.isfinite(p) for p, _ in pairs))
    errors = [abs(p - r) for p, r in pairs]
    scores = {"mae": fmean(errors), "rmse": math.sqrt(fmean(v * v for v in errors))}
    ranked = sorted(pairs, key=lambda t: -t[0])
    ideal = sorted(pairs, key=lambda t: -t[1])
    for k in (5, 10):

        def dcg(items, k=k):
            return sum((v - 1) / math.log2(i + 2) for i, (_, v) in enumerate(items[:k]))

        if len(pairs) >= k and dcg(ideal) > 0:
            scores[f"ndcg@{k}"] = dcg(ranked) / dcg(ideal)
    return scores


@torch.inference_mode()
def evaluate(methods, test):
    x, y = tensors(test)
    result = {}
    paired = {}
    comparisons = {}
    for name, predict in methods.items():
        predict(x[:1])
        rows = []
        for features, actual in zip(x, y, strict=True):
            raw = features.unsqueeze(0)
            times = []
            for _ in range(5):
                start = perf_counter_ns()
                values = predict(raw)[0].tolist()
                times.append((perf_counter_ns() - start) / 1e6)
            scores = student(values, actual.tolist())
            rows.append(dict(scores, latency_ms=median(times)))
        result[name] = {k: interval(r.get(k) for r in rows) for k in METRICS}
        if name in ("ridge", "fusion"):
            comparisons[name] = rows
    if len(comparisons) == 2:
        paired = {
            k: interval(
                a[k] - b[k]
                for a, b in zip(comparisons["fusion"], comparisons["ridge"], strict=True)
                if k in a and k in b
            )
            for k in METRICS[:-1]
        }
    return dict(
        students=len(x), observed=int(y.isfinite().sum()), methods=result, fusion_minus_ridge=paired
    )


def study_details(result):
    qa, meta = result["qa"], result["frozen"]
    hp = meta["selection"]
    jobs = meta["jobs"]
    slots = jobs * result["students"]
    lines = [
        "## Cohort and missingness",
        f"{qa['rows']} records, {qa['unique_ids']} distinct respondent IDs, "
        f"{qa['duplicate_ids']} repeated IDs and {qa['duplicate_vectors']} duplicate vectors.",
        f"Training, validation and test students numbered {meta['training']}, "
        f"{meta['validation']} and {result['students']} respectively. "
        f"Across {jobs} retained occupations the test set had {slots - result['observed']} "
        f"unanswered ratings out of {slots} possible.",
        "",
        "| Self-concept | Missing | Min | Median | Max | Mean | Population SD |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in FEATURES:
        col = qa["features"][name]
        stats = col["stats"]
        values = [f"{v:.3f}" for v in stats] if stats else ["—"] * 5
        lines.append(f"| {name} | {col['missing']} | " + " | ".join(values) + " |")
    counts = qa["ratings"]
    lines.extend(
        [
            "",
            f"All {len(qa['by_item'])} survey occupations, before mapping exclusions",
            "",
            "| Rating | 1 | 2 | 3 | 4 | 5 | Missing |",
            "|---|---:|---:|---:|---:|---:|---:|",
            "| Count | "
            + " | ".join(str(counts[k]) for k in ("1", "2", "3", "4", "5", "missing"))
            + " |",
            "",
            "## Model selection",
            f"Seed {hp['seed']}. Training students supplied feature means, scales and occupation "
            "means. Ridge used validation MSE. Neural checkpoints and the fusion weight used "
            "validation ordinal binary cross-entropy.",
            f"Selected ridge penalty {hp['ridge_penalty']:g}. "
            f"Fusion applied {hp['alpha']:g} to GCN logits and {1 - hp['alpha']:g} to GMF logits.",
            "",
            "| Model | Epoch | Training loss | Validation loss |",
            "|---|---:|---:|---:|",
        ]
    )
    for name in ("gcn", "gmf"):
        epoch = hp[name]["epoch"]
        training, validation = hp[name]["curve"][epoch - 1]
        lines.append(f"| {name.upper()} | {epoch} | {training:.5f} | {validation:.5f} |")
    lines.extend(["", "![Training and validation losses](curves.svg)", "", "## Test results", ""])
    return lines


def report(result):
    lines = [
        "# Held-out SCIBS interest prediction",
        *(
            [
                NOTICE,
                result["frozen"]["study"]["basis"],
                result["frozen"]["study"]["review"],
                f"Collapsed {result['qa']['collapsed']} repeated model vectors before splitting.",
            ]
            if "study" in result["frozen"]
            else []
        ),
        "",
        *study_details(result),
        f"{result['students']} students, {result['observed']} observed mapped ratings.",
        "Student means with 95% bootstrap intervals and contributing counts. "
        "Higher NDCG and lower error and latency are preferable.",
        "",
        "| Method | " + " | ".join(METRICS) + " |",
        "|---|" + "---|" * len(METRICS),
    ]

    def cell(stat):
        ci = stat["ci95"]
        if not stat["n"]:
            return "undefined"
        bounds = f"[{ci[0]:.4f}, {ci[1]:.4f}]" if ci else "CI unavailable"
        return f"{stat['mean']:.4f} {bounds} (n={stat['n']})"

    for name, stats in result["methods"].items():
        lines.append("| " + name + " | " + " | ".join(cell(stats[k]) for k in METRICS) + " |")
    if result["fusion_minus_ridge"]:
        lines.append(
            "| Fusion minus ridge (paired) | "
            + " | ".join(cell(result["fusion_minus_ridge"][k]) for k in METRICS[:-1])
            + " | — |"
        )
    lines.extend(
        [
            "",
            "![Test means by method](comparison.svg)",
            "",
            "NDCG uses rating minus one as gain and omits students with fewer than K observed "
            "items or zero ideal gain. MAE and RMSE are averaged across students. Latency is "
            "the student mean of five-call medians. Intervals resample students and are "
            "conditional on the selected checkpoint and split.",
            "",
        ]
    )
    lines.append(
        "\nSelf-reported interest in a restricted mapped panel only. "
        "No career suitability inference. Missing ratings, mapping exclusions and "
        "a single split limit interpretation. Latencies reflect local warm CPU scoring."
    )
    return ("\n".join(lines) + "\n").encode()


def chart(info, result=None, *, exploratory=False):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="1080" '
        'font-family="sans-serif" font-size="15" fill="#173549">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]

    def label(x, y, text):
        svg.append(f'<text x="{x}" y="{y}">{text}</text>')

    if result is None:
        label(30, 32, "Ordinal BCE by epoch · Train (teal) and validation (orange)")
        for j, kind in enumerate(("gcn", "gmf")):
            top = 110 + 450 * j
            data = info[kind]["curve"]
            ceiling = max(map(max, data)) or 1
            label(30, top - 25, f"{kind.upper()} · Selected epoch {info[kind]['epoch']}")
            label(20, top + 6, f"{ceiling:.3f}")
            label(40, top + 350, "0")
            label(80, top + 375, f"Epoch 1 to {len(data)}")
            svg.append(f'<path d="M80 {top}v350h700" fill="none" stroke="#173549"/>')
            for series, color in zip(zip(*data, strict=True), ("#007969", "#b45119"), strict=True):
                pts = " ".join(
                    f"{80 + i * 700 / max(len(data) - 1, 1)},{top + 350 * (1 - v / ceiling)}"
                    for i, v in enumerate(series)
                )
                svg.append(
                    f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3"/>'
                )
    else:
        label(30, 30, "SCIBS · Test student means and 95% bootstrap intervals")
        for j, key in enumerate(METRICS):
            y = 70 + j * 198
            label(30, y, key + " · " + ("higher is better" if j < 2 else "lower is better"))
            stats = {m: v[key] for m, v in result["methods"].items()}
            limit = max((s["ci95"] or [s["mean"] or 0])[-1] for s in stats.values())
            scale = 1 if j < 2 else (limit or 1)
            for name, stat in stats.items():
                value = stat["mean"]
                y += 29
                label(30, y, name)
                label(670, y, "undefined" if value is None else f"{value:.5f}")
                w = 510 * (value or 0) / scale
                svg.append(f'<rect x="140" y="{y - 13}" width="{w}" height="15" fill="#007969"/>')
                if stat["ci95"]:
                    lo, hi = [140 + 510 * v / scale for v in stat["ci95"]]
                    svg.append(
                        f'<path d="M{lo} {y - 12}v12m0 -6H{hi}m0 -6v12" '
                        'stroke="#16293f" stroke-width="2.5"/>'
                    )
    if exploratory:
        label(30, 1060, NOTICE + " · Interest prediction only")
    return ("\n".join(svg) + "</svg>").encode()
