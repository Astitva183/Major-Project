"""Request-local CC-SK4 diagnostics. Never persist traces or feed them into ranking."""

import math

from backend.app.schemas.guidance import ScoreTrace
from backend.app.services.ranking.learned import ModelUnavailable


def decompose(model, trace, nodes, indices, code, j, context, score):
    from torch.nn.functional import softplus

    from backend.app.services.graph_service import RELATIONSHIPS

    neural = trace["neural"][0]
    mean = neural.mean().item()
    std = neural.std(correction=0).item()
    raw = neural[j].item()
    normalized = (raw - mean) / max(std, 1e-6)
    features = trace["evidence"][0, j].tolist()
    coefficients = softplus(model.head.raw).tolist()
    gate = model.head.gate(trace["student"]).sigmoid().item()
    evidence = gate * sum(x * y for x, y in zip(features, coefficients, strict=True))
    reconstructed = normalized + evidence + context
    if not math.isclose(score, reconstructed, abs_tol=1e-5, rel_tol=0):
        raise ModelUnavailable
    return ScoreTrace(
        occupation_id=code,
        concepts=[nodes[i]["uid"] for i in indices],
        pool=trace["pool"][0].tolist(),
        student=trace["student"][0].tolist(),
        root=model.neural.entity[j].tolist(),
        attention=dict(zip(RELATIONSHIPS.values(), trace["weights"][0, j].tolist(), strict=True)),
        neighborhood=(trace["weights"][0, j] @ trace["messages"][j]).tolist(),
        gcn=trace["graph_score"][0, j].item(),
        gmf=trace["gmf_score"][0, j].item(),
        raw=raw,
        mean=mean,
        std=std,
        standardized=normalized,
        features=features,
        coefficients=coefficients,
        gate=gate,
        evidence=evidence,
        context=context,
        score=score,
        reconstructed=reconstructed,
    )
