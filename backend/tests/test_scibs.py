"""Arithmetic and workflow fixtures only. Never open the survey or update neural weights."""

import json
from types import SimpleNamespace
from xml.etree import ElementTree

import pytest

from ml.prepare_dataset import sha256
from ml.scibs import data
from ml.scibs.mapping import FEATURES, ID


def csv_fixture():
    header = ",".join([ID, *FEATURES, "job", "gender", "stereotype", "total_interest"])
    return (header + "\n001,1,2,3,4,5,.,5,private,unused,0\n2,2,3,4,5,6,7,,x,y,z").encode()


def test_contract():
    rows = data.parse(csv_fixture(), ["job"], ["", "."])
    assert rows[0] == ("1", [1, 2, 3, 4, 5, None], {"job": 5})
    qa = data.summary(rows)
    assert qa["unique_ids"] == 2 and qa["ratings"]["missing"] == 1
    assert qa["features"]["Athletic_SVI"]["missing"] == 1
    assert "private" not in str(qa)


@pytest.mark.parametrize("wrong", [b"0", b"6", b"1.2", b"inf", b"NaN"])
def test_invalid_rating(wrong):
    with pytest.raises(ValueError):
        data.parse(
            csv_fixture().replace(b",5,private", b"," + wrong + b",private"), ["job"], ["", "."]
        )


def test_invalid_header_and_missing_codes():
    for raw, missing in [
        (csv_fixture().replace(b"gender", b"job"), ["", "."]),
        (csv_fixture(), ["", ".", "5.0"]),
    ]:
        with pytest.raises(ValueError):
            data.parse(raw, ["job"], missing)


def test_disjoint_deterministic():
    rows = [(str(i), [i], {"job": 1}) for i in range(20)]
    codes, *parts = data.split(rows, {"job": "code"})
    assert [len(p) for p in parts] == [14, 3, 3]
    assert len({x[0] for p in parts for x, _ in p}) == 20
    assert (codes, *parts) == data.split(rows[::-1], {"job": "code"})
    for extra in [("1", [30], {"job": 1}), ("30", [1], {"job": 1})]:
        with pytest.raises(ValueError):
            data.split(rows + [extra], {"job": "code"})


def test_gate_before_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "parse", lambda *a: pytest.fail("participant access"))
    with pytest.raises(ValueError):
        data.prepare(tmp_path, tmp_path, {})
    (tmp_path / "approval.json").write_text('{"rightsList":[]}')
    with pytest.raises(ValueError):
        data.prepare(tmp_path, tmp_path, {})


def test_review_agreement(tmp_path):
    # Unit test review logic with deliberately non-document bytes.
    audit = {"items": {str(i): {"code": str(i), "exclusion": i == 11} for i in range(12)}}
    digest = sha256(data.encode(audit))
    evidence = b"test-only"
    data.write(tmp_path / "authorization.evidence", evidence)
    approval = dict(
        release_sha256="a" * 64,
        mapping_sha256=digest,
        evidence_sha256=sha256(evidence),
        reuse_basis="fixture only",
        institutional_decision="test",
        permits_training_and_aggregate_reporting=True,
        deidentified=True,
        unique_person_key_confirmed=True,
        coding_confirmed=True,
        missing_tokens=[""],
        reviewers=["A", "B"],
    )
    data.write(tmp_path / "approval.json", data.encode(approval))
    for i, name in enumerate(["A", "B"], 1):
        review = dict(
            reviewer=name,
            mapping_sha256=digest,
            decisions={str(k): str(k) if k < 12 - i else None for k in range(12)},
        )
        data.write(tmp_path / f"review{i}.json", data.encode(review))
    assert len(data.authorize(tmp_path, audit)[1]) == 10
    review["decisions"]["11"] = "11"
    (tmp_path / "review2.json").write_bytes(data.encode(review))
    with pytest.raises(ValueError):
        data.authorize(tmp_path, audit)


