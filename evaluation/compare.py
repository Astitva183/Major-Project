"""Frozen candidate comparisons. No student-level outputs or calls to hosted services."""

import argparse
import math
from collections import Counter, defaultdict
from statistics import median
from time import perf_counter

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.embeddings import local_encoder, read_index
from backend.app.services.graph_service import graph_from_snapshot
from backend.app.services.ranking.baseline import lexical_order, profile_inputs
from backend.app.services.ranking.graph import GraphIndex, graph_order
from evaluation.cold_start import cohorts
from evaluation.metrics import aggregate, interval, scores, write_report
from ml.prepare_dataset import development_summary, load_dataset, summarize

KS = (5, 10)


def rates(train):
    totals, yes = Counter(), Counter()
    for r in train:
        for j in r.judgments:
            totals[j.occupation_id] += 1
            yes[j.occupation_id] += j.relevant
    return {c: yes[c] / totals[c] for c in totals}


def ordered(pool, values):
    if len(values) != len(pool) or not all(math.isfinite(x) for x in values):
        raise ValueError("Incomplete scores")
    return [
        c for v, c in sorted(zip(values, pool, strict=True), key=lambda pair: (-pair[0], pair[1]))
    ]


def public_methods(snapshot, index, embeddings, encoder, prior):
    def lexical(profile, pool):
        supplied, _, notices = profile_inputs(profile)
        rows, _, _, ready = lexical_order(
            snapshot, supplied, notices, {s.name: s.canonical_element_id for s in profile.skills}
        )
        return (
            [r.occupation.occupation_id for r in rows if r.occupation.occupation_id in pool]
            if ready
            else []
        )

    def graph(profile, pool, semantic=False):
        rows, _ = graph_order(
            profile,
            snapshot,
            index,
            embedding_index=embeddings if semantic else None,
            encoder=encoder,
        )
        return [r.occupation.occupation_id for r in rows if r.occupation.occupation_id in pool]

    return {
        "train_item_rate": lambda _, pool: ordered(pool, [prior[c] for c in pool]),
        "lexical": lexical,
        "graph": graph,
        "semantic_graph": lambda p, pool: graph(p, pool, True),
    }


def learned(directory, study, groups, seen, encoder):
    import torch

    from ml.export_graph import load_graph
    from ml.features import profile_features
    from ml.infer import load_checkpoint

    graph = load_graph()
    model, manifest = load_checkpoint(directory, graph)
    if manifest["dataset"] != development_summary(study, groups) or manifest[
        "train_seen_items"
    ] != list(seen):
        raise ValueError("Development fingerprint mismatch")
    lookup = {c: i for i, c in enumerate(graph.occupation_ids)}
    with torch.no_grad():
        careers = model.gcn.career_embeddings(graph)

    @torch.no_grad()
    def rank(profile, pool, method):
        features = profile_features(profile, encoder)
        if not features[-3:].any():
            return []
        inputs = features.expand(len(pool), -1), torch.tensor([lookup[c] for c in pool])
        if method == "gmf":
            logits = model.gmf(*inputs)
        else:
            network = model.gcn if method == "gcn" else model
            logits = network(*inputs, graph, careers)
        return ordered(pool, logits.tolist())

    methods = {
        name: (lambda p, pool, m=name: rank(p, pool, m)) for name in ("gcn", "gmf", "fusion")
    }
    return methods, {
        k: manifest[k]
        for k in (
            "model_schema",
            "profile_schema",
            "weights_sha256",
            "training",
            "alpha",
            "graph",
            "checkpoints",
            "torch",
            "torch_geometric",
        )
    }


def evaluate(records, methods, catalogue_size):
    observations = defaultdict(lambda: defaultdict(list))
    pools = defaultdict(set)
    counts = Counter()
    for record in records:
        labels = {j.occupation_id: j.relevant for j in record.judgments}
        pool = tuple(sorted(labels))
        if len(pool) < max(KS) or set(labels.values()) != {0, 1}:
            raise ValueError("Insufficient reviewed pool")
        groups = list(cohorts(record.profile))
        for group in groups:
            pools[group].update(pool)
            counts[group] += len(pool)
        for name, method in methods.items():
            start = perf_counter()
            order = method(record.profile, pool)
            elapsed = (perf_counter() - start) * 1000
            row = {**scores(order, labels, KS), "latency_ms": elapsed}
            for group in groups:
                observations[group][name].append((row, order))
    report = {}
    for group, results in observations.items():
        comparison = {}
        baseline = results["train_item_rate"]
        for name, rows in results.items():
            values = [row for row, _ in rows]
            latency = sorted(row["latency_ms"] for row in values)
            coverage = {}
            for k in KS:
                distinct = len({c for _, order in rows for c in order[:k]})
                coverage[k] = {
                    "unique": distinct,
                    "catalogue": distinct / catalogue_size,
                    "judged_union": distinct / len(pools[group]),
                }
            comparison[name] = {
                "metrics": aggregate(values),
                "coverage": coverage,
                "median_ms": median(latency),
                "p95_ms": latency[math.ceil(0.95 * len(latency)) - 1],
                "paired_ndcg@5_minus_prior": interval(
                    [
                        a["ndcg@5"] - b["ndcg@5"]
                        for (a, _), (b, _) in zip(rows, baseline, strict=True)
                    ]
                ),
            }
        contrasts = {}
        for left, right in (("semantic_graph", "graph"), ("fusion", "gcn"), ("fusion", "gmf")):
            if left in results and right in results:
                contrasts[left + " minus " + right] = interval(
                    [
                        a["ndcg@5"] - b["ndcg@5"]
                        for (a, _), (b, _) in zip(results[left], results[right], strict=True)
                    ]
                )
        report[group] = {
            "paired_ablation_ndcg@5": contrasts,
            "students": len(baseline),
            "judgments": counts[group],
            "distinct_candidates": len(pools[group]),
            "methods": comparison,
        }
    return report


