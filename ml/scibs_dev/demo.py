"""Fixed-epoch replay and private inference. No selection or test entry point."""

import argparse
import json
import os
from pathlib import Path

import torch
from safetensors.torch import load, save

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from ml.export_graph import load_graph
from ml.prepare_dataset import sha256
from ml.scibs.data import read, write
from ml.scibs.mapping import require
from ml.scibs.models import expected, fit_encoder, inputs, linear, ridge, tensors, transform
from ml.scibs_dev.data import DEVELOPMENT, ORDER, development, questionnaire
from ml.scibs_dev.network import Config, Model, adjacency, objective, public_inputs, scorer

LOCK = json.loads(Path(__file__).with_name("freeze.json").read_text())
BUNDLE = PROJECT_ROOT / "private/scibs-demo-v1.safetensors"


def graph():
    g = load_graph()
    require(g.metadata == LOCK["graph"] and DEVELOPMENT == LOCK["development"])
    return g


def score_answers(answers):
    """Raw agreement goes from false to true. Convert to keyed item scores exactly once."""
    items = torch.tensor(answers, dtype=torch.float32).reshape(1, 6, 10)
    items[:, :, [3, 6]] = 8 - items[:, :, [3, 6]]
    six = torch.empty(1, 6)
    six[:, ORDER] = items.mean(2)
    return six, items.flatten(1)


def build(c, g, indices, means):
    public = public_inputs(g, adjacency(g), indices, c.graph)
    return Model(c, 132 if c.features == "both" else 12, public, means)


def replay():
    require(not BUNDLE.exists() and BUNDLE.parent.resolve() == PROJECT_ROOT / "private")
    train, valid, codes, _ = development()
    items = questionnaire(PROJECT_ROOT / "private/neo-lab/scibs", [x for x, _ in train + valid])
    x, y = tensors(train)
    raw, _ = tensors([(r, [0]) for r in items[: len(train)]])
    mu, sd = fit_encoder(x)
    center = raw.nanmean(0)
    scale = (raw - center).square().nanmean(0).sqrt()
    scale = torch.where(scale > 0, scale, 1.0)
    six = transform(x, (mu, sd))
    both = torch.cat([six, transform(raw, (center, scale))], 1)
    g = graph()
    idx = inputs(g, codes)
    means = y.nanmean(0)
    weights = dict(
        indices=idx,
        means=means,
        ridge=ridge(six, y, LOCK["ridge_penalty"]),
        mu=mu,
        sd=sd,
        center=center,
        scale=scale,
    )
    for name, spec in LOCK["models"].items():
        c = Config(**spec["config"])
        for run in spec["runs"]:
            seed = run["seed"]
            torch.manual_seed(seed)
            model = build(c, g, idx, means)
            optimizer = torch.optim.Adam(model.parameters(), lr=c.lr, weight_decay=c.decay)
            for _ in range(run["epochs"]):
                optimizer.zero_grad()
                error = objective(model(both if c.features == "both" else six), y, c.objective)
                error.backward()
                optimizer.step()
            require(error.item() == run["loss"], "Training trace mismatch")
            for key, value in model.state_dict().items():
                weights[f"{name}.{seed}.{key}"] = value
            print(name, seed, run["epochs"], "loss matched")
    payload = save({k: v.contiguous() for k, v in weights.items()})
    print("Checkpoint SHA-256", sha256(payload))
    require(sha256(payload) == LOCK["sha256"])
    write(BUNDLE, payload)


def predictor():
    data = read(BUNDLE)
    require(sha256(data) == LOCK["sha256"])
    w = load(data)
    g = graph()
    snap = CatalogueRepository(get_settings().catalogue_path).snapshot()
    titles = {s.occupation_id: s.title for s in snap.summaries}
    ids = [g.occupation_ids[i] for i in w["indices"]]
    require(
        len(set(ids)) == len(ids) == 48 and snap.generation == g.metadata["catalogue_generation"]
    )
    models = {}
    for name, spec in LOCK["models"].items():
        prefix = f"{name}.{LOCK['demo_seed']}."
        model = build(Config(**spec["config"]), g, w["indices"], w["means"])
        model.load_state_dict(
            {k.removeprefix(prefix): v for k, v in w.items() if k.startswith(prefix)}
        )
        models[name] = scorer(model)
    require(LOCK["gcn_weight"] == 0)

    @torch.inference_mode()
    def predict(answers):
        x, raw = score_answers(answers)
        six = transform(x, (w["mu"], w["sd"]))
        both = torch.cat([six, transform(raw, (w["center"], w["scale"]))], 1)
        gmf = expected(models["gmf_both"](both))[0]
        scores = dict(
            gmf=gmf,
            gcn=expected(models["combined_center"](six))[0],
            control=expected(models["center_self"](six))[0],
            fusion=gmf,
            ridge=linear(six, w["ridge"])[0],
            mean=w["means"],
        )
        return [
            dict(code=code, title=titles[code], **{k: float(v[i]) for k, v in scores.items()})
            for i, code in enumerate(ids)
        ]

    return predict


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["replay", "serve"])
    os.umask(0o077)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if parser.parse_args().action == "replay":
        replay()
    else:
        import uvicorn

        from ml.scibs_dev.local import create_demo

        uvicorn.run(create_demo(predictor()), host="127.0.0.1", port=8011, access_log=False)
