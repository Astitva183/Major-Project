"""Fixed replay and fictional inference only. There is no selection or test action."""

import argparse
import hashlib
import json
import os
import tempfile
from dataclasses import fields, replace
from pathlib import Path

import torch
from safetensors.torch import load, save

from ml.joint.model import Joint, Panel
from ml.scibs.mapping import require
from ml.scibs.scoring import score_answers

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "docs/methodology/joint"
BUNDLE = ROOT / "private/scibs-joint-v1.safetensors"
LOCK = json.loads(Path(__file__).with_name("freeze.json").read_text())
PRESETS = {
    "spatial": [4, 3, 4, 6, 7, 6],
    "language": [7, 6, 3, 4, 3, 4],
    "sports": [4, 4, 7, 5, 4, 3],
}


def setup():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode_answers(answers, mu, sd):
    six, _ = score_answers(answers)
    require(mu.shape == sd.shape == (6,) and (sd > 0).all())
    x = torch.cat(((six - mu) / sd, torch.zeros_like(six)), dim=1)
    require(x.isfinite().all())
    return x


def preset(name, mu, sd):
    raw = [8 - n if i in (3, 6) else n for n in PRESETS[name] for i in range(10)]
    return encode_answers(raw, mu, sd)


def pack_text(obj):
    return torch.tensor(list(json.dumps(obj, sort_keys=True).encode()), dtype=torch.uint8)


def training_diagnostics(model, x, y, kind):
    """Measure aggregate data gradients at fixed weights, without updating parameters."""
    from ml.scibs_dev.network import objective

    d = model.data
    probe = replace(
        d, values=d.values.clone().requires_grad_(), vectors=d.vectors.clone().requires_grad_()
    )
    model.data = probe
    try:
        logits = model(x)
        bce = objective(logits, y, "ordinal")
        pair = objective(logits, y, "pair")
        cost = bce if kind == "ordinal" else (bce + pair) / 2
        inputs = dict(model.named_parameters(), edge_values=probe.values, concepts=probe.vectors)
        grads = dict(zip(inputs, torch.autograd.grad(cost, list(inputs.values())), strict=True))
        require((grads["edge_values"][~d.mask] == 0).all())
        norms = {key: float(val.norm()) for key, val in grads.items()}
        norms.update(
            graph_head=float(grads["head.weight"][:, :32].norm()),
            factor_head=float(grads["head.weight"][:, 32:].norm()),
        )
        norms.update({f"relation_{i}": float(v.norm()) for i, v in enumerate(grads["relations"])})
        require(all(0 < n < float("inf") for n in norms.values()))
        return dict(ordinal=bce.item(), pair=pair.item(), loss=cost.item(), norms=norms)
    finally:
        model.data = d


def build():
    from ml.joint import study
    from ml.joint.model import panel
    from ml.scibs.models import expected, fit_encoder, tensors, transform
    from ml.scibs_dev import demo
    from ml.scibs_dev.network import ndcg, objective

    recorded = (DIR / "aggregate.json").read_bytes()
    require(digest(recorded) == LOCK["aggregate"])
    history = json.loads(recorded)
    train, valid, codes, public, edges, vectors, names = study.load()
    require(public.metadata == history["info"]["graph"])
    data = panel(edges, codes, vectors)
    snap = demo.CatalogueRepository(demo.get_settings().catalogue_path).snapshot()
    require(snap.generation == public.metadata["catalogue_generation"])
    titles = {s.occupation_id: s.title for s in snap.summaries}
    raw, y = tensors(train)
    val, z = tensors(valid)
    enc = fit_encoder(raw)
    x, v = transform(raw, enc), transform(val, enc)
    bundle = {f.name: getattr(data, f.name) for f in fields(Panel)}
    bundle.update(
        mu=enc[0],
        sd=enc[1],
        index=pack_text(dict(codes=codes, titles=[titles[c] for c in codes], names=names)),
    )
    audit = {}
    for spec in LOCK["runs"]:
        kind, seed, epochs = spec["objective"], spec["seed"], spec["epochs"]
        name = "joint" if kind == "ordinal" else "combined"
        key = f"{kind}.{seed}"
        (row,) = [r for r in history["runs"] if r["name"] == name and r["seed"] == seed]
        require(epochs == row["epoch"])
        torch.manual_seed(seed)
        model = Joint(data, y.nanmean(0), name)
        opt = torch.optim.Adam(model.parameters(), **LOCK["adam"])
        for i in range(epochs):
            opt.zero_grad()
            error = objective(model(x), y, kind)
            require(error.item() == row["curve"][i][0], "Training trace mismatch")
            error.backward()
            if i == 0:
                require(
                    {n: p.grad.norm().item() for n, p in model.named_parameters()}
                    == row["gradients"],
                    "Initial gradients differ",
                )
            opt.step()
        model.eval()
        with torch.no_grad():
            logits = model(v)
            require(
                [objective(logits, z, kind).item(), ndcg(expected(logits), z, 10)]
                == row["curve"][epochs - 1][1:],
                "Selected checkpoint mismatch",
            )
            if key == "ordinal.42":
                require(
                    json.loads(json.dumps(study.fictional(model, codes, enc, names)))
                    == history["info"]["fictional"]
                )
        audit[key] = training_diagnostics(model, x, y, kind)
        for n, w in model.state_dict().items():
            bundle[f"{key}.{n}"] = w.contiguous()
    return save(bundle), audit