def contrast_table(data):
    rows = ["", "| Paired NDCG@5 difference | n | Mean | 95% CI |", "|---|---|---|---|"]
    contrasts = {
        f"{name} minus train_item_rate": result["paired_ndcg@5_minus_prior"]
        for name, result in data["methods"].items()
        if name != "train_item_rate"
    }
    for name, estimate in (data["paired_ablation_ndcg@5"] | contrasts).items():
        bounds = estimate["ci95"]
        ci = f"[{bounds[0]:.4f}, {bounds[1]:.4f}]" if bounds else "Unavailable"
        rows.append(f"| {name} | {estimate['n']} | {estimate['mean']:.4f} | {ci} |")
    return rows


def table(report):
    split = report["split"]
    dataset = report["dataset"]
    missing = dataset["missing"][split]
    out = [
        "# Ranking on reviewed candidates",
        "",
        f"{split} · {dataset['panel_size']} panel careers · "
        f"{missing['skip']} skipped · {missing['unsure']} unsure",
        "",
        f"Dataset SHA-256 `{dataset['dataset_sha256']}`",
        "",
        "Equal weight per student, including abstentions. Paired intervals use "
        "whole-student percentile bootstrap resampling.",
    ]
    excluded = dataset["excluded_by_reason"]
    if excluded is not None:
        out += ["", "## Study exclusions", "", "| Reason | Students |", "|---|---|"]
        out += [f"| {key} | {value} |" for key, value in excluded.items()]
    for group, data in report["cohorts"].items():
        out.extend(["", f"## {group} (n={data['students']})", ""])
        out += [f"{data['judgments']} judgments across {data['distinct_candidates']} careers", ""]
        keys = [f"{metric}@{k}" for k in KS for metric in ("precision", "recall", "ndcg")] + [
            "mrr",
            "abstention",
        ]
        out += [
            "| method | " + " | ".join(keys) + " | catalogue@10 | median ms | p95 ms |",
            "|" + "---|" * (len(keys) + 4),
        ]
        for name, result in data["methods"].items():
            nums = [result["metrics"][key]["mean"] for key in keys] + [
                result["coverage"][10]["catalogue"],
                result["median_ms"],
                result["p95_ms"],
            ]
            out.append("| " + name + " | " + " | ".join(f"{x:.4f}" for x in nums) + " |")
        out.extend(contrast_table(data))
        out.extend(["", "NDCG@5 · each block represents approximately 0.02", "", "```text"])
        for name, result in data["methods"].items():
            value = result["metrics"]["ndcg@5"]["mean"]
            out.append(f"{name:18} {'█' * round(50 * value)} {value:.4f}")
        out.append("```")
    return "\n".join(out)


def run(args):
    settings = get_settings()
    snapshot = CatalogueRepository(settings.catalogue_path).snapshot()
    study, groups, seen = load_dataset(
        args.dataset,
        args.study,
        snapshot.generation,
        snapshot.offsets,
        development=not args.held_out,
    )
    if not study.release_sha256:
        raise ValueError("Use the reviewed, frozen release")
    index = GraphIndex.build(graph_from_snapshot(snapshot))
    embeddings = read_index(index.graph, settings.embedding_path)
    encoder = local_encoder()
    methods = public_methods(snapshot, index, embeddings, encoder, rates(groups["train"]))
    model = None
    if args.artifact_dir:
        extra, model = learned(args.artifact_dir, study, groups, seen, encoder)
        methods.update(extra)
    split = "test" if args.held_out else "validation"
    report = {
        "split": split,
        "dataset": summarize(study, groups),
        "ks": KS,
        "catalogue_size": len(snapshot.offsets),
        "embeddings": embeddings.metadata,
        "model": model,
        "methods_version": "item-rate-v1, lexical-v2, graph-v1, semantic-graph-v1",
        "cohorts": evaluate(groups[split], methods, len(snapshot.offsets)),
        "limitations": (
            "Student macro averages on explicitly judged train-observed careers. Missing "
            "slots score zero. Public orders are restricted before display truncation. No "
            "unseen-career or eligibility inference. Overlapping cohorts. Single process "
            "timings exclude setup and cached graph projection. Coverage is descriptive. "
        ),
    }
    write_report(args.output, report, table(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("dataset", "study", "output"):
        parser.add_argument("--" + flag, required=True)
    parser.add_argument("--artifact-dir")
    parser.add_argument("--held-out", action="store_true")
    try:
        run(parser.parse_args())
    except (ValueError, KeyError, OSError, RuntimeError, ImportError, TypeError):
        parser.error("Check study, split, pool, model dependencies and new results path.")


if __name__ == "__main__":
    main()
