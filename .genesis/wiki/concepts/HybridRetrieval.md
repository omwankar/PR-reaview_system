---
title: HybridRetrieval
updated: 2026-07-26
---

# HybridRetrieval

Embed diff (256-dim); pgvector HNSW cosine over `code_chunks.embedding` + FTS over `content_tsv`;
merge via reciprocal rank fusion into specialist prompt.

See also: [[SupabaseSpine]], [[SpecialistAgent]]
