"""Replay retrieval or audit explanations against independent human judgments."""

import argparse
import json
from time import perf_counter
from typing import Annotated, Literal

from pydantic import Field

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.common import ShortText
from backend.app.schemas.evidence import EvidenceRequest, Topic
from backend.app.schemas.explanations import Explanation
from backend.app.services.evidence_corpus import occupation_passages
from backend.app.services.graph_service import GRAPH_SCHEMA
from backend.app.services.retrieval import MIN_SIMILARITY, open_index, retrieve
from evaluation.metrics import aggregate, scores, write_report
from ml.prepare_dataset import Contract, root_path, sha256

Rating = Annotated[int, Field(ge=1, le=5)]
Key = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]


Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Registered(Contract):
    case_id: Key
    family: Key
    split: Literal["validation", "test"]
    occupation_id: str


class Question(Registered):
    topic: Topic
    query: ShortText


class ExplanationTask(Registered):
    context_sha256: Digest


class Decision(Contract):
    first: bool
    second: bool
    adjudicated: bool | None = None

    def value(self):
        if self.first == self.second and self.adjudicated is None:
            return self.first
        if self.first != self.second and self.adjudicated is not None:
            return self.adjudicated
        raise ValueError("Adjudicate disagreements only")


class Case(Contract):
    case_id: Key
    occupation_id: str
    reviewers: list[Key] = Field(min_length=2, max_length=2)


class RetrievalCase(Case):
    topic: Topic
    query: ShortText
    relevance: dict[str, Decision]


class ClaimReview(Contract):
    citation_correct: Decision
    supported: Decision


class ExplanationCase(Case):
    context_sha256: Digest
    outcome: Literal["answered", "abstained", "failure"]
    answerable: Decision
    response: Explanation | None
    claims: list[ClaimReview]
    usefulness: list[Rating]
    clarity: list[Rating]


def agreement(decisions):
    return sum(d.first == d.second for d in decisions) / len(decisions) if decisions else None


def retrieval_scores(case, response):
    order = [p.evidence_id for p in response.passages]
    labels = {k: int(v.value()) for k, v in case.relevance.items()}
    relevant = any(labels.values())
    return {
        **scores(order, labels, (1, 3, 5)),
        "agreement": agreement(list(case.relevance.values())),
        "correct_abstention_if_unanswerable": int(not order) if not relevant else None,
        "missed_answer_if_answerable": int(not order) if relevant else None,
    }


def explanation_scores(case, canonical, generation, snapshot):
    answered = case.outcome == "answered"
    abstained = case.outcome == "abstained"
    answerable = case.answerable.value()
    if (
        answered != (case.response is not None)
        or len(case.usefulness) != 2 * answered
        or len(case.clarity) != 2 * answered
        or len(case.claims) != (len(case.response.claims) if answered else 0)
    ):
        raise ValueError("Incomplete review")
    supported = []
    correct = []
    decisions = [case.answerable]
    if answered:
        response = case.response
        if (
            response.occupation_id != case.occupation_id
            or response.index_generation != generation
            or response.source != snapshot.source
            or response.generation
            not in (snapshot.generation, f"{GRAPH_SCHEMA}:{snapshot.generation}")
        ):
            raise ValueError("Unmatched explanation source")
        for claim, review in zip(response.claims, case.claims, strict=True):
            decisions.extend([review.citation_correct, review.supported])
            citation = claim.citation
            original = canonical.get(citation.evidence_id)
            valid = original is not None and original.model_dump() == citation.model_dump(
                exclude={"similarity"}
            )
            human = review.citation_correct.value()
            correct.append(valid and human)
            supported.append(review.supported.value() and valid and human)
    n = len(supported)
    return (
        {
            "abstention": int(abstained),
            "failure": int(case.outcome == "failure"),
            "correct_abstention_if_unanswerable": int(abstained) if not answerable else None,
            "missed_answer_if_answerable": int(not answered) if answerable else None,
            "answer_on_insufficient_evidence": int(answered) if not answerable else None,
            "agreement": agreement(decisions),
            "citation_correctness": sum(correct) / n if n else None,
            "claim_support": sum(supported) / n if n else None,
            "unsupported_fraction": 1 - sum(supported) / n if n else None,
            "usefulness": sum(case.usefulness) / 2 if answered else None,
            "clarity": sum(case.clarity) / 2 if answered else None,
        },
        n,
        n - sum(supported),
    )


def private_bytes(filename):
    path = root_path(filename)
    if path.is_relative_to(PROJECT_ROOT) and not path.is_relative_to(PROJECT_ROOT / "private"):
        raise ValueError("Private paths only")
    return path.read_bytes()


