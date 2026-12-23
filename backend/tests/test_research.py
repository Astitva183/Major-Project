"""Contract and arithmetic tests only. No study data, model fitting or performance claims."""

import csv
import json
from types import SimpleNamespace

import pytest

from backend.app.schemas.evidence import RetrievedPassage
from backend.app.schemas.explanations import Claim, Explanation
from backend.app.services.evidence_corpus import occupation_passages
from backend.app.services.graph_service import graph_from_snapshot
from backend.app.services.ranking.graph import GraphIndex
from backend.tests import test_evidence
from evaluation import compare, import_study, metrics, review, verify
from evaluation.panel import TEMPLATES, prepare, select
from ml.prepare_dataset import DataError, development_summary, load_dataset, summarize

records = test_evidence.records
snapshot = test_evidence.snapshot


def test_rank_math():
    labels = {"a": 1, "b": 0, "c": 1}
    result = metrics.scores(["b", "c"], labels, (2,))
    assert result["precision@2"] == result["recall@2"] == result["mrr"] == 0.5
    assert result["ndcg@2"] == pytest.approx(0.3868528072)
    empty = metrics.scores([], labels, (2,))
    assert empty["abstention"] == 1 and empty["ndcg@2"] == empty["mrr"] == 0
    assert metrics.scores([], {}, (1,))["recall@1"] is None
    assert metrics.interval([0, None])["ci95"] is None
    assert metrics.interval([0, 1]) == metrics.interval([0, 1])
    assert compare.ordered(["b", "a"], [0, 0]) == ["a", "b"]


@pytest.mark.parametrize("order", [["unjudged"], ["a", "a"]])
def test_refuse_unknown_or_duplicate_predictions(order):
    with pytest.raises(ValueError):
        metrics.scores(order, {"a": 1}, (1,))


@pytest.fixture
def forms(tmp_path):
    # Transient shape probes for the importer. No enrollment or model use.
    panel = [f"{11 + i:02}-0000.00" for i in range(11)]
    generation = "a" * 64
    names = {}
    for i in range(200):
        key = f"test_only_{i}"
        names.setdefault(import_study.split_for(key), key)
    assert len(names) == 3
    for file in ("participants.csv", "judgments.csv"):
        with (tmp_path / file).open("w") as stream:
            stream.write((TEMPLATES / file).read_text())
            writer = csv.writer(stream)
            for split, uid in names.items():
                if file == "participants.csv":
                    writer.writerow(
                        [uid, split, "yes", "yes", "yes", json.dumps({"subjects": ["writing"]})]
                    )
                else:
                    for i, c in enumerate(panel):
                        writer.writerow(
                            [uid, c, ("skip" if i == 10 else "yes" if i == 0 else "no"), "yes"]
                        )
    (tmp_path / "screening.csv").write_text(
        (TEMPLATES / "screening.csv").read_text()
        + "".join(f"{generation},{c},yes\n" for c in panel)
    )
    approval = dict(
        excluded_by_reason=dict.fromkeys(
            json.loads((TEMPLATES / "approval.json").read_bytes())["excluded_by_reason"], 0
        ),
        panel=panel,
        source="Unit tests only",
        approval_reference="test-only",
        catalogue_generation=generation,
        label_protocol="Only for validation testing",
        permissions_confirmed=True,
        independent_splits_confirmed=True,
        deidentified_confirmed=True,
    )
    (tmp_path / "approval.json").write_text(json.dumps(approval))
    return SimpleNamespace(offsets=panel, generation=generation)


