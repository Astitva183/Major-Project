"""Offline GCN/GMF experiment; requires independently split, permissioned labels."""

import argparse
import json
import tempfile

import torch
import torch_geometric

from backend.app.core.config import PROJECT_ROOT
from ml.experiment import (
    compare,
    cosine_baseline,
    fit,
    item_rates,
    predict,
    prepare,
    ranking_metrics,
)
from ml.export_graph import NODE_DIM, load_graph
from ml.features import PROFILE_DIM, PROFILE_SCHEMA
from ml.models.gcn_ranker import GCNRanker
from ml.models.gmf import GMF
from ml.prepare_dataset import DataError, load_dataset, root_path, sha256, summarize

MODEL_SCHEMA = "public-gcn-profile-gmf-v1"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("dataset", "study", "output"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    output = root_path(args.output)
    if not output.is_relative_to(PROJECT_ROOT / "artifacts") or output.exists():
        parser.error("Choose a new output directory within artifacts/")
    if not (
        1 <= args.epochs <= 1000
        and 1 <= args.batch_size <= 4096
        and 0 < args.lr <= 1
        and 0 <= args.seed < 2**32
    ):
        parser.error("Invalid training hyperparameters")
    graph = load_graph()
    try:
        study, groups, seen = load_dataset(
            args.dataset,
            args.study,
            graph.metadata["catalogue_generation"],
            graph.occupation_ids,
            development=True,
        )
        train, validation = (prepare(groups[s], graph) for s in ("train", "validation"))
    except DataError as exc:
        parser.error(str(exc))
    rates = item_rates(train, len(graph.occupation_ids))
    baseline = {
        "train_item_relevance": ranking_metrics(rates[validation.items], validation),
        "public_concept_cosine": ranking_metrics(cosine_baseline(validation, graph), validation),
    }
    torch.manual_seed(args.seed)
    gcn = GCNRanker(NODE_DIM, PROFILE_DIM)
    gmf = GMF(PROFILE_DIM, len(graph.occupation_ids))
    config = dict(epochs=args.epochs, batch_size=args.batch_size, lr=args.lr, seed=args.seed)
    checkpoints = {
        name: fit(model, train, validation, graph, **config)
        for name, model in (("gcn", gcn), ("gmf", gmf))
    }
    a, b = predict(gcn, validation, graph), predict(gmf, validation, graph)
    loss = torch.nn.functional.binary_cross_entropy_with_logits
    alpha = min(
        (0.0, 0.25, 0.5, 0.75, 1.0),
        key=lambda w: float(loss(w * a + (1 - w) * b, validation.labels)),
    )
    manifest = {
        "model_schema": MODEL_SCHEMA,
        "profile_schema": PROFILE_SCHEMA,
        "graph": graph.metadata,
        "dataset": summarize(study, groups),
        "training": config,
        "checkpoints": checkpoints,
        "torch": torch.__version__,
        "torch_geometric": torch_geometric.__version__,
        "alpha": alpha,
        "train_seen_items": list(seen),
        "item_rates": rates.tolist(),
        "validation_baselines_before_training": baseline,
        "validation": compare(gcn, gmf, validation, graph, rates, alpha),
        "status": "experimental_not_independently_evaluated",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        from pathlib import Path

        folder = Path(temp) / "run"
        folder.mkdir()
        weights = folder / "weights.pt"
        torch.save({"gcn": gcn.state_dict(), "gmf": gmf.state_dict()}, weights)
        manifest["weights_sha256"] = sha256(weights.read_bytes())
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2))
        folder.rename(output)
    print("Saved experimental checkpoints and validation evidence; no test evaluation performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
