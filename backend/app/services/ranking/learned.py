"""Offline interest ranking with optional common-panel ordinal rank aggregation."""

from functools import lru_cache
from hashlib import sha256
from math import isfinite
from threading import Lock

from backend.app.core.config import PROJECT_ROOT
from backend.app.schemas.learned import PRIMARY, LearnedPreview, LearnedRow
from backend.app.services.embeddings import EmbeddingsUnavailable, local_encoder, read_index
from backend.app.services.ranking.graph import _graph_index, graph_order

_load_lock = Lock()


class ModelUnavailable(Exception):
    """Fail closed without disclosing filesystem, checkpoint or submitted data."""


@lru_cache(maxsize=1)
def _load(digest):
    from ml.scibs_dev.demo import LOCK, predictor

    if digest != LOCK["sha256"]:
        raise ModelUnavailable
    return predictor(), LOCK


def infer(answers, generation):
    # Validate the file even for warm requests. Cache only the frozen model, never predictions.
    try:
        bundle = PROJECT_ROOT / "private/scibs-demo-v1.safetensors"
        if bundle.is_symlink() or bundle.stat().st_size > 2_000_000:
            raise ModelUnavailable
        digest = sha256(bundle.read_bytes()).hexdigest()
        with _load_lock:
            predict, lock = _load(digest)
        if generation != lock["graph"]["catalogue_generation"] or lock["gcn_weight"] != 0:
            raise ModelUnavailable
        rows = predict(answers)
        if (
            len(rows) != 48
            or len({r["code"] for r in rows}) != 48
            or any(
                r["fusion"] != r["gmf"]
                or not all(isfinite(r[k]) and 1 <= r[k] <= 5 for k in ("gcn", "gmf"))
                for r in rows
            )
        ):
            raise ModelUnavailable
        return rows, lock
    except Exception:
        # Optional native packages and safetensors have version-specific exception types.
        raise ModelUnavailable from None


def _joint_module(kind):
    if kind.startswith("kg_"):
        from ml.joint import kg_frozen

        return kg_frozen
    from ml.joint import frozen

    return frozen


@lru_cache(maxsize=7)
def _joint_state(kind, seed):
    return _joint_module(kind).restore_state(kind, seed)


def infer_joint(strategy, answers, generation):
    """Shared seed for both variants. No independent scalar GCN weight exists."""
    try:
        from ml.joint import frozen

        seed = 42
        kind = strategy.removeprefix("joint_")
        bundle = _joint_module(kind)
        if generation != bundle.LOCK["catalogue_generation"]:
            raise ModelUnavailable
        # Revalidate the private artifact even when tensors are already cached.
        bundle.read_bundle()
        with _load_lock:
            model, encoder, index = _joint_state(kind, seed)
        codes = index["codes"]
        if len(codes) != 48 or codes != sorted(set(codes)):
            raise ModelUnavailable
        x = frozen.encode_answers(answers, *encoder)
        values = frozen.ratings(model, x).tolist()
        rows = [{"code": code, strategy: score} for code, score in zip(codes, values, strict=True)]
        return rows, dict(sha256=bundle.LOCK["sha256"], demo_seed=seed, gcn_weight=None)
    except Exception:
        raise ModelUnavailable from None


def semantic_panel(profile, state, snapshot, codes):
    index = _graph_index(state.catalogue, snapshot.generation)
    embeddings = read_index(index.graph, state.embedding_path)
    ordered, _ = graph_order(
        profile,
        snapshot,
        index,
        embedding_index=embeddings,
        encoder=local_encoder(),
        panel=codes,
    )
    return {item.occupation.occupation_id: item for item in ordered}


def compare(strategy, predictions, semantic, occupations):
    key = "fusion" if strategy == "combined" else strategy
    # For the blend, recompute BOTH ranks after intersecting the two supported sets.
    pool = [r for r in predictions if strategy != "combined" or r["code"] in semantic]
    pool.sort(key=lambda r: (-r[key], r["code"]))
    pool_codes = {row["code"] for row in pool}
    positions = {code: i for i, code in enumerate((c for c in semantic if c in pool_codes), 1)}
    rows = []
    for number, prediction in enumerate(pool, 1):
        code = prediction["code"]
        context = semantic.get(code)
        other = positions.get(code)
        rows.append(
            LearnedRow(
                occupation=occupations[code],
                rank=number,
                model_rank=number,
                rating=prediction[key],
                semantic_rank=other,
                alignment=context.interest_alignment if context else None,
                preparation=context.existing_preparation if context else None,
                reasons=context.reasons if context else [],
                mean_rank=(number + other) / 2 if strategy == "combined" else None,
            )
        )
    if strategy == "combined":
        rows.sort(key=lambda r: (r.mean_rank, r.occupation.occupation_id))
        for i, row in enumerate(rows, 1):
            row.rank = i
    return rows


def learned_preview(payload, state, *, for_explanation=False):
    snapshot = state.catalogue.snapshot()
    if payload.strategy.startswith("joint_"):
        predictions, lock = infer_joint(payload.strategy, payload.answers, snapshot.generation)
    else:
        predictions, lock = infer(payload.answers, snapshot.generation)
    occupations = {s.occupation_id: s for s in snapshot.summaries}
    codes = {r["code"] for r in predictions}
    if not codes <= occupations.keys():
        raise ModelUnavailable
    # A primary request produces a single ranking. Only an explicit explanation
    # may retrieve separate profile evidence for that ranking.
    semantic = {}
    available = False
    if payload.strategy != PRIMARY or for_explanation:
        try:
            semantic = semantic_panel(payload.profile, state, snapshot, codes)
            available = True
        except EmbeddingsUnavailable:
            if payload.strategy == "combined":
                raise
    return LearnedPreview(
        strategy=payload.strategy,
        method=f"scibs-{payload.strategy}-v1",
        generation=snapshot.generation,
        checkpoint=lock["sha256"],
        seed=lock["demo_seed"],
        gcn_weight=lock["gcn_weight"],
        panel_size=len(codes),
        catalogue_size=len(occupations),
        semantic_available=available,
        source=snapshot.source,
        attribution=snapshot.attribution,
        suggestions=compare(payload.strategy, predictions, semantic, occupations),
    )
