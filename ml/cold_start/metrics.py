"""Paired inference across repeated students and fixed occupation blocks."""

import numpy as np

from ml.scibs.mapping import require

METRICS = ("ndcg3", "ndcg5", "mae", "rmse")


def student(pred, truth):
    """Inputs in ascending occupation-code order. Never allow an unrated item into DCG."""
    require(pred.shape == truth.shape and np.isfinite(pred).all())
    mask = np.isfinite(truth)
    gain = np.where(mask, truth - 1, 0.0)
    ranked = np.argsort(-np.where(mask, pred, -np.inf), axis=1, kind="stable")
    ordered = np.take_along_axis(gain, ranked, axis=1)
    ideal = np.sort(gain, axis=1)[:, ::-1]
    n = mask.sum(1)
    values = []
    for k in (3, 5):
        discounts = 1 / np.log2(np.arange(2, k + 2))
        denom = ideal[:, :k] @ discounts
        values.append(
            np.divide(
                ordered[:, :k] @ discounts,
                denom,
                out=np.full(len(n), np.nan),
                where=(n >= 5) & (denom > 0),
            )
        )
    diff = np.where(mask, pred - truth, 0.0)
    divisor = np.where(n > 0, n, np.nan)
    return np.stack(
        [*values, np.abs(diff).sum(1) / divisor, np.sqrt((diff**2).sum(1) / divisor)], axis=1
    )


def interval(point, draws):
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    return np.stack([point, low, high], axis=-1).tolist()


def summarize(values):
    """Each arm is [fold, student, metric] after averaging within cells."""
    ref = values["graph"]
    folds, n, m = ref.shape
    eligible = np.isfinite(ref)
    require(m == 4 and eligible.any(1).all())
    rng = np.random.default_rng(813)
    ids = rng.integers(n, size=(10000, n))
    blocks = rng.integers(folds, size=(10000, folds))
    weights = np.zeros((len(ids), n))
    np.add.at(weights, (np.arange(len(ids))[:, None], ids), 1)
    counts = weights @ eligible.transpose(1, 0, 2).reshape(n, -1)
    keep = (counts > 0).all(1)
    require(keep.any())
    counts = counts[keep]
    weights = weights[keep]
    blocks = blocks[keep]
    estimates, paired, by_fold = {}, {}, {}
    for name, array in values.items():
        require(np.array_equal(np.isfinite(array), eligible))
        for contrast in (False, True):
            if contrast and name == "graph":
                continue
            cell = ref - array if contrast else array
            point = np.nanmean(cell, axis=1)
            boot = (
                weights @ np.nan_to_num(cell).transpose(1, 0, 2).reshape(n, -1) / counts
            ).reshape(-1, folds, m)
            avg = point.mean(0)
            target = paired if contrast else estimates
            target[name] = dict(
                student=interval(avg, boot.mean(1)),
                crossed=interval(avg, boot[np.arange(len(boot))[:, None], blocks].mean(1)),
            )
            if not contrast:
                by_fold[name] = point.tolist()
    return dict(
        metrics=METRICS,
        estimates=estimates,
        paired=paired,
        fold_means=by_fold,
        eligible=eligible.sum(1).tolist(),
        omitted=int((~keep).sum()),
    )
