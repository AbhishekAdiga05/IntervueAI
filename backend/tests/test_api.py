import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from backend import main as api
from backend import repository
from backend.chains.evaluator import AnswerFeedback, InterviewReport


class FakeCoach:
    def __init__(self, **kwargs):
        self.answers = 0
        self.session_id = None
        self.configuration = kwargs

    def start_interview(self, session_id, topics):
        self.session_id = session_id
        return f"Question about {topics[0]}"

    def get_current_evidence(self, _session_id):
        return [{"source": "jd.txt", "content": "Python is required."}]

    def submit_answer(self, _session_id, _answer):
        self.answers += 1
        feedback = AnswerFeedback(
            score=8,
            understanding="Clear",
            communication="Clear",
            strengths=["Example"],
            improvements=["Add detail"],
        )
        if self.answers == 1:
            return {
                "is_complete": False,
                "feedback": feedback,
                "next_question": "Question two",
                "questions_remaining": 0,
                "evidence": [],
            }
        return {"is_complete": True, "feedback": feedback}

    def generate_report(self, _session_id):
        return InterviewReport(
            overall_score=8,
            recommendation="maybe",
            summary="Clear interview.",
            technical_skills=8,
            communication_skills=8,
            problem_solving=8,
            strengths=["Examples"],
            areas_to_improve=["Detail"],
            suggested_topics_to_study=["Testing"],
        )