def validate_registry(args, cases, snapshot):
    data = private_bytes(args.registry)
    if sha256(data) != args.registry_sha256:
        raise ValueError("Registry changed")
    retrieval = args.mode == "retrieval"
    schema = Question if retrieval else ExplanationTask
    tasks = [schema.model_validate_json(line) for line in data.splitlines()]
    registered, families, keys = {}, {}, set()
    for task in tasks:
        key = (
            (task.occupation_id, task.topic, task.query.casefold())
            if retrieval
            else task.context_sha256
        )
        if (
            task.case_id in registered
            or task.occupation_id not in snapshot.offsets
            or key in keys
            or families.setdefault(task.family, task.split) != task.split
        ):
            raise ValueError("Invalid task or leaking family")
        keys.add(key)
        registered[task.case_id] = task
    expected = {k for k, v in registered.items() if v.split == args.split}
    if not expected or len(cases) != len(expected) or {c.case_id for c in cases} != expected:
        raise ValueError("Review every registered case in exactly one split")
    for case in cases:
        task = registered[case.case_id]
        if any(
            getattr(case, k) != v for k, v in task.model_dump(exclude={"family", "split"}).items()
        ):
            raise ValueError("Changed task")


def run(args):
    settings = get_settings()
    snapshot = CatalogueRepository(settings.catalogue_path).snapshot()
    collection, generation = open_index(snapshot, settings.chroma_path)
    data = private_bytes(args.reviews)
    retrieval = args.mode == "retrieval"
    schema = RetrievalCase if retrieval else ExplanationCase
    cases = [schema.model_validate_json(line) for line in data.splitlines()]
    validate_registry(args, cases, snapshot)
    observations = []
    claims = unsupported = 0
    for case in cases:
        if case.occupation_id not in snapshot.offsets or len(set(case.reviewers)) != 2:
            raise ValueError("Unknown career or duplicate reviewer")
        canonical = {p.evidence_id: p for p in occupation_passages(snapshot, case.occupation_id)}
        if retrieval:
            if set(case.relevance) != {k for k, p in canonical.items() if p.topic == case.topic}:
                raise ValueError("Review the entire topic pool")
            request = EvidenceRequest(query=case.query, topic=case.topic, limit=5)
            start = perf_counter()
            response = retrieve(snapshot, settings.chroma_path, case.occupation_id, request)
            elapsed = 1000 * (perf_counter() - start)
            if (
                response.index_generation != generation
                or response.catalogue_generation != snapshot.generation
            ):
                raise ValueError("Index changed")
            observations.append({**retrieval_scores(case, response), "latency_ms": elapsed})
        else:
            row, n, bad = explanation_scores(case, canonical, generation, snapshot)
            claims += n
            unsupported += bad
            observations.append(row)
    report = {
        "mode": args.mode,
        "split": args.split,
        "registry_sha256": args.registry_sha256,
        "answerable_cases": sum(
            row["missed_answer_if_answerable"] is not None for row in observations
        ),
        "abstentions": sum(row["abstention"] for row in observations),
        "cases": len(cases),
        "reviews_sha256": sha256(data),
        "catalogue_generation": snapshot.generation,
        "index_generation": generation,
        "index_metadata": collection.metadata,
        "system_version": args.system_version,
        "similarity_threshold": MIN_SIMILARITY,
        "metrics": aggregate(observations),
        "limitations": (
            "Macro independent case averages. Agreement is raw binary concordance. Empty "
            "denominators omitted. Human judgments require separate approval and source "
            "review. No hosted generation in this run. "
        ),
    }
    if not retrieval:
        report.update(
            claims=claims,
            unsupported_claims=unsupported,
            failures=sum(row["failure"] for row in observations),
        )
    else:
        report.update(ks=[1, 3, 5], reviewed_passages=sum(len(c.relevance) for c in cases))
    lines = [
        f"# {args.mode} review",
        "",
        f"{args.split} · {len(cases)} cases · {report['answerable_cases']} answerable · "
        f"{report['abstentions']} abstentions",
        "",
        (
            f"{report['reviewed_passages']} passages reviewed"
            if retrieval
            else f"{unsupported} unsupported of {claims} claims · {report['failures']} failures"
        ),
        "",
        "| measure | n | mean | 95% CI |",
        "|---|---|---|---|",
    ]
    for key, metric in report["metrics"].items():
        lines.append(f"| {key} | {metric['n']} | {metric['mean']} | {metric['ci95']} |")
    write_report(args.output, report, "\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["retrieval", "explanation"])
    parser.add_argument("--schema", action="store_true")
    parser.add_argument("--registry-schema", action="store_true")
    parser.add_argument("--registry")
    parser.add_argument("--registry-sha256")
    parser.add_argument("--split", choices=["validation", "test"])
    parser.add_argument("--reviews")
    parser.add_argument("--output")
    parser.add_argument("--system-version")
    parser.add_argument("--approved-independent-review", action="store_true")
    args = parser.parse_args()
    if args.registry_schema:
        schema = Question if args.mode == "retrieval" else ExplanationTask
        print(json.dumps(schema.model_json_schema(), indent=2))
        return
    if args.schema:
        schema = RetrievalCase if args.mode == "retrieval" else ExplanationCase
        print(json.dumps(schema.model_json_schema(), indent=2))
        return
    if not (
        args.registry
        and args.registry_sha256
        and args.split
        and args.reviews
        and args.output
        and args.system_version
        and args.approved_independent_review
    ):
        parser.error("Require frozen registry, hash, split, approved reviews, version and output")
    try:
        run(args)
    except Exception:
        parser.error("Review rejected. Check input, judgments, versions and output.")


if __name__ == "__main__":
    main()
