"""Automated tests for dataset integrity, RAG metrics, quality rubric, and reporting."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from benchmarks.config import BenchmarkConfig
from benchmarks.dataset.generator import generate_dataset, load_dataset
from benchmarks.metrics.generation import (
    compute_duplication_metrics,
    score_faithfulness,
    score_question_quality,
)
from benchmarks.metrics.retrieval import (
    compute_context_relevance,
    evaluate_retrieval_query,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from benchmarks.report import build_summary, write_reports
from benchmarks.runner import run_benchmark_suite


class DatasetTests(unittest.TestCase):
    def test_dataset_has_10_resumes_10_jds_and_50_synthetic_queries(self):
        ds = load_dataset()
        self.assertEqual(ds["num_resumes"], 10)
        self.assertEqual(ds["num_job_descriptions"], 10)
        self.assertEqual(ds["num_queries"], 50)
        self.assertTrue(ds["synthetic_only"])
        self.assertEqual(len(ds["documents"]), 10)
        self.assertEqual(len(ds["queries"]), 50)

        for doc in ds["documents"]:
            self.assertIn("example.invalid", doc["resume_text"])
            self.assertTrue(doc["job_description"].strip())

        for q in ds["queries"]:
            self.assertTrue(q["expected_chunk_markers"])
            self.assertTrue(q["expected_sources"])
            self.assertTrue(q["expected_keywords"])

    def test_dataset_generation_is_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "d1.json"
            p2 = Path(tmp) / "d2.json"
            d1 = generate_dataset(p1)
            d2 = generate_dataset(p2)
            self.assertEqual(d1, d2)


class RetrievalMetricsTests(unittest.TestCase):
    def test_precision_recall_and_mrr(self):
        flags = [False, True, False, True, False]
        self.assertAlmostEqual(precision_at_k(flags, 5), 0.4)
        self.assertAlmostEqual(precision_at_k(flags, 3), 1.0 / 3.0)
        self.assertAlmostEqual(reciprocal_rank(flags), 0.5)
        self.assertEqual(reciprocal_rank([False, False]), 0.0)

        texts = ["unrelated chunk", "httpx connection pooling", "asyncio concurrency"]
        self.assertAlmostEqual(
            recall_at_k(texts, ["httpx connection pooling", "asyncio concurrency"], k=3),
            1.0,
        )
        self.assertAlmostEqual(
            recall_at_k(texts, ["httpx connection pooling", "missing marker"], k=3),
            0.5,
        )

    def test_evaluate_retrieval_query_and_context_relevance(self):
        docs = [
            SimpleNamespace(page_content="httpx connection pooling in FastAPI", metadata={"source": "Candidate resume"}),
            SimpleNamespace(page_content="unrelated text", metadata={"source": "Job description"}),
        ]
        res = evaluate_retrieval_query(
            retrieved_docs=docs,
            expected_markers=["httpx connection pooling"],
            expected_sources=["Candidate resume"],
            query_embedding=[1.0, 0.0],
            chunk_embeddings=[[1.0, 0.0], [0.0, 1.0]],
            k=2,
            production_k=2,
        )
        self.assertEqual(res["precision_at_k"], 0.5)
        self.assertEqual(res["recall_at_k"], 1.0)
        self.assertEqual(res["mrr"], 1.0)
        self.assertTrue(res["source_hit"])
        self.assertEqual(compute_context_relevance(None, None, [True, False], 2), 0.5)


class GenerationQualityTests(unittest.TestCase):
    def test_question_quality_and_faithfulness(self):
        q = (
            "How did you design httpx connection pooling and asyncio concurrency "
            "to handle high throughput without bottlenecks?"
        )
        ctx = ["Designed async FastAPI ingestion services using asyncio and httpx connection pooling."]
        scores = score_question_quality(
            question=q,
            resume_text=ctx[0],
            job_description="Expertise in asyncio concurrency and FastAPI.",
            expected_keywords=["asyncio", "FastAPI", "connection"],
            level="senior",
            difficulty="medium",
            retrieved_contexts=ctx,
        )
        self.assertGreaterEqual(scores["technical_accuracy_score"], 4.0)
        self.assertGreaterEqual(scores["difficulty_appropriateness_score"], 3.5)
        self.assertGreaterEqual(scores["faithfulness_score"], 0.3)
        self.assertGreaterEqual(score_faithfulness(q, ctx), 0.3)

    def test_duplication_detection(self):
        dup = compute_duplication_metrics(
            [
                "How do you tune PostgreSQL connection pools for high concurrency?",
                "How do you tune PostgreSQL connection pools for high concurrency?",
                "Explain how Kafka dead-letter queues prevent message loss.",
            ]
        )
        self.assertEqual(dup["duplicate_pairs"], 1)
        self.assertGreater(dup["duplication_rate"], 0.0)


class RunnerAndReportTests(unittest.TestCase):
    def test_retrieval_only_benchmark_and_report_generation(self):
        cfg = BenchmarkConfig(
            retrieval_iterations=1,
            run_llm=False,
        )
        results = run_benchmark_suite(cfg)
        self.assertEqual(len(results["retrieval_rows"]), 50)
        self.assertEqual(len(results["llm_rows"]), 0)

        with tempfile.TemporaryDirectory() as tmp:
            paths = write_reports(results, output_dir=Path(tmp))
            self.assertTrue(paths["csv"].is_file())
            self.assertTrue(paths["json"].is_file())
            self.assertTrue(paths["markdown"].is_file())

            summary = json.loads(paths["json"].read_text(encoding="utf-8"))
            self.assertEqual(summary["dataset"]["num_queries"], 50)
            self.assertIsNotNone(summary["retrieval_metrics"]["precision_at_5"])
            self.assertIsNotNone(summary["retrieval_metrics"]["recall_at_5"])
            self.assertIsNotNone(summary["retrieval_metrics"]["mrr"])


if __name__ == "__main__":
    unittest.main()
