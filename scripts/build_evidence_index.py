"""Build and publish an optional local Chroma index; no runtime downloads."""

import json

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.retrieval import build_index


def main():
    settings = get_settings()
    try:
        snapshot = CatalogueRepository(settings.catalogue_path).snapshot()
        print(
            json.dumps(
                build_index(snapshot, settings.evidence_path, settings.chroma_path), indent=2
            )
        )
    except Exception:
        raise SystemExit(
            "Index build failed; check corpus, local encoder, Chroma extras and storage."
        ) from None


if __name__ == "__main__":
    main()