@pytest.fixture
def modules():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    from ml.scibs import models, report

    return torch, models, report


def test_training_only_encoder(modules):
    torch, m, _ = modules
    train = torch.tensor([[1.0, 2.0, 3.0, 4.0, 5.0, 6.0], [3.0, 2.0, 3.0, 4.0, 5.0, 6.0]])
    enc = m.fit_encoder(train)
    heldout = torch.tensor([[7.0, float("nan"), 3.0, 4.0, 5.0, 6.0]])
    z = m.transform(heldout, enc)
    assert z.size() == (1, 12) and z[0, 0] == 5 and z[0, 1] == 0 and z[0, 7] == 1
    with pytest.raises(ValueError):
        m.fit_encoder(heldout)


def test_metrics(modules):
    _, _, r = modules
    y = [1, 2, 3, 4, 5] * 2
    perfect = r.student(y, y)
    assert perfect == {"mae": 0, "rmse": 0, "ndcg@5": 1, "ndcg@10": 1}
    assert r.student([1] * 10, y)["ndcg@5"] < 1
    assert r.student([1, 4], [float("nan"), 2]) == {"mae": 2, "rmse": 2}
    assert "ndcg@5" not in r.student([1] * 5, [1] * 5)


def test_ordinal_plumbing_and_final_lock(modules, tmp_path, monkeypatch):
    torch, m, r = modules
    from ml.scibs import __main__ as cli

    graph = SimpleNamespace(
        x=torch.eye(10),
        occupation_ids=list(range(10)),
        occupation_indices=torch.arange(10),
        edge_index=torch.stack([torch.arange(10)] * 2),
        metadata={"test": True},
    )
    # Numerical grid for shape, masking, checkpoint and serialization assertions only.
    grid = [[[v] * 6, [1, 2, 3, 4, 5] * 2] for v in [1, 2]]
    dev = {"train": grid, "valid": grid, "codes": list(range(10))}
    qa = data.summary(
        [(f"private-marker-{i}", x, dict(enumerate(y))) for i, (x, y) in enumerate(grid * 3)]
    )
    sealed = data.encode(dict(test=grid, qa=qa))
    dev["sealed_sha256"] = sha256(sealed)
    monkeypatch.setattr(torch.optim.Adam, "step", lambda self: None)
    monkeypatch.setattr(cli, "fit", lambda dev, graph: m.fit(dev, graph, epochs=2))
    frozen = cli.train(dev, graph, tmp_path, "digest")["frozen_sha256"]
    assert not (tmp_path / "sealed.json").exists()
    data.write(tmp_path / "sealed.json", sealed)
    with pytest.raises(ValueError):
        cli.final(dev, graph, tmp_path, "digest", "wrong")
    assert not (tmp_path / "opened.lock").exists()
    cli.final(dev, graph, tmp_path, "digest", frozen)
    with pytest.raises(FileExistsError):
        cli.final(dev, graph, tmp_path, "digest", frozen)
    for f in ("curves.svg", "comparison.svg"):
        ElementTree.parse(tmp_path / f)
    summary = (tmp_path / "report.md").read_text()
    assert "private-marker" not in summary
    assert "6 records, 6 distinct respondent IDs" in summary
    assert "| Count | 12 | 12 | 12 | 12 | 12 | 0 |" in summary
    assert "Population SD" in summary and "Validation loss" in summary
    assert "curves.svg" in summary and "comparison.svg" in summary
    report = json.loads((tmp_path / "report.json").read_text())
    assert set(report["methods"]) == {"item_mean", "ridge", "gcn", "gmf", "fusion"}
    logits = m.Ordinal("gmf", graph)(torch.zeros(1, 12), torch.arange(10), graph)
    assert (logits.diff(dim=-1) < 0).all()
    y = torch.tensor([[1.0, float("nan")]])
    assert torch.equal(m.loss(logits[:, :2], y), m.loss(logits[:, :1], y[:, :1]))


