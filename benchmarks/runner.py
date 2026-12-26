"""Benchmark runner for IntervueAI RAG retrieval and LLM question generation."""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

from backend.chains.interviewer import clear_session_history, create_interviewer
from backend.interview_coach import InterviewCoach
from backend.rag.loader import split_documents
from backend.rag.retriever import LocalChromaEmbeddings, create_retriever
from benchmarks.config import BenchmarkConfig
from benchmarks.dataset.generator import load_dataset
from benchmarks.metrics.generation import compute_duplication_metrics, score_question_quality
from benchmarks.metrics.retrieval import evaluate_retrieval_query


def _sanitize_error(error: Exception) -> str:
    """Return a concise error message without leaking secrets or env vars."""
    msg = f"{type(error).__name__}: {error}"
    for key_name in ("GROQ_API_KEY", "ELEVENLABS_API_KEY", "DATABASE_URL"):
        val = os.getenv(key_name, "")
        if val and len(val) > 4:
            msg = msg.replace(val, "[REDACTED]")
    return msg[:300]


def _is_rate_limit_error(error: Exception) -> bool:
    text = f"{type(error).__name__} {error}".lower()
    return "429" in text or "rate limit" in text or "ratelimit" in text


def _build_domain_documents(domain: dict[str, Any]) -> list[Document]:
    return [
        Document(
            page_content=domain["job_description"].strip(),
            metadata={"source": "Job description", "type": "job_description"},
        ),
        Document(
            page_content=domain["resume_text"].strip(),
            metadata={"source": "Candidate resume", "type": "resume"},
        ),
    ]