def replay(verify):
    require(not BUNDLE.parent.is_symlink())
    if not verify:
        require(
            not BUNDLE.exists(),
            "Bundle exists. Use evaluation.verify_joint for checks without training.",
        )
    payload, audit = build()
    require(digest(payload) == LOCK["sha256"], "Checkpoint mismatch")
    if verify:
        require(read_bundle() == payload, "Private bundle differs")
    else:
        with tempfile.NamedTemporaryFile(dir=BUNDLE.parent) as out:
            out.write(payload)
            out.flush()
            os.link(out.name, BUNDLE)
    print(json.dumps(audit, indent=2, allow_nan=False))


def read_bundle():
    require(BUNDLE.is_file() and not BUNDLE.is_symlink(), "Missing private joint bundle")
    require(
        BUNDLE.stat().st_size < 2000000 and not BUNDLE.stat().st_mode & 0o077,
        "Expected a private owner-only bundle",
    )
    payload = BUNDLE.read_bytes()
    require(digest(payload) == LOCK["sha256"], "Invalid joint bundle digest")
    return payload


def restore_state(kind, seed):
    tensors = load(read_bundle())
    index = json.loads(bytes(tensors["index"].tolist()))
    data = Panel(**{f.name: tensors[f.name] for f in fields(Panel)})
    model = Joint(data, torch.full((48,), 3.0))
    prefix = f"{kind}.{seed}."
    model.load_state_dict(
        {k.removeprefix(prefix): v for k, v in tensors.items() if k.startswith(prefix)}
    )
    return model.eval(), (tensors["mu"], tensors["sd"]), index


def restore(kind, seed, profile):
    model, encoder, index = restore_state(kind, seed)
    return model, preset(profile, *encoder), index


def ratings(model, x):
    with torch.no_grad():
        scores = 1 + model(x)[0].sigmoid().sum(-1)
    require(
        scores.shape == (48,) and scores.isfinite().all() and ((scores >= 1) & (scores <= 5)).all()
    )
    return scores


def predict(kind, seed, profile, limit):
    model, x, index = restore(kind, seed, profile)
    scores = ratings(model, x)
    print(
        f"Fictional {profile} | {kind} | seed {seed} | estimated interest 1–5, "
        "no suitability assessment"
    )
    for rank, j in enumerate(scores.argsort(descending=True, stable=True)[:limit], 1):
        print(f"{rank:2}  {index['codes'][j]}  {scores[j]:.6f}  {index['titles'][j]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("replay", help="Reproduce six fixed states into a new private file")
    actions.add_parser(
        "verify", help="Retrain fixed states in memory and compare bytes without writing"
    )
    for action in ("predict", "trace"):
        sub = actions.add_parser(action)
        sub.add_argument("--objective", choices=["ordinal", "combined"], default="ordinal")
        sub.add_argument("--seed", type=int, choices=[42, 73, 101], default=42)
        sub.add_argument("--profile", choices=PRESETS, default="spatial")
        if action == "predict":
            sub.add_argument("--top", type=int, choices=range(1, 49), default=5)
    args = parser.parse_args()
    setup()
    if args.action == "predict":
        predict(args.objective, args.seed, args.profile, args.top)
    elif args.action == "trace":
        from ml.joint.trace import trace

        print(
            json.dumps(
                trace(*restore(args.objective, args.seed, args.profile)), indent=2, allow_nan=False
            )
        )
    else:
        replay(args.action == "verify")


if __name__ == "__main__":
    main()
