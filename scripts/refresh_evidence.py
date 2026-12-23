"""Explicitly refresh from the current verified catalogue; never crawl remote sources."""

import json

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.evidence_corpus import ingest
from backend.app.services.retrieval import build_index


def main():
    settings = get_settings()
    try:
        snapshot = CatalogueRepository(settings.catalogue_path).snapshot()
        ingest(snapshot, settings.evidence_path)
        print(
            json.dumps(
                build_index(snapshot, settings.evidence_path, settings.chroma_path), indent=2
            )
        )
    except Exception:
        raise SystemExit("Refresh failed; previous index pointer remains unchanged.") from None


if __name__ == "__main__":
    main()
