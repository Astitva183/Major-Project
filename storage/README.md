# Private local storage

Use a private, unsynced PROFILE_DB_PATH for optional SQLite accounts. Keep databases and vector indexes out of Git. Chroma reads chroma/v3/CURRENT.json for [evidence retrieval](../docs/skill_model/restore.md). The graph-label embedding cache is separate.
