# IntervueAI RAG & Performance Evaluation Report

**Generated (UTC):** 2026-12-09T07:57:34.652909+00:00  
**Dataset Version:** `1.0.0` (10 resumes, 10 job descriptions, 50 queries, 61 chunks)  
**LLM Model:** `qwen/qwen3.8-27b` (temperature `0.7`)  
**Embedding Model:** `chromadb-default-onnx-all-MiniLM-L6-v2`  
**Chunking Config:** `chunk_size=300`, `chunk_overlap=30`  
**Retrieval Config:** `eval_k=5`, `production_k=3`  

---

## 1. Executive Summary

| Metric | Value |
|---|---|
| Test Queries | 50 |
| Documents Processed | 20 (61 chunks) |
| Precision@5 | 0.36 |
| Recall@5 | 1.0 |
| MRR | 0.9023 |
| Context Relevance | 0.3595 |
| Faithfulness | 0.7237 |
| Avg Retrieval Latency | 241.3099 ms |
| Avg LLM Generation Latency | 5585.8094 ms |
| Overall Request Failure Rate | 0.0% |
| Question Quality Score (0-5) | 3.927 |

---

## 2. RAG Retrieval Evaluation (Ground-Truth Labelled Chunks)

Retrieval is evaluated deterministically against manually labelled ground-truth chunk markers in `benchmarks/dataset/data.json`.

| Metric | K=5 (Benchmark) | K=3 (Production) |
|---|---|---|
| Precision@K | 0.36 | 0.52 |
| Recall@K | 1.0 | 0.9 |
| Mean Reciprocal Rank (MRR) | 0.9023 | - |
| Context Relevance (0-1) | 0.3595 | - |

---

## 3. Latency & Reliability Breakdown (Retrieval vs. Generation)

Vector retrieval accounts for **4.14%** (241.3099 ms) of end-to-end turn latency, while Groq LLM generation accounts for **95.86%** (5585.8094 ms).

| Stage | Mean (ms) | P50 / Median (ms) | P95 (ms) |
|---|---|---|---|
| Document Processing (Splitting) | 0.188 | - | - |
| Embedding Generation (Doc Chunks) | 445.622 | - | - |
| Query Embedding | 237.3975 | - | - |
| Vector Retrieval (`Chroma.similarity`) | 241.3099 | 234.9025 | 284.8583 |
| LLM Question Generation (`ChatGroq`) | 5585.8094 | 4631.8145 | 13747.7657 |
| End-to-End (Retrieval + LLM) | 5834.9706 | 4888.2205 | 13999.9919 |

### Request Reliability
- **Total Requests:** 190 (Successful: 190, Failed: 0)
- **Success Rate:** 100.0% | **Failure Rate:** 0.0%
- **Retrieval Requests:** 150 (Failure Rate: 0.0%)
- **LLM Requests:** 40 (Failure Rate: 0.0%)
- **Observed LLM Errors:**
  - `RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kx0krgsmehzbf2bzhdsaesnm` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Used 746, Requested 288. Please try again in 2.04s. Need more tokens? Upg`
  - `RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kx0krgsmehzbf2bzhdsaesnm` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Used 779, Requested 288. Please try again in 4.02s. Need more tokens? Upg`

---

## 4. Question Generation Quality Rubric

Each generated question is scored on a 0–5 rubric combining embedding cosine similarity (`LocalChromaEmbeddings`) and deterministic domain/structural checks:
- **Resume Relevance (0–5):** 65% scaled cosine similarity to candidate resume + 35% technical term overlap.
- **Job Description Relevance (0–5):** 65% scaled cosine similarity to JD + 35% technical term overlap.
- **Technical Accuracy (0–5):** Interrogative structure (1.5) + expected domain keyword coverage (2.5) + coherent length (1.0).
- **Difficulty Appropriateness (0–5):** Alignment with target `level` and `difficulty` depth indicators.
- **Faithfulness (0–1):** 40% lexical term grounding in retrieved RAG chunks + 60% max semantic similarity to retrieved chunks.
- **Duplication Rate (0–1):** Pairwise similarity (`max(Jaccard, cosine) >= 0.80`) across questions in the same domain.

| Quality Dimension | Measured Score |
|---|---|
| Evaluated Questions | 40 |
| Resume Relevance (0-5) | 4.0722 |
| JD Relevance (0-5) | 3.0205 |
| Technical Accuracy (0-5) | 4.596 |
| Difficulty Appropriateness (0-5) | 4.0187 |
| Overall Question Quality (0-5) | 3.927 |
| Faithfulness (0-1) | 0.7237 |
| Duplication Rate (0-1) | 0.2333 |
| Non-Duplication Score (0-5) | 3.83 |

---

## 5. Per-Domain Retrieval Breakdown

| Domain | Precision@5 | Recall@5 | MRR | Context Relevance | Avg Retrieval (ms) |
|---|---|---|---|---|---|
| `appsec_iam` | 0.440 | 1.000 | 0.640 | 0.394 | 248.79 |
| `data_engineering` | 0.440 | 1.000 | 0.750 | 0.411 | 242.84 |
| `devops_k8s` | 0.320 | 1.000 | 0.867 | 0.367 | 240.34 |
| `frontend_nextjs` | 0.400 | 1.000 | 1.000 | 0.353 | 236.57 |
| `fullstack_node` | 0.320 | 1.000 | 0.900 | 0.345 | 246.90 |
| `ml_rag` | 0.320 | 1.000 | 1.000 | 0.342 | 234.61 |
| `mobile_ios` | 0.400 | 1.000 | 1.000 | 0.395 | 243.23 |
| `python_backend` | 0.320 | 1.000 | 1.000 | 0.330 | 237.03 |
| `qa_performance` | 0.320 | 1.000 | 1.000 | 0.348 | 240.90 |
| `sre_observability` | 0.320 | 1.000 | 0.867 | 0.311 | 241.88 |
