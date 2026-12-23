"""Deterministic PyG graph export using only public, verified catalogue facts."""

import json
from dataclasses import dataclass

import torch

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.embeddings import DIMENSION, read_index
from backend.app.services.graph_service import graph_from_snapshot
from backend.app.services.ranking.graph import GraphIndex

GRAPH_FEATURE_SCHEMA = "public-career-concept-gcn-v1"
KINDS = ("Occupation", "Skill", "Interest", "Activity")
NODE_DIM = DIMENSION + len(KINDS)


@dataclass
class GraphTensors:
    x: torch.Tensor
    edge_index: torch.Tensor
    occupation_indices: torch.Tensor
    occupation_ids: tuple[str, ...]
    career_centroids: torch.Tensor
    metadata: dict


def export_graph(graph, embeddings):
    """Public graph is transductive across the fixed occupation catalogue.

    Exclude software nodes (no semantic vectors) and unsupported rating edges;
    collapse multi-scale duplicate endpoints and add both directions. GCNConv
    supplies self loops. No student IDs, labels or interactions enter the graph.
    """
    nodes = [node for node in graph.nodes if node["kind"] in KINDS]
    uids = {node["uid"]: i for i, node in enumerate(nodes)}
    embedding_rows = {uid: i for i, uid in enumerate(embeddings.uids)}
    x = torch.zeros((len(nodes), NODE_DIM), dtype=torch.float32)
    occupations = []
    for i, node in enumerate(nodes):
        kind = node["kind"]
        x[i, DIMENSION + KINDS.index(kind)] = 1
        if kind == "Occupation":
            occupations.append((node["occupation_id"], i))
        else:
            x[i, :DIMENSION] = torch.tensor(embeddings.vectors[embedding_rows[node["uid"]]])
    occupations.sort()
    occupation_ids = tuple(code for code, _ in occupations)
    occupation_indices = torch.tensor([i for _, i in occupations], dtype=torch.long)
    pairs = set()
    incoming = GraphIndex.build(graph).incoming
    for uid, edges in incoming.items():
        if uid not in uids:
            continue
        for edge in edges:
            pairs.add((uids[edge["source_uid"]], uids[uid]))
    directions = sorted(pairs | {(b, a) for a, b in pairs})
    edge_index = torch.tensor(directions, dtype=torch.long).reshape(-1, 2).T.contiguous()
    # Deterministic profile-to-neighbor cosine comparison baseline.
    centroids = torch.zeros((len(nodes), DIMENSION), dtype=torch.float32)
    for occupation, concept in sorted(pairs):
        centroids[occupation] += x[concept, :DIMENSION]
    centroids = torch.nn.functional.normalize(centroids[occupation_indices], dim=1)
    return GraphTensors(
        x,
        edge_index,
        occupation_indices,
        occupation_ids,
        centroids,
        {
            "feature_schema": GRAPH_FEATURE_SCHEMA,
            "catalogue_generation": graph.metadata["catalogue_generation"],
            "graph_generation": graph.metadata["graph_generation"],
            "embedding_vectors_sha256": embeddings.metadata["vectors_sha256"],
            "embedding_model": embeddings.metadata["model_id"],
            "embedding_revision": embeddings.metadata["model_revision"],
            "node_count": len(nodes),
            "undirected_edge_count": len(pairs),
            "occupation_count": len(occupation_ids),
        },
    )


def load_graph():
    settings = get_settings()
    snapshot = CatalogueRepository(settings.catalogue_path).snapshot()
    graph = graph_from_snapshot(snapshot)
    return export_graph(graph, read_index(graph, settings.embedding_path))


def main():
    graph = load_graph()
    print(
        json.dumps(
            {
                **graph.metadata,
                "x_shape": list(graph.x.shape),
                "edge_index_shape": list(graph.edge_index.shape),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