def run_benchmark_suite(config: BenchmarkConfig | None = None) -> dict[str, Any]:
    """Execute retrieval and optional LLM generation benchmarks on the synthetic dataset."""
    cfg = config or BenchmarkConfig()
    backend_env = Path(__file__).resolve().parents[1] / "backend" / ".env"
    if backend_env.is_file():
        load_dotenv(backend_env)

    dataset = load_dataset()
    domains_by_id = {d["domain_id"]: d for d in dataset["documents"]}
    queries = dataset["queries"]

    embeddings = LocalChromaEmbeddings()
    domain_stores: dict[str, dict[str, Any]] = {}
    doc_processing_records: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="intervueai-bench-", ignore_cleanup_errors=True) as tmp_dir:
        # 1. Benchmark document processing & embedding generation per domain
        for domain in dataset["documents"]:
            domain_id = domain["domain_id"]
            raw_docs = _build_domain_documents(domain)

            t_proc_start = time.perf_counter()
            chunks = split_documents(
                raw_docs,
                chunk_size=cfg.chunk_size,
                chunk_overlap=cfg.chunk_overlap,
            )
            doc_proc_ms = (time.perf_counter() - t_proc_start) * 1000.0

            chunk_texts = [c.page_content for c in chunks]
            t_emb_start = time.perf_counter()
            chunk_embeddings = embeddings.embed_documents(chunk_texts)
            embed_docs_ms = (time.perf_counter() - t_emb_start) * 1000.0

            # Precompute reference embeddings for resume & JD quality scoring
            resume_emb = embeddings.embed_query(domain["resume_text"])
            jd_emb = embeddings.embed_query(domain["job_description"])

            persist_dir = str(Path(tmp_dir) / domain_id)
            vector_store = Chroma.from_documents(
                documents=chunks,
                embedding=embeddings,
                collection_name=f"bench_{domain_id}",
                persist_directory=persist_dir,
            )
            retriever_eval = create_retriever(vector_store, k=cfg.retrieval_k)

            domain_stores[domain_id] = {
                "retriever": retriever_eval,
                "chunks": chunks,
                "chunk_embeddings": chunk_embeddings,
                "resume_emb": resume_emb,
                "jd_emb": jd_emb,
                "doc_proc_ms": doc_proc_ms,
                "embed_docs_ms": embed_docs_ms,
            }
            doc_processing_records.append(
                {
                    "domain_id": domain_id,
                    "num_chunks": len(chunks),
                    "doc_processing_ms": round(doc_proc_ms, 3),
                    "embedding_generation_ms": round(embed_docs_ms, 3),
                }
            )

        # 2. Benchmark retrieval across all 50 queries x retrieval_iterations
        retrieval_rows: list[dict[str, Any]] = []
        latest_retrieval_by_query: dict[str, dict[str, Any]] = {}

        for iteration in range(1, cfg.retrieval_iterations + 1):
            for q in queries:
                qid = q["query_id"]
                domain_id = q["domain_id"]
                store_info = domain_stores[domain_id]
                retriever = store_info["retriever"]

                t_q_emb_start = time.perf_counter()
                q_emb = embeddings.embed_query(q["topic"])
                query_embed_ms = (time.perf_counter() - t_q_emb_start) * 1000.0

                t_ret_start = time.perf_counter()
                try:
                    retrieved_docs = retriever.invoke(q["topic"])
                    retrieval_ms = (time.perf_counter() - t_ret_start) * 1000.0
                    ret_success = True
                    ret_error = ""
                except Exception as exc:
                    retrieval_ms = (time.perf_counter() - t_ret_start) * 1000.0
                    retrieved_docs = []
                    ret_success = False
                    ret_error = _sanitize_error(exc)

                retrieved_texts = [d.page_content for d in retrieved_docs]
                retrieved_embs = (
                    embeddings.embed_documents(retrieved_texts) if retrieved_texts else []
                )
                ret_metrics = evaluate_retrieval_query(
                    retrieved_docs=retrieved_docs,
                    expected_markers=q["expected_chunk_markers"],
                    expected_sources=q["expected_sources"],
                    query_embedding=q_emb,
                    chunk_embeddings=retrieved_embs,
                    k=cfg.retrieval_k,
                    production_k=cfg.production_k,
                )

                row = {
                    "phase": "retrieval",
                    "iteration": iteration,
                    "query_id": qid,
                    "domain_id": domain_id,
                    "position": q["position"],
                    "level": q["level"],
                    "difficulty": q["difficulty"],
                    "topic": q["topic"],
                    "doc_processing_ms": round(store_info["doc_proc_ms"], 3),
                    "embedding_generation_ms": round(store_info["embed_docs_ms"], 3),
                    "query_embedding_ms": round(query_embed_ms, 3),
                    "retrieval_latency_ms": round(retrieval_ms, 3),
                    "llm_generation_latency_ms": None,
                    "end_to_end_latency_ms": round(retrieval_ms, 3),
                    "retrieval_success": ret_success,
                    "llm_success": None,
                    "error": ret_error,
                    **ret_metrics,
                    "generated_question": "",
                    "resume_relevance_score": None,
                    "jd_relevance_score": None,
                    "technical_accuracy_score": None,
                    "difficulty_appropriateness_score": None,
                    "overall_quality_score": None,
                    "faithfulness_score": None,
                }
                retrieval_rows.append(row)
                latest_retrieval_by_query[qid] = {
                    "docs": retrieved_docs,
                    "doc_embs": retrieved_embs,
                    "retrieval_ms": retrieval_ms,
                    "ret_metrics": ret_metrics,
                }

        # 3. Benchmark LLM question generation (separated from retrieval)
        llm_rows: list[dict[str, Any]] = []
        questions_by_domain: dict[str, list[str]] = {}
        groq_key_present = bool(os.getenv("GROQ_API_KEY", "").strip())
        llm_executed = bool(cfg.run_llm and groq_key_present)

        if llm_executed:
            interviewer = create_interviewer(
                model=cfg.llm_model,
                temperature=cfg.llm_temperature,
            )
            # Sample queries evenly across all 10 domains up to llm_max_queries
            selected_queries = _select_balanced_queries(queries, cfg.llm_max_queries)

            for iteration in range(1, cfg.llm_iterations + 1):
                for q in selected_queries:
                    qid = q["query_id"]
                    domain_id = q["domain_id"]
                    domain = domains_by_id[domain_id]
                    store_info = domain_stores[domain_id]
                    ret_info = latest_retrieval_by_query[qid]
                    evidence = [
                        {
                            "source": str(doc.metadata.get("source", "Job description")),
                            "content": doc.page_content,
                        }
                        for doc in ret_info["docs"][: cfg.production_k]
                        if doc.page_content.strip()
                    ]
                    prompt_input = (
                        f"Start the interview. Ask question 1 about {q['topic']} "
                        f"at {q['difficulty']} difficulty.\n"
                        f"{InterviewCoach._format_evidence(evidence)}"
                    )
                    session_id = f"bench-{domain_id}-{qid}-{iteration}"
                    clear_session_history(session_id)

                    question_text = ""
                    llm_success = False
                    llm_error = ""
                    llm_ms: float | None = None

                    for attempt in range(cfg.max_retries + 1):
                        t_llm_start = time.perf_counter()
                        try:
                            question_text = interviewer.invoke(
                                {
                                    "level": q["level"],
                                    "interview_type": q["interview_type"],
                                    "difficulty": q["difficulty"],
                                    "focus_area": q["position"],
                                    "question_number": 1,
                                    "total_questions": 5,
                                    "input": prompt_input,
                                },
                                config={"configurable": {"session_id": session_id}},
                            )
                            llm_ms = (time.perf_counter() - t_llm_start) * 1000.0
                            llm_success = bool(question_text and question_text.strip())
                            break
                        except Exception as exc:
                            llm_ms = (time.perf_counter() - t_llm_start) * 1000.0
                            llm_error = _sanitize_error(exc)
                            if _is_rate_limit_error(exc) and attempt < cfg.max_retries:
                                time.sleep(2.0 * (attempt + 1))
                                continue
                            break
                        finally:
                            clear_session_history(session_id)

                    if llm_success:
                        questions_by_domain.setdefault(domain_id, []).append(question_text)
                        q_emb = embeddings.embed_query(question_text)
                        ctx_texts = [item["content"] for item in evidence]
                        ctx_embs = ret_info["doc_embs"][: cfg.production_k]
                        quality = score_question_quality(
                            question=question_text,
                            resume_text=domain["resume_text"],
                            job_description=domain["job_description"],
                            expected_keywords=q["expected_keywords"],
                            level=q["level"],
                            difficulty=q["difficulty"],
                            retrieved_contexts=ctx_texts,
                            question_embedding=q_emb,
                            resume_embedding=store_info["resume_emb"],
                            jd_embedding=store_info["jd_emb"],
                            context_embeddings=ctx_embs,
                        )
                        e2e_ms = ret_info["retrieval_ms"] + (llm_ms or 0.0)
                    else:
                        quality = {
                            "resume_relevance_score": None,
                            "jd_relevance_score": None,
                            "technical_accuracy_score": None,
                            "difficulty_appropriateness_score": None,
                            "overall_quality_score": None,
                            "faithfulness_score": None,
                        }
                        e2e_ms = None

                    llm_rows.append(
                        {
                            "phase": "generation",
                            "iteration": iteration,
                            "query_id": qid,
                            "domain_id": domain_id,
                            "position": q["position"],
                            "level": q["level"],
                            "difficulty": q["difficulty"],
                            "topic": q["topic"],
                            "doc_processing_ms": round(store_info["doc_proc_ms"], 3),
                            "embedding_generation_ms": round(store_info["embed_docs_ms"], 3),
                            "query_embedding_ms": None,
                            "retrieval_latency_ms": round(ret_info["retrieval_ms"], 3),
                            "llm_generation_latency_ms": round(llm_ms, 3) if llm_ms is not None else None,
                            "end_to_end_latency_ms": round(e2e_ms, 3) if e2e_ms is not None else None,
                            "retrieval_success": True,
                            "llm_success": llm_success,
                            "error": llm_error,
                            **ret_info["ret_metrics"],
                            "generated_question": question_text,
                            **quality,
                        }
                    )

                    if cfg.request_delay_seconds > 0:
                        time.sleep(cfg.request_delay_seconds)

        # 4. Duplication across generated questions per domain
        duplication_by_domain: dict[str, dict[str, Any]] = {}
        for domain_id, q_list in questions_by_domain.items():
            q_embs = embeddings.embed_documents(q_list) if len(q_list) >= 2 else None
            duplication_by_domain[domain_id] = compute_duplication_metrics(
                q_list,
                question_embeddings=q_embs,
            )

    return {
        "config": cfg.to_dict(),
        "dataset_meta": {
            "dataset_version": dataset["dataset_version"],
            "num_resumes": dataset["num_resumes"],
            "num_job_descriptions": dataset["num_job_descriptions"],
            "num_queries": dataset["num_queries"],
        },
        "llm_executed": llm_executed,
        "groq_key_present": groq_key_present,
        "doc_processing_records": doc_processing_records,
        "retrieval_rows": retrieval_rows,
        "llm_rows": llm_rows,
        "duplication_by_domain": duplication_by_domain,
    }


def _select_balanced_queries(queries: list[dict[str, Any]], max_queries: int) -> list[dict[str, Any]]:
    """Select queries evenly across all domains without exceeding max_queries."""
    if max_queries <= 0 or max_queries >= len(queries):
        return list(queries)
    by_domain: dict[str, list[dict[str, Any]]] = {}
    for q in queries:
        by_domain.setdefault(q["domain_id"], []).append(q)

    selected: list[dict[str, Any]] = []
    idx = 0
    while len(selected) < max_queries:
        added_any = False
        for domain_queries in by_domain.values():
            if idx < len(domain_queries) and len(selected) < max_queries:
                selected.append(domain_queries[idx])
                added_any = True
        if not added_any:
            break
        idx += 1
    return selected