class ApiTests(unittest.TestCase):
    def test_document_parse_extracts_resume_and_job_description(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "test.sqlite3"
            with patch.object(repository, "DATABASE_PATH", database), patch.object(
                repository, "_is_postgres", return_value=False
            ), TestClient(api.app) as client:
                response = client.post(
                    "/api/documents/parse",
                    files={
                        "resume": (
                            "resume.txt",
                            b"Software Engineer Resume. Skills: Python, RAG, FastAPI. Projects: Built a RAG project with Python.",
                            "text/plain",
                        ),
                        "job_description": (
                            "role.txt",
                            b"Job Description: Looking for a Software Engineer with Python and retrieval experience. Responsibilities include building APIs.",
                            "text/plain",
                        ),
                    },
                )
        self.assertEqual(response.status_code, 200, response.text)
        parsed = response.json()
        self.assertIn("RAG project", parsed["resume_text"])
        self.assertIn("retrieval experience", parsed["job_description"])
        self.assertEqual(parsed["resume_filename"], "resume.txt")
        self.assertEqual(parsed["job_description_filename"], "role.txt")

    def test_document_parse_supports_extensionless_mobile_uploads_and_utf8(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "test.sqlite3"
            with patch.object(repository, "DATABASE_PATH", database), patch.object(
                repository, "_is_postgres", return_value=False
            ), TestClient(api.app) as client:
                response = client.post(
                    "/api/documents/parse",
                    files={
                        "resume": (
                            "resume",
                            "José • Software Engineer • Skills: Python, FastAPI • Experience: Built RAG applications".encode("utf-8"),
                            "application/octet-stream",
                        ),
                        "job_description": (
                            "job-description",
                            b"# Role\nWe are looking for FastAPI experience. Requirements: Python, backend skills, and API qualifications.",
                            "application/octet-stream",
                        ),
                    },
                )
        self.assertEqual(response.status_code, 200, response.text)
        parsed = response.json()
        self.assertIn("José", parsed["resume_text"])
        self.assertIn("FastAPI experience", parsed["job_description"])

    def test_document_parse_rejects_unrelated_or_duplicate_documents(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "test.sqlite3"
            with patch.object(repository, "DATABASE_PATH", database), patch.object(
                repository, "_is_postgres", return_value=False
            ), TestClient(api.app) as client:
                unrelated = client.post(
                    "/api/documents/parse",
                    files={
                        "resume": (
                            "grocery.txt",
                            b"Grocery shopping list: milk, bread, eggs, apples, butter, coffee, tea.",
                            "text/plain",
                        ),
                        "job_description": (
                            "jd.txt",
                            b"Job Description: Looking for Python and FastAPI experience. Responsibilities include API design.",
                            "text/plain",
                        ),
                    },
                )
                self.assertEqual(unrelated.status_code, 422)
                self.assertIn("valid resume", unrelated.json()["detail"])

                same_text = b"Software Engineer Resume. Skills: Python, FastAPI. Responsibilities and experience building APIs."
                duplicate = client.post(
                    "/api/documents/parse",
                    files={
                        "resume": ("resume.txt", same_text, "text/plain"),
                        "job_description": ("jd.txt", same_text, "text/plain"),
                    },
                )
                self.assertEqual(duplicate.status_code, 422)
                self.assertIn("cannot be the same", duplicate.json()["detail"])

    def test_interview_api_persists_turns_and_final_report(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "test.sqlite3"
            with patch.object(repository, "DATABASE_PATH", database), patch.object(
                api, "InterviewCoach", FakeCoach
            ), TestClient(api.app) as client:
                started = client.post(
                    "/api/interviews",
                    json={
                        "position": "Python Developer",
                        "level": "senior",
                        "interview_type": "technical",
                        "topics": ["Python", "RAG"],
                        "job_description": "Python and retrieval role.",
                        "resume_text": "Built a RAG application in Python.",
                    },
                )
                self.assertEqual(started.status_code, 200, started.text)
                interview_id = started.json()["interview_id"]
                self.assertEqual(len(started.json()["evidence"]), 1)
                self.assertEqual(
                    api._active_coaches[interview_id].configuration["resume_text"],
                    "Built a RAG application in Python.",
                )

                first_answer = client.post(
                    f"/api/interviews/{interview_id}/answers",
                    json={"answer": "first answer"},
                )
                self.assertEqual(first_answer.status_code, 200, first_answer.text)
                self.assertEqual(first_answer.json()["next_question"], "Question two")

                final_answer = client.post(
                    f"/api/interviews/{interview_id}/answers",
                    json={"answer": "second answer"},
                )
                self.assertTrue(final_answer.json()["is_complete"])
                self.assertEqual(final_answer.json()["report"]["overall_score"], 8)

                details = client.get(f"/api/interviews/{interview_id}")
                self.assertEqual(details.status_code, 200)
                record = details.json()
                self.assertEqual(record["status"], "completed")
                self.assertEqual(record["overall_score"], 8)
                self.assertEqual(len(record["turns"]), 2)
                self.assertEqual(record["turns"][0]["answer"], "first answer")
                self.assertEqual(record["turns"][1]["answer"], "second answer")

                summaries = client.get("/api/interviews")
                self.assertEqual(summaries.status_code, 200, summaries.text)
                self.assertEqual(summaries.json()[0]["id"], interview_id)
                self.assertEqual(summaries.json()[0]["answered_count"], 2)
                self.assertEqual(summaries.json()[0]["report"]["overall_score"], 8)

    def test_speech_to_text_requires_api_key(self):
        with patch.dict(os.environ, {"ELEVENLABS_API_KEY": ""}, clear=False), TestClient(
            api.app
        ) as client:
            response = client.post(
                "/api/speech-to-text",
                files={"audio": ("recording.webm", b"fake-audio-bytes", "audio/webm")},
            )
        self.assertEqual(response.status_code, 503)

    def test_speech_to_text_transcribes_audio_with_scribe_v2(self):
        fake_response = MagicMock()
        fake_response.status_code = 200
        fake_response.json.return_value = {
            "text": "I use context recall and MRR to evaluate retrieval.",
            "language_code": "eng",
        }
        fake_client = MagicMock()
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=False)
        fake_client.post = AsyncMock(return_value=fake_response)

        with patch.dict(
            os.environ, {"ELEVENLABS_API_KEY": "test-elevenlabs-key"}, clear=False
        ), patch.object(api.httpx, "AsyncClient", return_value=fake_client), TestClient(
            api.app
        ) as client:
            response = client.post(
                "/api/speech-to-text",
                files={"audio": ("recording.webm", b"fake-audio-bytes", "audio/webm")},
            )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["text"], "I use context recall and MRR to evaluate retrieval.")
        self.assertEqual(body["language_code"], "eng")
        call_kwargs = fake_client.post.call_args.kwargs
        self.assertEqual(call_kwargs["data"], {"model_id": "scribe_v2"})
        self.assertEqual(call_kwargs["headers"], {"xi-api-key": "test-elevenlabs-key"})


if __name__ == "__main__":
    unittest.main()
