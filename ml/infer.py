"""Offline research-only inference for compatible, locally trained checkpoints."""

import argparse
import json
import math

import torch

from backend.app.schemas.profiles import StudentProfile
from ml.export_graph import NODE_DIM, load_graph
from ml.features import PROFILE_DIM, PROFILE_SCHEMA, profile_features
from ml.models.fusion import FusionRanker
from ml.models.gcn_ranker import GCNRanker
from ml.models.gmf import GMF
from ml.prepare_dataset import root_path, sha256
from ml.train import MODEL_SCHEMA


def load_checkpoint(directory, graph):
    directory = root_path(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    weights = directory / "weights.pt"
    if (
        manifest["model_schema"] != MODEL_SCHEMA
        or manifest["profile_schema"] != PROFILE_SCHEMA
        or manifest["graph"] != graph.metadata
        or manifest["weights_sha256"] != sha256(weights.read_bytes())
    ):
        raise ValueError("Incompatible checkpoint or checksum mismatch")
    seen = manifest["train_seen_items"]
    rates = manifest["item_rates"]
    if (
        not seen
        or sorted(set(seen)) != seen
        or set(seen) - set(graph.occupation_ids)
        or len(rates) != len(graph.occupation_ids)
        or not all(math.isfinite(r) and 0 <= r <= 1 for r in rates)
    ):
        raise ValueError("Invalid checkpoint candidate scope")
    model = FusionRanker(
        GCNRanker(NODE_DIM, PROFILE_DIM),
        GMF(PROFILE_DIM, len(graph.occupation_ids)),
        manifest["alpha"],
    )
    state = torch.load(weights, map_location="cpu", weights_only=True)
    model.gcn.load_state_dict(state["gcn"])
    model.gmf.load_state_dict(state["gmf"])
    return model.eval(), manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--research-only", action="store_true", required=True)
    args = parser.parse_args(argv)
    try:
        graph = load_graph()
        model, manifest = load_checkpoint(args.artifact_dir, graph)
        profile = StudentProfile.model_validate_json(root_path(args.profile).read_bytes())
        features = profile_features(profile)
        if not features[-3:].any():
            raise ValueError("Insufficient profile inputs")
    except (ValueError, OSError, KeyError, RuntimeError):
        parser.error("Missing or incompatible research inputs/checkpoint")
    seen = set(manifest["train_seen_items"])
    indices = torch.tensor([i for i, code in enumerate(graph.occupation_ids) if code in seen])
    with torch.no_grad():
        scores = model(features.expand(len(indices), -1), indices, graph)
    if not torch.isfinite(scores).all():
        parser.error("Non-finite model output")
    rows = sorted(zip(indices.tolist(), scores.tolist(), strict=True), key=lambda r: (-r[1], r[0]))
    print(
        json.dumps(
            {
                "status": "experimental_not_suitability",
                "scores": [
                    {"occupation_id": graph.occupation_ids[i], "logit": v} for i, v in rows[:10]
                ],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
