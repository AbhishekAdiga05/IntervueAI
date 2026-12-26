# IntervueAI Benchmarking & RAG Evaluation Suite

An isolated benchmarking and evaluation module for IntervueAI's RAG retrieval and interview question generation pipeline. It reuses the production chunking, embedding, vector store, and interviewer chain configurations without modifying or interfering with the production application.

---

## Architecture

```
benchmarks/
├── config.py                # BenchmarkConfig (dataset version, model/embedding metadata, K, iterations)
├── dataset/
│   ├── generator.py         # Reproducible synthetic dataset (10 resumes, 10 JDs, 50 queries)
│   └── data.json            # Materialized ground-truth dataset with manually labelled chunk markers
├── metrics/
│   ├── retrieval.py         # Precision@K, Recall@K, MRR, Context Relevance
│   └── generation.py        # Question quality rubric (0-5), Faithfulness (0-1), Duplication rate
├── runner.py                # Executes retrieval & LLM benchmarks with time.perf_counter() & retries
├── report.py                # Aggregates metrics via pandas -> CSV, JSON, Markdown
├── run_benchmarks.py        # CLI entrypoint
├── reports/                 # Generated outputs (CSV, JSON, Markdown)
└── tests/
    └── test_benchmarks.py   # Automated verification tests (pytest / unittest compatible)
```

---

## Evaluation Metrics & Rubric

### 1. RAG Retrieval (Evaluated against Manually Labelled Ground-Truth Chunks)
- **Precision@5 & Precision@3 (Production K):** Fraction of top-K retrieved chunks containing a ground-truth `expected_chunk_markers` match.
- **Recall@5 & Recall@3:** Fraction of ground-truth chunk markers retrieved within the top-K chunks.
- **Mean Reciprocal Rank (MRR):** Mean of `1 / rank` of the first relevant chunk across all queries.
- **Context Relevance (0–1):** `0.5 * mean_cosine_similarity(query, top_k_chunks) + 0.5 * Precision@K`.

### 2. Performance & Reliability
All timings use `time.perf_counter()` and separate retrieval from LLM generation:
- **Document Processing Time:** `split_documents(chunk_size=300, chunk_overlap=30)`.
- **Embedding Generation Time:** `LocalChromaEmbeddings` (`chromadb-default-onnx-all-MiniLM-L6-v2`).
- **Vector Retrieval Latency (Mean, P50, P95):** `retriever.invoke(topic)`.
- **LLM Generation Latency (Mean, P50, P95):** `InterviewerWithMemory.invoke(...)` via `ChatGroq`.
- **End-to-End Latency:** `retrieval_latency_ms + llm_generation_latency_ms`.
- **Success / Failure Rate:** Tracked separately for retrieval and LLM calls, with exponential backoff on HTTP 429 / rate-limit errors.

### 3. Question Generation Quality Rubric
- **Resume Relevance (0–5):** `0.65 * scaled_cosine_sim(question, resume) + 0.35 * token_overlap`.
- **JD Relevance (0–5):** `0.65 * scaled_cosine_sim(question, jd) + 0.35 * token_overlap`.
- **Technical Accuracy (0–5):** Interrogative syntax (1.5) + expected domain keyword coverage (2.5) + coherent length (1.0).
- **Difficulty Appropriateness (0–5):** Alignment with target `level` and `difficulty` depth markers.
- **Faithfulness (0–1):** `0.4 * lexical_grounding_in_retrieved_chunks + 0.6 * max_cosine_sim_to_retrieved_chunks`.
- **Duplication Rate (0–1):** Pairwise similarity (`max(Jaccard, cosine) >= 0.80`) across generated questions per domain.

---

## How to Run

### 1. Install Benchmark Dependencies (Optional for `pytest` / `ragas`)
```powershell
python -m pip install -r benchmarks/requirements.txt
```

### 2. Regenerate the Synthetic Dataset (Optional — already materialized)
```powershell
python -m benchmarks.dataset.generator
```

### 3. Run the Full Benchmark Suite (Retrieval + Groq LLM)
Requires `GROQ_API_KEY` in `backend/.env` or environment:
```powershell
python -m benchmarks.run_benchmarks --retrieval-iterations 3 --llm-iterations 2 --llm-max-queries 20 --request-delay 1.0
```

### 4. Run Retrieval-Only Benchmarks (No API Calls)
```powershell
python -m benchmarks.run_benchmarks --retrieval-only --retrieval-iterations 3
```

### 5. Run Automated Benchmark Tests
With `pytest` (if installed):
```powershell
pytest benchmarks/tests/test_benchmarks.py -v
```
Or with standard library `unittest`:
```powershell
python -m unittest discover -s benchmarks/tests -v
```
