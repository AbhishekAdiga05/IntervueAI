"""Aggregate benchmark metrics with pandas and generate CSV, JSON, and Markdown reports."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from benchmarks.config import REPORTS_DIR


def _safe_stat(series: pd.Series, func: str) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return None
    if func == "mean":
        return round(float(clean.mean()), 4)
    if func == "p50":
        return round(float(clean.quantile(0.50)), 4)
    if func == "p95":
        return round(float(clean.quantile(0.95)), 4)
    raise ValueError(f"Unsupported stat function: {func}")


def build_summary(results: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Convert raw benchmark results into a DataFrame and structured summary dict."""
    all_rows = list(results["retrieval_rows"]) + list(results["llm_rows"])
    df = pd.DataFrame(all_rows)

    doc_df = pd.DataFrame(results["doc_processing_records"])
    ret_df = df[df["phase"] == "retrieval"] if not df.empty else pd.DataFrame()
    gen_df = df[df["phase"] == "generation"] if not df.empty else pd.DataFrame()

    # Retrieval success / failure
    ret_total = len(ret_df)
    ret_success = int(ret_df["retrieval_success"].sum()) if ret_total else 0
    ret_failed = ret_total - ret_success

    # LLM generation success / failure
    gen_total = len(gen_df)
    gen_success_df = gen_df[gen_df["llm_success"] == True] if gen_total else pd.DataFrame()  # noqa: E712
    gen_success = len(gen_success_df)
    gen_failed = gen_total - gen_success

    total_requests = ret_total + gen_total
    total_success = ret_success + gen_success
    total_failed = ret_failed + gen_failed

    # Duplication aggregation
    dup_values = list(results.get("duplication_by_domain", {}).values())
    avg_dup_rate = (
        round(sum(d["duplication_rate"] for d in dup_values) / len(dup_values), 4)
        if dup_values
        else None
    )
    avg_non_dup_score = (
        round(sum(d["non_duplication_score"] for d in dup_values) / len(dup_values), 2)
        if dup_values
        else None
    )

    cfg = results["config"]
    ds_meta = results["dataset_meta"]

    summary: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "configuration": cfg,
        "dataset": {
            **ds_meta,
            "documents_processed": ds_meta["num_resumes"] + ds_meta["num_job_descriptions"],
            "total_chunks": int(doc_df["num_chunks"].sum()) if not doc_df.empty else 0,
        },
        "retrieval_metrics": {
            "k": cfg["retrieval_k"],
            "production_k": cfg["production_k"],
            "precision_at_5": _safe_stat(ret_df["precision_at_k"], "mean") if not ret_df.empty else None,
            "recall_at_5": _safe_stat(ret_df["recall_at_k"], "mean") if not ret_df.empty else None,
            "precision_at_3_prod": _safe_stat(ret_df["precision_at_prod_k"], "mean") if not ret_df.empty else None,
            "recall_at_3_prod": _safe_stat(ret_df["recall_at_prod_k"], "mean") if not ret_df.empty else None,
            "mrr": _safe_stat(ret_df["mrr"], "mean") if not ret_df.empty else None,
            "context_relevance": _safe_stat(ret_df["context_relevance"], "mean") if not ret_df.empty else None,
        },
        "latency_ms": {
            "avg_document_processing_ms": _safe_stat(doc_df["doc_processing_ms"], "mean") if not doc_df.empty else None,
            "avg_embedding_generation_ms": _safe_stat(doc_df["embedding_generation_ms"], "mean") if not doc_df.empty else None,
            "avg_query_embedding_ms": _safe_stat(ret_df["query_embedding_ms"], "mean") if not ret_df.empty else None,
            "avg_retrieval_latency_ms": _safe_stat(ret_df["retrieval_latency_ms"], "mean") if not ret_df.empty else None,
            "retrieval_p50_ms": _safe_stat(ret_df["retrieval_latency_ms"], "p50") if not ret_df.empty else None,
            "retrieval_p95_ms": _safe_stat(ret_df["retrieval_latency_ms"], "p95") if not ret_df.empty else None,
            "avg_generation_latency_ms": _safe_stat(gen_success_df["llm_generation_latency_ms"], "mean") if not gen_success_df.empty else None,
            "generation_p50_ms": _safe_stat(gen_success_df["llm_generation_latency_ms"], "p50") if not gen_success_df.empty else None,
            "generation_p95_ms": _safe_stat(gen_success_df["llm_generation_latency_ms"], "p95") if not gen_success_df.empty else None,
            "avg_end_to_end_latency_ms": _safe_stat(gen_success_df["end_to_end_latency_ms"], "mean") if not gen_success_df.empty else None,
            "end_to_end_p50_ms": _safe_stat(gen_success_df["end_to_end_latency_ms"], "p50") if not gen_success_df.empty else None,
            "end_to_end_p95_ms": _safe_stat(gen_success_df["end_to_end_latency_ms"], "p95") if not gen_success_df.empty else None,
        },
        "reliability": {
            "total_requests": total_requests,
            "successful_requests": total_success,
            "failed_requests": total_failed,
            "success_rate_pct": round((total_success / total_requests) * 100.0, 2) if total_requests else 0.0,
            "failure_rate_pct": round((total_failed / total_requests) * 100.0, 2) if total_requests else 0.0,
            "retrieval_requests": ret_total,
            "retrieval_failure_rate_pct": round((ret_failed / ret_total) * 100.0, 2) if ret_total else 0.0,
            "llm_requests": gen_total,
            "llm_success_rate_pct": round((gen_success / gen_total) * 100.0, 2) if gen_total else None,
            "llm_failure_rate_pct": round((gen_failed / gen_total) * 100.0, 2) if gen_total else None,
            "llm_errors": sorted({e for e in gen_df["error"].dropna().tolist() if e}) if not gen_df.empty else [],
        },
        "question_quality": {
            "evaluated_questions": gen_success,
            "resume_relevance_score_0_5": _safe_stat(gen_success_df["resume_relevance_score"], "mean") if not gen_success_df.empty else None,
            "jd_relevance_score_0_5": _safe_stat(gen_success_df["jd_relevance_score"], "mean") if not gen_success_df.empty else None,
            "technical_accuracy_score_0_5": _safe_stat(gen_success_df["technical_accuracy_score"], "mean") if not gen_success_df.empty else None,
            "difficulty_appropriateness_score_0_5": _safe_stat(gen_success_df["difficulty_appropriateness_score"], "mean") if not gen_success_df.empty else None,
            "overall_quality_score_0_5": _safe_stat(gen_success_df["overall_quality_score"], "mean") if not gen_success_df.empty else None,
            "faithfulness_0_1": _safe_stat(gen_success_df["faithfulness_score"], "mean") if not gen_success_df.empty else None,
            "duplication_rate_0_1": avg_dup_rate,
            "non_duplication_score_0_5": avg_non_dup_score,
        },
    }
    return df, summary


