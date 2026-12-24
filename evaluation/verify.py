"""Local integrity and smoke checks. No judgments, private records or model training."""

import argparse
import json
from collections import Counter
from statistics import median
from time import perf_counter
from urllib.parse import urlsplit

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.evidence import EvidenceRequest
from backend.app.schemas.profiles import StudentProfile
from backend.app.services import evidence_corpus, graph_service, retrieval
from backend.app.services.embeddings import local_encoder, read_index
from backend.app.services.ranking.baseline import preview
from backend.app.services.ranking.graph import GraphIndex, rank_graph


def check_graph(graph):
    nodes = {n["uid"]: n for n in graph.nodes}
    edges = set()
    for e in graph.relationships:
        props = e["properties"]
        if (
            e["uid"] in edges
            or nodes[e["source_uid"]]["kind"] != "Occupation"
            or e["target_uid"] not in nodes
            or not props["source_file"]
            or props["source_row"] < 2
        ):
            raise ValueError("Invalid graph observation")
        edges.add(e["uid"])
    if len(nodes) != len(graph.nodes):
        raise ValueError("Duplicate entity")
    return {**graph.report(), "entities": dict(Counter(n["kind"] for n in graph.nodes))}


def properties(row):
    return {k: v for k, v in row.items() if v is not None}


def verify_database(driver, graph, database):
    """Stream and compare all imported properties, endpoints and observation IDs."""
    generation = graph.metadata["graph_generation"]
    nodes = {n["uid"]: n for n in graph.nodes}
    edges = {e["uid"]: e for e in graph.relationships}
    with driver.session(database=database) as session:
        meta = session.run(
            "MATCH (g:CareerGraphGeneration {uid:$g}) RETURN properties(g) AS m", g=generation
        ).single(strict=True)["m"]
        if (
            any(meta.get(k) != v for k, v in graph.metadata.items() if k != "source")
            or meta["node_count"] != len(nodes)
            or meta["relationship_count"] != len(edges)
            or any(meta.get("source_" + k) != v for k, v in graph.metadata["source"].items())
        ):
            raise ValueError("Generation mismatch")
        for row in session.run(
            "MATCH (n:CareerGraphEntity {generation:$g}) "
            "RETURN properties(n) AS n, labels(n) AS kinds",
            g=generation,
        ):
            n = row["n"]
            if properties(nodes.pop(n["uid"])) != n or n["kind"] not in row["kinds"]:
                raise ValueError("Entity mismatch")
        for row in session.run(
            """MATCH (a)-[r {generation:$g}]->(b)
            RETURN a.uid AS a,b.uid AS b,type(r) AS kind,properties(r) AS p""",
            g=generation,
        ):
            props = row["p"]
            edge = edges.pop(props.pop("uid"))
            if (row["a"], row["b"], row["kind"], props) != (
                edge["source_uid"],
                edge["target_uid"],
                edge["type"],
                dict(properties(edge["properties"]), generation=generation),
            ):
                raise ValueError("Observation mismatch")
    if nodes or edges:
        raise ValueError("Missing graph records")
    for code in ("29-1141.00", "15-1252.00", "17-2021.00"):
        rows = graph_service.occupation_connections(
            driver, graph.metadata["catalogue_generation"], code, database
        )
        expected = {
            e["uid"]
            for e in graph.relationships
            if e["source_uid"] == f"{generation}:occupation:{code}"
        }
        if not expected or {r["observation"]["uid"] for r in rows} != expected:
            raise ValueError("Traversal mismatch")


def neo(settings, graph, database):
    uri = urlsplit(settings.neo4j_uri)
    if not (
        uri.scheme in {"bolt", "bolt+s", "bolt+ssc"}
        and uri.hostname in {"127.0.0.1", "::1", "localhost"}
        and settings.neo4j_username
        and settings.neo4j_password.get_secret_value()
    ):
        return "blocked: configure an authorized local direct Bolt connection"
    from neo4j import GraphDatabase

    with GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password.get_secret_value()),
    ) as driver:
        driver.verify_connectivity()
        verify_database(driver, graph, database)
    return "verified"


def smoke(settings, snapshot, graph, repo):
    rows, corpus = evidence_corpus.read_corpus(snapshot, settings.evidence_path)
    index = GraphIndex.build(graph)
    embeddings = read_index(graph, settings.embedding_path)
    encoder = local_encoder()
    collection, generation = retrieval.open_index(snapshot, settings.chroma_path)
    if (
        collection.count() != len(rows)
        or collection.metadata["corpus_sha256"] != corpus["corpus_sha256"]
    ):
        raise ValueError("Index size mismatch")
    expected = {p.evidence_id: p for p in rows}
    for offset in range(0, len(rows), 500):
        batch = collection.get(limit=500, offset=offset, include=["documents", "metadatas"])
        for key, doc, meta in zip(
            batch["ids"], batch["documents"], batch["metadatas"], strict=True
        ):
            passage = expected.pop(key, None)
            if (
                passage is None
                or passage.excerpt != doc
                or meta != {"occupation_id": passage.occupation_id, "topic": passage.topic}
            ):
                raise ValueError("Evidence mismatch")
    if expected:
        raise ValueError("Missing evidence")
    queries = [
        retrieval.retrieve(
            snapshot,
            settings.chroma_path,
            code,
            EvidenceRequest(topic="skills", query=query),
            encoder,
        )
        for query in ("communication", None)
        for code in ("29-1141.00", "15-1252.00", "17-2021.00")
    ]
    fixtures = (PROJECT_ROOT / "evaluation/fixtures/professor_profiles.json").read_bytes()
    profiles = [
        StudentProfile.model_validate(x["profile"]) for x in json.loads(fixtures)["profiles"]
    ]
    methods = {
        "lexical": lambda p: preview(p, repo),
        "graph": lambda p: rank_graph(p, snapshot, index),
        "semantic_graph": lambda p: rank_graph(
            p, snapshot, index, embedding_index=embeddings, encoder=encoder
        ),
    }
    from evaluation.compare import public_methods

    offline = public_methods(snapshot, index, embeddings, encoder, {})
    pool = tuple(snapshot.offsets)
    result = {}
    for name, fn in methods.items():
        times = []
        empty = 0
        for profile in profiles:
            start = perf_counter()
            response = fn(profile)
            times.append(1000 * (perf_counter() - start))
            empty += not response.suggestions
            if offline[name](profile, pool)[:8] != [
                r.occupation.occupation_id for r in response.suggestions
            ]:
                raise ValueError("Evaluator and production order disagree")
        result[name] = {"median_ms": median(times), "empty": empty, "n": len(times)}
    return {
        "scope": "fictional software checks only",
        "preview_orders_verified": len(profiles) * len(methods),
        "fixtures_sha256": evidence_corpus.digest(fixtures),
        "timings": result,
        "embeddings": embeddings.metadata,
        "corpus": corpus["corpus_sha256"],
        "verified_documents": len(rows),
        "index_generation": generation,
        "retrieval_counts": [len(r.passages) for r in queries],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="neo4j")
    parser.add_argument("--neo4j", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    settings = get_settings()
    repo = CatalogueRepository(settings.catalogue_path)
    snapshot = repo.snapshot()
    graph = graph_service.graph_from_snapshot(snapshot)
    print(json.dumps(check_graph(graph)), flush=True)
    if args.neo4j:
        try:
            status = neo(settings, graph, args.database)
        except Exception:
            parser.error("Neo4j connection or integrity check failed")
        print("Neo4j", status, flush=True)
    if args.smoke:
        print(json.dumps(smoke(settings, snapshot, graph, repo), indent=2))


if __name__ == "__main__":
    main()
