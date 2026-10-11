"""Planned Chroma evidence indexing.

Inputs: permissioned passages, metadata and pinned encoder. Outputs: local index
and reproducibility manifest. Requires chunking/deduplication policy plus optional
retrieval/embeddings extras. Never index held-out student labels. Not implemented.
"""
