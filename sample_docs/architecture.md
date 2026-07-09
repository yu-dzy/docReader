# Ask My Docs Architecture

Ask My Docs uses hybrid retrieval.

The lexical search uses SQLite FTS5.

The semantic search uses a vector index.

The system combines lexical and vector results with Reciprocal Rank Fusion.

The system validates citations after generation.

If evidence is missing, the system says: I don't know based on the provided documents.