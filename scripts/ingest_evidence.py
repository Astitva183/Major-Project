"""Build the local reviewed evidence corpus from the verified occupational catalogue."""

import json

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository, CatalogueUnavailable
from backend.app.services.evidence_corpus import EvidenceUnavailable, ingest


def main():
    settings = get_settings()
    try:
        snapshot = CatalogueRepository(settings.catalogue_path).snapshot()
        print(json.dumps(ingest(snapshot, settings.evidence_path), indent=2))
    except (CatalogueUnavailable, EvidenceUnavailable, OSError):
        raise SystemExit(
            "Evidence ingestion failed; check the local catalogue and output path."
        ) from None


if __name__ == "__main__":
    main()
