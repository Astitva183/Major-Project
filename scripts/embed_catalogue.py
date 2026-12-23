"""Explicit offline graph embedding build. Download only on request."""

import argparse
import json
import sys

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.services.embeddings import EmbeddingsUnavailable, build_index, load_encoder
from backend.app.services.graph_service import build_graph


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-download", action="store_true", help="Download the pinned model")
    args = parser.parse_args(argv)
    settings = get_settings()
    try:
        graph = build_graph(settings.catalogue_path)
        encoder = load_encoder(allow_download=args.allow_download)
        metadata = build_index(graph, settings.embedding_path, encoder)
    except (CatalogueUnavailable, EmbeddingsUnavailable, ImportError, OSError, ValueError):
        print(
            "Embedding build failed. Check catalogue, model, dependencies and storage.",
            file=sys.stderr,
        )
        return 1
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