def test_steward_files(tmp_path, monkeypatch):
    # Exercise only the mechanical step after the separate approval boundary.
    fields = [f"job{i}" for i in range(10)]
    audit = {"items": fields, "generation": "test"}
    lines = [",".join([ID, *FEATURES, *fields, "other"])]
    for n in range(20):
        lines.append(
            ",".join(
                [
                    str(1000 + n),
                    str(1 + n / 10),
                    *(["2"] * 5),
                    *(["3"] * len(fields)),
                    "private-marker",
                ]
            )
        )
    raw = "\n".join(lines).encode()
    (tmp_path / "archive").mkdir()
    data.write(tmp_path / "archive" / "SCIBS.csv", raw)
    data.write(tmp_path / "approval.json", b"test only")
    for i in [1, 2]:
        data.write(tmp_path / f"review{i}.json", b"test only")
    check = SimpleNamespace(release_sha256=sha256(raw), mapping_sha256="test", missing_tokens=[""])
    monkeypatch.setattr(data, "authorize", lambda *_: (check, {k: k for k in fields}))
    assert data.prepare(tmp_path, tmp_path, audit) == dict(train=14, validation=3, test=3, jobs=10)
    dev = data.read(tmp_path / "development.json")
    test = data.read(tmp_path / "sealed.json")
    assert b"private-marker" not in dev + test and b"1000" not in test
    assert json.loads(dev)["sealed_sha256"] == sha256(test)
    assert "qa" not in json.loads(dev) and "test" not in json.loads(dev)
    assert json.loads(test)["qa"]["unique_ids"] == 20


def test_preflight_lists_only_required_inputs(modules, tmp_path):
    from ml.scibs.__main__ import preflight

    (tmp_path / "review1.json").write_text("do-not-echo")
    (tmp_path / "review2.json").touch()
    status = preflight(tmp_path, {})
    assert status == {
        "status": "blocked",
        "missing_or_unusable": ["approval.json", "authorization.evidence", "review2.json"],
    }


def test_exploratory_dedup_uses_mapped_panel_and_missingness():
    from ml.scibs.exploratory import representatives

    selected = {"kept": "code"}
    rows = [
        ("20", [1], {"kept": None, "other": 1}),
        ("3", [1], {"kept": None, "other": 2}),
        ("8", [1], {"kept": 1, "other": 1}),
    ]
    kept = representatives(rows, selected)
    assert kept == representatives(rows[::-1], selected) == rows[1:]
    with pytest.raises(ValueError):
        representatives(rows + [rows[0]], selected)


def test_exploratory_requires_dual_opt_in_and_pinned_mapping(modules):
    from ml.scibs.__main__ import run
    from ml.scibs.exploratory import panel

    for opt, confirmed in [(True, False), (False, True)]:
        with pytest.raises(ValueError):
            run(SimpleNamespace(exploratory=opt, confirm_reuse=confirmed))
    with pytest.raises(ValueError):
        panel({"items": {}})


def test_exploratory_cannot_bypass_formal_review(tmp_path):
    from ml.scibs.exploratory import MODE

    data.write(tmp_path / "development.json", data.encode({"mode": MODE}))
    with pytest.raises(ValueError):
        data.authorize(tmp_path, {})


def test_paired_differences_and_labels(modules):
    torch, _, r = modules
    methods = {"fusion": lambda _: torch.ones(1, 10), "ridge": lambda _: torch.full((1, 10), 2.0)}
    result = r.evaluate(methods, [[[1] * 6, [1] * 10], [[2] * 6, [2] * 10]])
    assert result["fusion_minus_ridge"]["mae"]["mean"] == 0
    assert result["fusion_minus_ridge"]["ndcg@10"]["n"] == 1
    assert b"Exploratory" in r.chart(None, result, exploratory=True)
