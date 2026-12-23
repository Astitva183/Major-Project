"""Versioned local Sentence Transformer index over occupational graph entity labels."""

import hashlib
import io
import json
import os
import re
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
INDEX_SCHEMA = "graph-label-embeddings-v1"
DIMENSION = 384


class EmbeddingsUnavailable(Exception):
    """Missing, corrupt, incompatible or unavailable local embedding resources."""


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def entity_rows(graph):
    # Names, not descriptions: text is short and does not import incidental definition examples.
    return [
        (node["uid"], node["name"])
        for node in graph.nodes
        if node["kind"] in {"Skill", "Interest", "Activity"}
    ]


@lru_cache(maxsize=1)
def local_encoder():
    return load_encoder(allow_download=False)


def load_encoder(*, allow_download=False):
    """Load only the pinned public model; never download at application runtime."""
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(
            MODEL_ID,
            revision=MODEL_REVISION,
            local_files_only=not allow_download,
            trust_remote_code=False,
            device="cpu",
        )
    except Exception as exc:
        raise EmbeddingsUnavailable("Local Sentence Transformer is unavailable") from exc


def encode(encoder, texts):
    import numpy as np

    try:
        matrix = np.asarray(
            encoder.encode(
                texts,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
                batch_size=64,
            ),
            dtype=np.float32,
        )
    except Exception as exc:
        raise EmbeddingsUnavailable("Sentence Transformer encoding failed") from exc
    if (
        matrix.shape != (len(texts), DIMENSION)
        or not np.isfinite(matrix).all()
        or not np.allclose(np.linalg.norm(matrix, axis=1), 1.0, atol=1e-4)
    ):
        raise EmbeddingsUnavailable("Encoder returned invalid vectors")
    return matrix


def _manifest(graph, rows):
    return {
        "schema": INDEX_SCHEMA,
        "graph_generation": graph.metadata["graph_generation"],
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "dimension": DIMENSION,
        "rows": len(rows),
        "labels_sha256": _sha(_json(rows)),
    }


def build_index(graph, root, encoder):
    """Publish an immutable, checksummed index, replacing CURRENT only on success."""
    import numpy as np

    root = Path(root)
    rows = entity_rows(graph)
    if not rows:
        raise EmbeddingsUnavailable("The graph contains no embeddable entities")
    matrix = encode(encoder, [name for _, name in rows])
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as staging:
        stage = Path(staging)
        vectors = stage / "vectors.npy"
        np.save(vectors, matrix, allow_pickle=False)
        metadata = {**_manifest(graph, rows), "vectors_sha256": _sha(vectors.read_bytes())}
        payload = _json(metadata)
        generation = _sha(payload)
        (stage / "manifest.json").write_bytes(payload)
        target = root / generation
        # Reuse an existing version only after validating it.
        if target.exists():
            _read_index(graph, root, generation)
        else:
            # Rename a complete directory, not individual files.
            os.rename(stage, target)
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as pointer:
            pointer.write(_json({"generation": generation}))
            path = Path(pointer.name)
        try:
            os.replace(path, root / "CURRENT.json")
        finally:
            path.unlink(missing_ok=True)
    return metadata


@dataclass(frozen=True)
class EmbeddingIndex:
    metadata: dict
    uids: tuple[str, ...]
    vectors: object

    def similarities(self, encoder, texts):
        try:
            return encode(encoder, texts) @ self.vectors.T
        except Exception as exc:
            raise EmbeddingsUnavailable("Semantic encoding failed") from exc


def _read_index(graph, root, generation):
    import numpy as np

    if not isinstance(generation, str) or not re.fullmatch("[a-f0-9]{64}", generation):
        raise EmbeddingsUnavailable("Invalid embedding generation")
    folder = (Path(root) / generation).resolve()
    if folder.parent != Path(root).resolve():
        raise EmbeddingsUnavailable("Invalid embedding path")
    payload = (folder / "manifest.json").read_bytes()
    if _sha(payload) != generation:
        raise EmbeddingsUnavailable("Embedding manifest checksum mismatch")
    metadata = json.loads(payload)
    rows = entity_rows(graph)
    expected = _manifest(graph, rows)
    if any(metadata.get(key) != val for key, val in expected.items()):
        raise EmbeddingsUnavailable("Embedding index is incompatible with the current graph")
    file = folder / "vectors.npy"
    data = file.read_bytes()
    if _sha(data) != metadata.get("vectors_sha256"):
        raise EmbeddingsUnavailable("Embedding vectors checksum mismatch")
    # Read the exact bytes checked above; do not allow pickle data.
    vectors = np.load(io.BytesIO(data), allow_pickle=False)
    if (
        vectors.dtype != np.float32
        or vectors.shape != (len(rows), DIMENSION)
        or not np.isfinite(vectors).all()
        or not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-4)
    ):
        raise EmbeddingsUnavailable("Embedding vectors are invalid")
    vectors.flags.writeable = False
    return EmbeddingIndex(metadata, tuple(uid for uid, _ in rows), vectors)


def read_index(graph, root):
    try:
        pointer = json.loads((Path(root) / "CURRENT.json").read_bytes())
        return _read_index(graph, root, pointer["generation"])
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError, EOFError) as exc:
        raise EmbeddingsUnavailable("Embedding index missing or corrupt") from exc