def test_isolated_release_and_comparison(forms, tmp_path):
    import_study.export(tmp_path, forms)

    def load(name, development):
        p = tmp_path / "release" / name
        return load_dataset(
            p / "judgments.jsonl",
            p / "study.json",
            forms.generation,
            forms.offsets,
            development=development,
        )

    with pytest.raises(DataError):
        load("steward", True)
    dev, train, _ = load("development", True)
    full, groups, seen = load("steward", False)
    assert set(dev.missing) == {"train", "validation"} and dev.excluded_by_reason is None
    assert full.missing["test"].skip == 1 and full.excluded_by_reason is not None
    assert "test" not in train and len(seen) == 10
    assert summarize(dev, train) == development_summary(full, groups)
    pools = []

    def check(profile, pool):
        pools.append(pool)
        return []

    report = compare.evaluate(
        groups["test"],
        {"train_item_rate": lambda p, pool: list(pool), "graph": check, "semantic_graph": check},
        11,
    )
    assert pools == [seen, seen]
    assert (
        report["unknown_or_unreported_skills"]["methods"]["graph"]["metrics"]["abstention"]["mean"]
        == 1
    )
    assert (
        report["all_unseen_students"]["methods"]["train_item_rate"]["coverage"][10]["catalogue"]
        == 10 / 11
    )
    assert "test_only_" not in json.dumps(report)
    table = compare.table(dict(split="test", cohorts=report, dataset=summarize(full, groups)))
    assert "ndcg@5" in table and "1 skipped" in table
    assert "semantic_graph minus graph" in table and "Unavailable" in table
    groups["train"][0].judgments[0].relevant = 0
    assert summarize(dev, train) != development_summary(full, groups)


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("approval.json", "true", "false"),
        ("approval.json", '"ineligible": 0', '"ineligible": null'),
        ("participants.csv", ",yes,yes,yes,", ",yes,yes,no,"),
        ("screening.csv", ",yes", ",no"),
        ("screening.csv", ",yes", ","),
        ("screening.csv", "aaaa", "bbbb"),
        ("participants.csv", ",yes,yes,", ",yes,no,"),
        ("judgments.csv", ",yes,yes", ",unsure,yes"),
        ("participants.csv", ",train,", ",test,"),
    ],
)
def test_import_blocks_unapproved_or_invalid(forms, tmp_path, file, old, new):
    path = tmp_path / file
    path.write_text(path.read_text().replace(old, new, 1))
    with pytest.raises(ValueError):
        import_study.export(tmp_path, forms)
    assert not (tmp_path / "release").exists()


def test_public_comparison_and_graph_integrity(snapshot):
    graph = graph_from_snapshot(snapshot)
    assert verify.check_graph(graph)["nodes"] == len(graph.nodes)
    pool = tuple(snapshot.offsets)
    methods = compare.public_methods(
        snapshot, GraphIndex.build(graph), None, None, dict.fromkeys(pool, 0)
    )
    profile = import_study.StudentProfile(interests=["Fixture broad interest"])
    for method in ("graph", "lexical", "train_item_rate"):
        assert set(methods[method](profile, pool)) <= set(pool)
    graph.relationships[0]["properties"]["source_row"] = 1
    with pytest.raises(ValueError):
        verify.check_graph(graph)


def test_independent_review():
    disagreement = review.Decision(first=True, second=False)
    with pytest.raises(ValueError):
        disagreement.value()
    disagreement.adjudicated = True
    result = review.retrieval_scores(
        SimpleNamespace(relevance={"key": disagreement}), SimpleNamespace(passages=[])
    )
    assert result["agreement"] == 0 and result["missed_answer_if_answerable"] == 1
    with pytest.raises(ValueError):
        review.Decision(first=1, second=True)


