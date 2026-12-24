"""Append verified overlay to the isolated, already imported local v1 graph."""

import json
from hashlib import sha256

from dotenv import dotenv_values
from neo4j import GraphDatabase

from backend.app.services.context_graph import DOC, GEN, TYPES, VERSION, graph
from backend.app.services.graph_service import GRAPH_SCHEMA, OccupationalGraph, import_graph
from scripts.neo4j_lab import CONFIG, URI

BASE = f"{GRAPH_SCHEMA}:{GEN}"


def overlay():
    g = graph()
    nodes = []
    edges = []

    def uid(key):
        kind, ident = key.split(":", 1)
        if kind == "Occupation":
            return BASE + ":occupation:" + ident
        return VERSION + ":" + key

    for k, n in g["nodes"].items():
        if n["kind"] != "Occupation":
            nodes.append(dict(uid=uid(k), generation=VERSION, **n))
    for code, rows in g["rows"].items():
        for r in rows:
            k = r["key"]
            src = uid("Task:" + r["task_id"]) if "task_id" in r else uid("Occupation:" + code)
            ident = f"{VERSION}:{r['source_file']}:{r['source_row']}"
            edges.append(
                dict(
                    uid=sha256(ident.encode()).hexdigest(),
                    generation=VERSION,
                    source_uid=src,
                    target_uid=uid(k),
                    type=TYPES[g["nodes"][k]["kind"]],
                    properties=dict(**r, release="31.0", occupation_id=code),
                )
            )
    assert len({e["uid"] for e in edges}) == len(edges)
    return OccupationalGraph(
        dict(
            graph_generation=VERSION,
            catalogue_generation=GEN,
            source=json.loads((DOC / "graph.json").read_bytes())["before"]["source"],
        ),
        tuple(nodes),
        tuple(edges),
    )


def main():
    cfg = dotenv_values(CONFIG, interpolate=False)
    assert cfg["NEO4J_URI"] == URI and not CONFIG.is_symlink()
    g = overlay()
    with (
        GraphDatabase.driver(URI, auth=("neo4j", cfg["NEO4J_PASSWORD"])) as driver,
        driver.session(database="neo4j") as s,
    ):

        def count(q, gen):
            return s.run(q, v=gen).single()[0]

        nodes = "MATCH (n:CareerGraphEntity {generation:$v}) RETURN count(n)"
        edges = "MATCH ()-[r {generation:$v}]->() RETURN count(r)"
        assert count(nodes, BASE) == 10050 and count(edges, BASE) == 251592
        for _ in range(2):
            import_graph(driver, g)
            assert count(nodes, VERSION) == len(g.nodes) and count(edges, VERSION) == len(
                g.relationships
            )
            print(len(g.nodes), len(g.relationships), flush=True)
        expected = {"career_graph_generation_uid", "career_graph_entity_uid"}
        for q in ["SHOW CONSTRAINTS WHERE type='UNIQUENESS'", "SHOW INDEXES WHERE state='ONLINE'"]:
            assert expected <= {r["name"] for r in s.run(q)}
        actual = {
            r["uid"]: (r["a"], r["b"], r["t"], r["file"], r["no"])
            for r in s.run(
                """MATCH (a)-[r {generation:$v}]->(b)
            RETURN a.uid AS a,b.uid AS b,r.uid AS uid,type(r) AS t,
            r.source_file AS file,r.source_row AS no""",
                v=VERSION,
            )
        }
        assert len(actual) == len(g.relationships)
        for e in g.relationships:
            p = e["properties"]
            assert actual[e["uid"]] == (
                e["source_uid"],
                e["target_uid"],
                e["type"],
                p["source_file"],
                p["source_row"],
            )
        print(
            s.run(
                """MATCH (o:Occupation)-[a:PERFORMS_TASK]->(t:Task)-[b:MAPS_TO_DWA]->(d:DWA)
            WHERE b.generation=$v AND o.occupation_id='17-2071.00'
            RETURN o.title,d.name,a.source_row,b.source_row ORDER BY a.source_row LIMIT 2""",
                v=VERSION,
            ).data()
        )


if __name__ == "__main__":
    main()
