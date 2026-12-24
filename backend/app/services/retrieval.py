"""Local Chroma retrieval; only canonical source passages can leave the service."""

import json
import math
import re
from pathlib import Path
from uuid import uuid4

from backend.app.schemas.evidence import EvidenceResponse, RetrievedPassage
from backend.app.services.context_graph import GEN
from backend.app.services.embeddings import (
    DIMENSION,
    MODEL_ID,
    MODEL_REVISION,
    encode,
    local_encoder,
)
from backend.app.services.evidence_corpus import (
    EvidenceUnavailable,
    atomic_write,
    canonical,
    digest,
    occupation_passages,
    read_corpus,
)

INDEX_SCHEMA = "chroma-occupational-evidence-v3"
MIN_SIMILARITY = 0.30  # Provisional threshold, not a validated relevance guarantee.


def embedding_text(passage):
    # Keep excerpts unchanged for citation; MiniLM applies its own token limit.
    return f"{passage.title}: {passage.topic}. {passage.excerpt}"


def client_for(root):
    import chromadb
    from chromadb.config import Settings

    return chromadb.PersistentClient(
        path=str(Path(root) / "db"), settings=Settings(anonymized_telemetry=False)
    )


def build_index(snapshot, corpus_root, root, encoder=None):
    rows, corpus_meta = read_corpus(snapshot, corpus_root)
    encoder = encoder if encoder is not None else local_encoder()
    root = Path(root) / ("v3" if snapshot.generation == GEN else "")
    root.mkdir(parents=True, exist_ok=True)
    metadata = {
        "schema": INDEX_SCHEMA,
        "catalogue_generation": snapshot.generation,
        "corpus_sha256": corpus_meta["corpus_sha256"],
        "rows": len(rows),
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "dimension": DIMENSION,
        "distance": "cosine",
    }
    generation = digest(canonical(metadata))
    client = client_for(root)
    # Build isolated collection; publish pointer only after all adds complete.
    name = "evidence-" + uuid4().hex
    collection = client.create_collection(
        name,
        embedding_function=None,
        metadata=metadata,
        configuration={"hnsw": {"space": "cosine"}},
    )
    try:
        for start in range(0, len(rows), 128):
            batch = rows[start : start + 128]
            vectors = encode(encoder, [embedding_text(p) for p in batch])
            collection.add(
                ids=[p.evidence_id for p in batch],
                embeddings=vectors.tolist(),
                documents=[p.excerpt for p in batch],
                metadatas=[{"occupation_id": p.occupation_id, "topic": p.topic} for p in batch],
            )
        if collection.count() != len(rows):
            raise EvidenceUnavailable("Incomplete evidence collection")
        atomic_write(
            root / "CURRENT.json",
            canonical(
                {
                    "generation": generation,
                    "collection": name,
                    "metadata": metadata,
                }
            ),
        )
    except Exception:
        # No published pointer changes; discard failed staging collection.
        client.delete_collection(name)
        raise
    return metadata


def open_index(snapshot, root):
    root = Path(root) / ("v3" if snapshot.generation == GEN else "")
    try:
        pointer = json.loads((root / "CURRENT.json").read_bytes())
        metadata = pointer["metadata"]
        name = pointer["collection"]
        if (
            not re.fullmatch(r"evidence-[a-f0-9]{32}", name)
            or pointer["generation"] != digest(canonical(metadata))
            or metadata["schema"] != INDEX_SCHEMA
            or metadata["catalogue_generation"] != snapshot.generation
            or metadata["model_id"] != MODEL_ID
            or metadata["model_revision"] != MODEL_REVISION
            or metadata["dimension"] != DIMENSION
            or metadata["distance"] != "cosine"
            or not isinstance(metadata["rows"], int)
            or metadata["rows"] < 1
            or not (root / "db" / "chroma.sqlite3").is_file()
        ):
            raise EvidenceUnavailable("Incompatible evidence index")
        collection = client_for(root).get_collection(name, embedding_function=None)
        if collection.metadata != metadata or collection.count() != metadata["rows"]:
            raise EvidenceUnavailable("Incomplete or incompatible evidence index")
        return collection, pointer["generation"]
    except EvidenceUnavailable:
        raise
    except Exception as exc:
        raise EvidenceUnavailable("Evidence index is unavailable; rebuild locally") from exc


def retrieve(snapshot, root, occupation_id, request, encoder=None):
    collection, generation = open_index(snapshot, root)
    candidates = {
        p.evidence_id: p
        for p in occupation_passages(snapshot, occupation_id)
        if p.topic == request.topic
    }
    passages = []
    if candidates:
        # Query text stays on this machine and is not stored in Chroma.
        encoder = encoder if encoder is not None else local_encoder()
        text = (
            request.query
            or {
                "knowledge": "occupational knowledge areas",
                "tasks": "occupational tasks and duties",
                "detailed": "detailed work activities",
                "preparation": "typical preparation and education observations",
                "overview": "occupation description and work duties",
                "skills": "skills relevant to the occupation",
                "interests": "career interests and preferences",
                "activities": "work activities and tasks",
                "software": "software and technology",
            }[request.topic]
        )
        try:
            vector = encode(encoder, [text])
            result = collection.query(
                query_embeddings=vector.tolist(),
                n_results=min(request.limit, len(candidates)),
                where={"$and": [{"occupation_id": occupation_id}, {"topic": request.topic}]},
                include=["documents", "distances"],
            )
            if len(result["ids"][0]) != min(request.limit, len(candidates)):
                raise EvidenceUnavailable("Incomplete evidence query result")
            found = set()
            for key, doc, distance in zip(
                result["ids"][0],
                result["documents"][0],
                result["distances"][0],
                strict=True,
            ):
                original = candidates.get(key)
                if (
                    original is None
                    or key in found
                    or original.excerpt != doc
                    or not math.isfinite(distance)
                    or not -1e-5 <= distance <= 2.00001
                ):
                    raise EvidenceUnavailable("Evidence index returned inconsistent source data")
                found.add(key)
                similarity = max(-1.0, min(1.0, 1 - distance))
                # A topic-only request deliberately browses the chosen source family.
                if request.query is None or similarity >= MIN_SIMILARITY:
                    passages.append(
                        RetrievedPassage(**original.model_dump(), similarity=round(similarity, 6))
                    )
            passages.sort(key=lambda p: (-p.similarity, p.evidence_id))
        except EvidenceUnavailable:
            raise
        except Exception as exc:
            raise EvidenceUnavailable("Evidence retrieval failed") from exc
    return EvidenceResponse(
        status="ready" if passages else "insufficient_evidence",
        occupation_id=occupation_id,
        index_generation=generation,
        catalogue_generation=snapshot.generation,
        source=snapshot.source,
        attribution=snapshot.attribution,
        passages=passages,
        message=(
            "Retrieved source extracts for exploration, not required qualifications "
            "or assessed skill gaps."
            if passages
            else "No supported passage was retrieved for this topic. Try another topic or query."
        ),
    )