def test_human_review_cannot_validate_altered_source(snapshot):
    code = next(iter(snapshot.offsets))
    source = occupation_passages(snapshot, code)[0]
    passage = RetrievedPassage(**source.model_dump(), similarity=1.0)
    claim = Claim(kind="reason", text=source.excerpt, citation=passage)
    answer = Explanation(
        occupation_id=code,
        generation=snapshot.generation,
        index_generation="fixture",
        claims=[claim],
        attribution=snapshot.attribution,
        source=snapshot.source,
    )
    yes = review.Decision(first=True, second=True)
    case = review.ExplanationCase(
        case_id="unit",
        occupation_id=code,
        reviewers=["one", "two"],
        outcome="answered",
        context_sha256="a" * 64,
        answerable=yes,
        response=answer,
        claims=[review.ClaimReview(citation_correct=yes, supported=yes)],
        usefulness=[1, 2],
        clarity=[2, 3],
    )
    args = case, {source.evidence_id: source}, "fixture", snapshot
    assert review.explanation_scores(*args)[2] == 0
    passage.excerpt = "altered"
    row, n, bad = review.explanation_scores(*args)
    assert row["citation_correctness"] == 0 and n == bad == 1
    case.outcome = "abstained"
    with pytest.raises(ValueError):
        review.explanation_scores(*args)
    case.response = None
    case.claims = case.clarity = case.usefulness = []
    case.outcome = "failure"
    row, _, _ = review.explanation_scores(*args)
    assert row["failure"] and not row["abstention"] and row["claim_support"] is None


def test_changed_heldout_release_fails(forms, tmp_path):
    import_study.export(tmp_path, forms)
    folder = tmp_path / "release/steward"
    path = folder / "study.json"
    manifest = json.loads(path.read_bytes())
    manifest["dataset_sha256"] = "b" * 64
    path.write_text(json.dumps(manifest))
    with pytest.raises(DataError, match="frozen release"):
        load_dataset(folder / "judgments.jsonl", path, forms.generation, forms.offsets)


def test_private_report_is_new_and_aggregate(tmp_path, monkeypatch):
    monkeypatch.setattr(metrics, "PROJECT_ROOT", tmp_path)
    target = tmp_path / "evaluation/results/unit"
    target.parent.mkdir(parents=True)
    metrics.write_report(target, {"limitations": "unit only"}, "Unit test")
    assert json.loads((target / "report.json").read_bytes())["bootstrap"]["seed"] == 42
    assert "Unit test" in (target / "report.md").read_text()
    for path in (target, tmp_path / "exposed"):
        with pytest.raises(ValueError):
            metrics.write_report(path, {}, "")


indexed = test_evidence.indexed


def test_review_replay_requires_complete_pool(tmp_path, snapshot, indexed, monkeypatch):
    from backend.app.services import retrieval

    monkeypatch.setattr(retrieval, "local_encoder", test_evidence.FixtureEncoder)
    monkeypatch.setattr(
        review,
        "get_settings",
        lambda: SimpleNamespace(catalogue_path=snapshot.path.parent.parent, chroma_path=indexed[0]),
    )
    results = []
    monkeypatch.setattr(
        review, "write_report", lambda output, report, table: results.append(report)
    )
    code = next(iter(snapshot.offsets))
    path = tmp_path / "review.jsonl"
    args = SimpleNamespace(mode="retrieval", system_version="test", reviews=path, output=None)
    case = dict(
        case_id="unit",
        occupation_id=code,
        topic="overview",
        reviewers=["one", "two"],
        query="unrelated topic",
        relevance={},
    )
    task = {k: case[k] for k in ("case_id", "occupation_id", "topic", "query")}
    args.split = "validation"
    args.registry = tmp_path / "registry.jsonl"
    args.registry.write_text(json.dumps(dict(**task, family="one", split=args.split)))
    args.registry_sha256 = metrics.sha256(args.registry.read_bytes())
    path.write_text(json.dumps(case))
    with pytest.raises(ValueError, match="entire topic"):
        review.run(args)
    case["relevance"] = {
        p.evidence_id: dict(first=False, second=False)
        for p in occupation_passages(snapshot, code)
        if p.topic == "overview"
    }
    path.write_text(json.dumps(case))
    review.run(args)
    assert results[0]["metrics"]["correct_abstention_if_unanswerable"]["mean"] == 1
    assert results[0]["metrics"]["recall@5"]["n"] == 0
    assert "unrelated topic" not in json.dumps(results)


def test_research_minimizes_profile_fields(forms, tmp_path):
    path = tmp_path / "participants.csv"
    path.write_text(path.read_text().replace('""subjects""', '""goals""'))
    with pytest.raises(ValueError):
        import_study.export(tmp_path, forms)


