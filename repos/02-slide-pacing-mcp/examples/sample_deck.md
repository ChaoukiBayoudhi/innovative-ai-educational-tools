---
marp: true
title: RAG Architecture Basics
---

# RAG Architecture Basics

Retrieval-Augmented Generation for grounded LLM systems.

---

## Core Pipeline

A **Retriever** embeds queries into a **Vector Index**, fetches top-$k$ chunks, and passes them into a **Generator** prompt template with explicit citation markers.

- **Dense Retrieval** captures semantic similarity
- **BM25 Sparse Search** handles exact identifiers

---

## Worked Example: Hybrid Scoring

```python
score = 0.6 * dense_cosine + 0.4 * bm25_norm
top_docs = sorted(candidates, key=lambda d: d.score, reverse=True)[:5]
```

Combine exact lexical matches with embedding similarity.

---

## Summary

- Ground answers in retrieved passages.
- Evaluate retrieval recall separately from generation faithfulness.
