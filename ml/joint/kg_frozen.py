"""Read-only CC-KG1 inference using the same scoring contract as Joint."""

import json
from pathlib import Path

import torch
from safetensors.torch import load

from ml.joint import frozen
from ml.joint.kgcn import MODES, SERVED, KGJoint
from ml.scibs.mapping import require

LOCK = json.loads(Path(__file__).with_name("kg_lock.json").read_bytes())
BUNDLE = frozen.ROOT / "private/scibs-kg1.safetensors"


# The compact bundle stores factors in panel order, without occupation strings.
# Pin the audited byte order independently of the editable serving manifest.
PANEL_DIGEST = "556aa7e63feb3602071428a40ecf47b512e51e19be45e72cdb9ddb111e6ce2b6"


def read_bundle():
    require(frozen.digest(json.dumps(LOCK["codes"]).encode()) == PANEL_DIGEST, "Panel mismatch")
    require(LOCK["catalogue_generation"] == frozen.LOCK["catalogue_generation"])
    require(BUNDLE.is_file() and not BUNDLE.is_symlink())
    stat = BUNDLE.stat()
    require(stat.st_size < 2_000_000 and not stat.st_mode & 0o077)
    payload = BUNDLE.read_bytes()
    require(frozen.digest(payload) == LOCK["sha256"])
    return payload


def restore_state(kind, seed=42):
    mode = kind.removeprefix("kg_")
    require(mode in SERVED and seed == LOCK["seed"] == 42)
    weights = load(read_bundle())
    prefix = mode + "."
    state = {k.removeprefix(prefix): v for k, v in weights.items() if k.startswith(prefix)}
    graph = {
        k: v for k, v in state.items() if k == "entities" or k.startswith(("idx", "rel0", "rel1"))
    }
    codes = LOCK["codes"]
    require(len(codes) == 48 and sorted(set(codes)) == codes)
    net = KGJoint(graph, state["relations"], torch.full((48,), 3.0), *MODES[mode])
    net.load_state_dict(state)
    return net.eval(), (weights["mu"], weights["sd"]), dict(codes=codes)


def reference(profile):
    results = {}
    for mode in SERVED:
        net, encoder, idx = restore_state(mode)
        ratings = frozen.ratings(net, frozen.preset(profile, *encoder))
        strategy = "joint_kg_" + mode
        results[strategy] = [
            dict(code=idx["codes"][i], **{strategy: float(ratings[i])})
            for i in ratings.argsort(descending=True, stable=True)
        ]
    return results


if __name__ == "__main__":
    import sys

    print(json.dumps(reference(sys.argv[1]), allow_nan=False))