def test_no_remote_graph_connection():
    settings = SimpleNamespace(neo4j_uri="bolt://outside.invalid")
    assert verify.neo(settings, None, "neo4j").startswith("blocked")


def test_panel_screening_is_complete_and_deterministic(tmp_path, forms):
    folder = tmp_path / "blank"
    forms.offsets.append("11-0001.00")
    prepare(folder, forms)
    with pytest.raises(FileExistsError):
        prepare(folder, forms)
    with pytest.raises(ValueError):
        select(folder, forms)
    path = folder / "screening.csv"
    header, *rows = path.read_text().splitlines()
    path.write_text(header + "\n" + "".join(row + "yes\n" for row in reversed(rows)))
    panel = select(folder, forms)
    assert len(panel) == 11
    assert panel[0] == min(
        ["11-0000.00", "11-0001.00"], key=lambda c: metrics.sha256(("panel-v1/" + c).encode())
    )
    path.write_text(path.read_text().replace(rows[-1] + "yes\n", ""))
    with pytest.raises(ValueError):
        select(folder, forms)


def test_missing_counts_reconcile(forms, tmp_path):
    import_study.export(tmp_path, forms)
    folder = tmp_path / "release/development"
    path = folder / "study.json"
    manifest = json.loads(path.read_bytes())
    manifest["missing"]["train"]["skip"] += 1
    path.write_text(json.dumps(manifest))
    with pytest.raises(DataError, match="reconcile"):
        load_dataset(
            folder / "judgments.jsonl", path, forms.generation, forms.offsets, development=True
        )


def test_frozen_registry_protects_review_split(tmp_path, snapshot):
    task = review.ExplanationTask(
        case_id="first",
        family="topic",
        split="test",
        occupation_id=next(iter(snapshot.offsets)),
        context_sha256="a" * 64,
    )
    args = SimpleNamespace(mode="explanation", registry=tmp_path / "tasks", split="test")
    args.registry.write_text(task.model_dump_json())
    args.registry_sha256 = metrics.sha256(args.registry.read_bytes())
    review.validate_registry(args, [task], snapshot)
    with pytest.raises(ValueError, match="every registered"):
        review.validate_registry(args, [], snapshot)
    changed = task.model_copy(update={"context_sha256": "b" * 64})
    with pytest.raises(ValueError, match="Changed task"):
        review.validate_registry(args, [changed], snapshot)
    other = changed.model_copy(update={"case_id": "second", "split": "validation"})
    args.registry.write_text(task.model_dump_json() + "\n" + other.model_dump_json())
    with pytest.raises(ValueError, match="Registry changed"):
        review.validate_registry(args, [task], snapshot)
    args.registry_sha256 = metrics.sha256(args.registry.read_bytes())
    with pytest.raises(ValueError, match="leaking family"):
        review.validate_registry(args, [task], snapshot)


def test_pilot_check_never_exports_partial_splits(forms, tmp_path):
    people = tmp_path / "participants.csv"
    rows = people.read_text().splitlines()
    omitted = next(r.split(",")[0] for r in rows if ",test," in r)
    for file in (people, tmp_path / "judgments.csv"):
        file.write_text(
            "".join(
                line
                for line in file.read_text().splitlines(True)
                if not line.startswith(omitted + ",")
            )
        )
    result = import_study.pilot_check(tmp_path, forms)
    assert not result["all_splits_present"]
    assert result["completed_slots"] + result["skip"] == result["included"] * len(forms.offsets)
    assert "test_only" not in json.dumps(result)
    with pytest.raises(DataError):
        import_study.export(tmp_path, forms)
    assert not (tmp_path / "release").exists()


def test_pilot_check_requires_both_permissions(forms, tmp_path):
    path = tmp_path / "participants.csv"
    path.write_text(path.read_text().replace(",yes,yes,yes,", ",yes,yes,no,", 1))
    with pytest.raises(ValueError):
        import_study.pilot_check(tmp_path, forms)
