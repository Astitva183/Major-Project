"""Planned evidence retrieval using Chroma and Sentence Transformers.

Input: career/skill queries and source filters. Output: ranked passages with URLs,
timestamps and provenance. Requires versioned embeddings and a permissioned index.
No downloads, Chroma clients or model initialization occur in this milestone.
"""