def _fmt(val: Any, suffix: str = "") -> str:
    if val is None:
        return "Not collected"
    return f"{val}{suffix}"


def generate_markdown_report(summary: dict[str, Any], df: pd.DataFrame) -> str:
    """Render a comprehensive Markdown evaluation report from measured summary data."""
    cfg = summary["configuration"]
    ds = summary["dataset"]
    ret = summary["retrieval_metrics"]
    lat = summary["latency_ms"]
    rel = summary["reliability"]
    qual = summary["question_quality"]

    avg_ret = lat["avg_retrieval_latency_ms"]
    avg_gen = lat["avg_generation_latency_ms"]
    if avg_ret is not None and avg_gen is not None and (avg_ret + avg_gen) > 0:
        ret_share = round((avg_ret / (avg_ret + avg_gen)) * 100.0, 2)
        gen_share = round((avg_gen / (avg_ret + avg_gen)) * 100.0, 2)
        comparison_note = (
            f"Vector retrieval accounts for **{ret_share}%** ({avg_ret} ms) of end-to-end "
            f"turn latency, while Groq LLM generation accounts for **{gen_share}%** ({avg_gen} ms)."
        )
    else:
        comparison_note = (
            "LLM generation latency was not collected (see Reliability section for errors or skip reason); "
            "only local RAG retrieval latency is reported."
        )

    lines = [
        "# IntervueAI RAG & Performance Evaluation Report",
        "",
        f"**Generated (UTC):** {summary['generated_at_utc']}  ",
        f"**Dataset Version:** `{cfg['dataset_version']}` ({ds['num_resumes']} resumes, {ds['num_job_descriptions']} job descriptions, {ds['num_queries']} queries, {ds['total_chunks']} chunks)  ",
        f"**LLM Model:** `{cfg['llm_model']}` (temperature `{cfg['llm_temperature']}`)  ",
        f"**Embedding Model:** `{cfg['embedding_model']}`  ",
        f"**Chunking Config:** `chunk_size={cfg['chunk_size']}`, `chunk_overlap={cfg['chunk_overlap']}`  ",
        f"**Retrieval Config:** `eval_k={cfg['retrieval_k']}`, `production_k={cfg['production_k']}`  ",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Test Queries | {ds['num_queries']} |",
        f"| Documents Processed | {ds['documents_processed']} ({ds['total_chunks']} chunks) |",
        f"| Precision@5 | {_fmt(ret['precision_at_5'])} |",
        f"| Recall@5 | {_fmt(ret['recall_at_5'])} |",
        f"| MRR | {_fmt(ret['mrr'])} |",
        f"| Context Relevance | {_fmt(ret['context_relevance'])} |",
        f"| Faithfulness | {_fmt(qual['faithfulness_0_1'])} |",
        f"| Avg Retrieval Latency | {_fmt(lat['avg_retrieval_latency_ms'], ' ms')} |",
        f"| Avg LLM Generation Latency | {_fmt(lat['avg_generation_latency_ms'], ' ms')} |",
        f"| Overall Request Failure Rate | {rel['failure_rate_pct']}% |",
        f"| Question Quality Score (0-5) | {_fmt(qual['overall_quality_score_0_5'])} |",
        "",
        "---",
        "",
        "## 2. RAG Retrieval Evaluation (Ground-Truth Labelled Chunks)",
        "",
        "Retrieval is evaluated deterministically against manually labelled ground-truth chunk markers in `benchmarks/dataset/data.json`.",
        "",
        "| Metric | K=5 (Benchmark) | K=3 (Production) |",
        "|---|---|---|",
        f"| Precision@K | {_fmt(ret['precision_at_5'])} | {_fmt(ret['precision_at_3_prod'])} |",
        f"| Recall@K | {_fmt(ret['recall_at_5'])} | {_fmt(ret['recall_at_3_prod'])} |",
        f"| Mean Reciprocal Rank (MRR) | {_fmt(ret['mrr'])} | - |",
        f"| Context Relevance (0-1) | {_fmt(ret['context_relevance'])} | - |",
        "",
        "---",
        "",
        "## 3. Latency & Reliability Breakdown (Retrieval vs. Generation)",
        "",
        comparison_note,
        "",
        "| Stage | Mean (ms) | P50 / Median (ms) | P95 (ms) |",
        "|---|---|---|---|",
        f"| Document Processing (Splitting) | {_fmt(lat['avg_document_processing_ms'])} | - | - |",
        f"| Embedding Generation (Doc Chunks) | {_fmt(lat['avg_embedding_generation_ms'])} | - | - |",
        f"| Query Embedding | {_fmt(lat['avg_query_embedding_ms'])} | - | - |",
        f"| Vector Retrieval (`Chroma.similarity`) | {_fmt(lat['avg_retrieval_latency_ms'])} | {_fmt(lat['retrieval_p50_ms'])} | {_fmt(lat['retrieval_p95_ms'])} |",
        f"| LLM Question Generation (`ChatGroq`) | {_fmt(lat['avg_generation_latency_ms'])} | {_fmt(lat['generation_p50_ms'])} | {_fmt(lat['generation_p95_ms'])} |",
        f"| End-to-End (Retrieval + LLM) | {_fmt(lat['avg_end_to_end_latency_ms'])} | {_fmt(lat['end_to_end_p50_ms'])} | {_fmt(lat['end_to_end_p95_ms'])} |",
        "",
        "### Request Reliability",
        f"- **Total Requests:** {rel['total_requests']} (Successful: {rel['successful_requests']}, Failed: {rel['failed_requests']})",
        f"- **Success Rate:** {rel['success_rate_pct']}% | **Failure Rate:** {rel['failure_rate_pct']}%",
        f"- **Retrieval Requests:** {rel['retrieval_requests']} (Failure Rate: {rel['retrieval_failure_rate_pct']}%)",
        f"- **LLM Requests:** {rel['llm_requests']} (Failure Rate: {_fmt(rel['llm_failure_rate_pct'], '%')})",
    ]
    if rel["llm_errors"]:
        lines.append("- **Observed LLM Errors:**")
        for err in rel["llm_errors"]:
            lines.append(f"  - `{err}`")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Question Generation Quality Rubric",
            "",
            "Each generated question is scored on a 0–5 rubric combining embedding cosine similarity (`LocalChromaEmbeddings`) and deterministic domain/structural checks:",
            "- **Resume Relevance (0–5):** 65% scaled cosine similarity to candidate resume + 35% technical term overlap.",
            "- **Job Description Relevance (0–5):** 65% scaled cosine similarity to JD + 35% technical term overlap.",
            "- **Technical Accuracy (0–5):** Interrogative structure (1.5) + expected domain keyword coverage (2.5) + coherent length (1.0).",
            "- **Difficulty Appropriateness (0–5):** Alignment with target `level` and `difficulty` depth indicators.",
            "- **Faithfulness (0–1):** 40% lexical term grounding in retrieved RAG chunks + 60% max semantic similarity to retrieved chunks.",
            "- **Duplication Rate (0–1):** Pairwise similarity (`max(Jaccard, cosine) >= 0.80`) across questions in the same domain.",
            "",
            "| Quality Dimension | Measured Score |",
            "|---|---|",
            f"| Evaluated Questions | {qual['evaluated_questions']} |",
            f"| Resume Relevance (0-5) | {_fmt(qual['resume_relevance_score_0_5'])} |",
            f"| JD Relevance (0-5) | {_fmt(qual['jd_relevance_score_0_5'])} |",
            f"| Technical Accuracy (0-5) | {_fmt(qual['technical_accuracy_score_0_5'])} |",
            f"| Difficulty Appropriateness (0-5) | {_fmt(qual['difficulty_appropriateness_score_0_5'])} |",
            f"| Overall Question Quality (0-5) | {_fmt(qual['overall_quality_score_0_5'])} |",
            f"| Faithfulness (0-1) | {_fmt(qual['faithfulness_0_1'])} |",
            f"| Duplication Rate (0-1) | {_fmt(qual['duplication_rate_0_1'])} |",
            f"| Non-Duplication Score (0-5) | {_fmt(qual['non_duplication_score_0_5'])} |",
            "",
        ]
    )

    # Per-domain breakdown from retrieval rows
    ret_df = df[df["phase"] == "retrieval"] if not df.empty else pd.DataFrame()
    if not ret_df.empty:
        lines.extend(
            [
                "---",
                "",
                "## 5. Per-Domain Retrieval Breakdown",
                "",
                "| Domain | Precision@5 | Recall@5 | MRR | Context Relevance | Avg Retrieval (ms) |",
                "|---|---|---|---|---|---|",
            ]
        )
        grouped = ret_df.groupby("domain_id", sort=True)
        for domain_id, grp in grouped:
            lines.append(
                f"| `{domain_id}` | {grp['precision_at_k'].mean():.3f} | "
                f"{grp['recall_at_k'].mean():.3f} | {grp['mrr'].mean():.3f} | "
                f"{grp['context_relevance'].mean():.3f} | {grp['retrieval_latency_ms'].mean():.2f} |"
            )

    return "\n".join(lines) + "\n"


def write_reports(
    results: dict[str, Any],
    output_dir: Path | None = None,
) -> dict[str, Path]:
    """Write benchmark_results.csv, benchmark_summary.json, and rag_evaluation_report.md."""
    target_dir = output_dir or REPORTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    df, summary = build_summary(results)

    csv_path = target_dir / "benchmark_results.csv"
    json_path = target_dir / "benchmark_summary.json"
    md_path = target_dir / "rag_evaluation_report.md"

    df.to_csv(csv_path, index=False, encoding="utf-8")
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md_path.write_text(generate_markdown_report(summary, df), encoding="utf-8")

    return {
        "csv": csv_path,
        "json": json_path,
        "markdown": md_path,
    }
