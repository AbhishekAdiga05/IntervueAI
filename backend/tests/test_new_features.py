import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_core.exceptions import OutputParserException

from backend import main as api
from backend import repository
from backend.chains.evaluator import AnswerFeedback, safe_evaluate
from backend.rag.agentic_rag import RelevanceGrade, build_agentic_rag_graph


class CountingRetriever:
    def __init__(self):
        self.queries = []

    def invoke(self, query):
        self.queries.append(query)
        return [
            type(
                "Document",
                (),
                {
                    "page_content": f"Context for {query}",
                    "metadata": {"source": "job_description.txt"},
                },
            )()
        ]


class AlwaysIrrelevantGrader:
    def __init__(self):
        self.calls = 0

    def invoke(self, _payload):
        self.calls += 1
        return RelevanceGrade(is_relevant=False, refined_query="Python FastAPI backend")


class StubInterviewer:
    def __init__(self):
        self.inputs = []

    def invoke(self, payload, config):
        self.inputs.append((payload, config))
        return "Tell me about FastAPI dependency injection."


class FailingEvaluator:
    def invoke(self, _payload):
        raise OutputParserException("bad output")


class NewFeaturesTests(unittest.TestCase):
    def test_agentic_rag_retries_only_once_when_irrelevant(self):
        retriever = CountingRetriever()
        grader = AlwaysIrrelevantGrader()
        interviewer = StubInterviewer()

        graph = build_agentic_rag_graph(
            retriever=retriever,
            interviewer=interviewer,
            grader=grader,
        )
        result = graph.invoke(
            {
                "topic": "RAG",
                "query": "RAG",
                "position": "GenAI Engineer",
                "interview_type": "technical",
                "prompt_template": "Ask question 1 about RAG.",
                "session_id": "s1",
                "interview_settings": {"level": "junior"},
                "evidence": [],
                "is_relevant": True,
                "retry_count": 0,
                "question": "",
            }
        )

        # Initial retrieval + 1 retry = 2 total retrievals; never loops infinitely.
        self.assertEqual(retriever.queries, ["RAG", "Python FastAPI backend"])
        self.assertEqual(result["retry_count"], 1)
        self.assertEqual(result["question"], "Tell me about FastAPI dependency injection.")
        self.assertEqual(len(interviewer.inputs), 1)

    def test_safe_evaluate_returns_four_dimension_defaults(self):
        feedback = safe_evaluate(FailingEvaluator(), "What is RAG?", "Retrieval", "junior")
        self.assertIsInstance(feedback, AnswerFeedback)
        self.assertEqual(feedback.technical_accuracy, 5)
        self.assertEqual(feedback.relevance, 5)
        self.assertEqual(feedback.completeness, 5)
        self.assertEqual(feedback.communication_score, 5)

    def test_performance_analytics_sql_and_endpoint(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "analytics.sqlite3"
            with patch.object(repository, "DATABASE_PATH", database), patch.object(
                repository, "_is_postgres", return_value=False
            ):
                repository.initialize_database()
                repository.create_interview("i1", "GenAI Engineer", "junior", "technical", 2)
                repository.add_question("i1", 1, "What is RAG?", [])
                repository.save_answer(
                    "i1",
                    1,
                    "RAG retrieves context before generation.",
                    {
                        "score": 8,
                        "technical_accuracy": 9,
                        "relevance": 8,
                        "completeness": 6,
                        "communication_score": 8,
                        "understanding": "Good",
                        "communication": "Clear",
                        "strengths": ["Clear definition"],
                        "improvements": ["Mention chunking"],
                    },
                )
                repository.save_report(
                    "i1",
                    {
                        "overall_score": 8,
                        "recommendation": "hire",
                        "summary": "Strong session.",
                        "technical_skills": 9,
                        "communication_skills": 8,
                        "problem_solving": 7,
                        "strengths": ["Clear"],
                        "areas_to_improve": ["Depth"],
                        "suggested_topics_to_study": ["Chunking"],
                    },
                )

                with TestClient(api.app) as client:
                    response = client.get("/api/analytics")

        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["total_sessions"], 1)
        self.assertEqual(data["completed_sessions"], 1)
        self.assertEqual(data["average_score"], 8.0)
        self.assertEqual(data["strongest_area"]["area"], "Technical Accuracy")
        self.assertEqual(data["weakest_area"]["area"], "Completeness")
        self.assertEqual(len(data["trends"]), 1)
        self.assertEqual(data["trends"][0]["overall_score"], 8)


if __name__ == "__main__":
    unittest.main()
