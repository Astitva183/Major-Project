"""Independently evaluate frozen learned checkpoints on held-out judged candidates."""

import argparse
import json

import torch

from ml.experiment import compare, prepare
from ml.export_graph import load_graph
from ml.infer import load_checkpoint
from ml.prepare_dataset import DataError, development_summary, load_dataset, summarize


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("dataset", "study", "artifact-dir"):
        parser.add_argument(f"--{flag}", required=True)
    args = parser.parse_args(argv)
    graph = load_graph()
    try:
        model, manifest = load_checkpoint(args.artifact_dir, graph)
        study, groups, seen = load_dataset(
            args.dataset, args.study, graph.metadata["catalogue_generation"], graph.occupation_ids
        )
        if (
            development_summary(study, groups) != manifest["dataset"]
            or list(seen) != manifest["train_seen_items"]
        ):
            raise DataError("Evaluation split differs from frozen experiment")
        test = prepare(groups["test"], graph)
    except (ValueError, OSError, KeyError, RuntimeError):
        parser.error("Missing, invalid or incompatible independent evaluation inputs")
    results = compare(
        model.gcn, model.gmf, test, graph, torch.tensor(manifest["item_rates"]), model.alpha
    )
    print(
        json.dumps(
            {
                "scope": "held_out_students_judged_candidates_only",
                "dataset": summarize(study, groups),
                "weights_sha256": manifest["weights_sha256"],
                "results": results,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
