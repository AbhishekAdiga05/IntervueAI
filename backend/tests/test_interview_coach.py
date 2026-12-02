import unittest
from unittest.mock import patch

from backend import interview_coach
from backend.chains.evaluator import AnswerFeedback, InterviewReportDetails
from backend.chains.interviewer import (
    InterviewerWithMemory,
    clear_session_history,
    get_session_history,
)


class FakeInterviewer:
    def __init__(self):
        self.calls = []

    def invoke(self, payload, config):
        self.calls.append((payload, config))
        return f"Question {payload['question_number']}"


class FakeEvaluator:
    def invoke(self, payload):
        return AnswerFeedback(
            score=int(payload["answer"]),
            understanding="Clear understanding",
            communication="Well explained",
            strengths=["Relevant example"],
            improvements=["Add more detail"],
        )


class FakeReportGenerator:
    def invoke(self, payload):
        self.payload = payload
        return InterviewReportDetails(
            recommendation="maybe",
            summary="A clear candidate summary.",
            technical_skills=7,
            communication_skills=7,
            problem_solving=7,
            strengths=["Relevant examples"],
            areas_to_improve=["More detail"],
            suggested_topics_to_study=["Concurrency"],
        )


class FakeRetriever:
    def invoke(self, topic):
        return [
            type(
                "Document",
                (),
                {
                    "page_content": f"Job requirement related to {topic}",
                    "metadata": {"source": "job-description.txt"},
                },
            )()
        ]


class FakeChatChain:
    def __init__(self):
        self.calls = []

    def invoke(self, inputs):
        self.calls.append(inputs)
        return f"Response {len(self.calls)}"


class InterviewCoachTests(unittest.TestCase):
    def setUp(self):
        self.interviewer = FakeInterviewer()
        self.report_generator = FakeReportGenerator()
        self.patches = [
            patch.object(interview_coach, "create_interviewer", return_value=self.interviewer),
            patch.object(interview_coach, "create_evaluator_simple", return_value=FakeEvaluator()),
            patch.object(
                interview_coach,
                "create_report_generator",
                return_value=self.report_generator,
            ),
        ]
        for mocked in self.patches:
            mocked.start()
        self.addCleanup(self._stop_patches)
        self.coach = interview_coach.InterviewCoach()

    def _stop_patches(self):
        for mocked in reversed(self.patches):
            mocked.stop()

    def test_completes_exact_question_count_and_calculates_report_score(self):
        self.coach.start_interview("count", ["Python", "RAG", "LangChain"])
        with self.assertRaises(ValueError):
            self.coach.generate_report("count")

        self.assertFalse(self.coach.submit_answer("count", "8")["is_complete"])
        self.assertFalse(self.coach.submit_answer("count", "9")["is_complete"])
        final_result = self.coach.submit_answer("count", "6")
        self.assertTrue(final_result["is_complete"])

        report = self.coach.generate_report("count")
        self.assertEqual(report.overall_score, 8)  # rounded average of 8, 9, and 6
        self.assertEqual(len(self.report_generator.payload["scores"]), 3)
        with self.assertRaises(ValueError):
            self.coach.submit_answer("count", "7")

    def test_difficulty_increases_after_two_high_scores(self):
        self.coach.start_interview("hard", ["Python", "RAG", "LangChain"])
        self.coach.submit_answer("hard", "8")
        self.coach.submit_answer("hard", "9")
        self.assertEqual(self.interviewer.calls[-1][0]["difficulty"], "hard")

    def test_difficulty_decreases_after_two_low_scores(self):
        self.coach.start_interview("easy", ["Python", "RAG", "LangChain"])
        self.coach.submit_answer("easy", "4")
        self.coach.submit_answer("easy", "3")
        self.assertEqual(self.interviewer.calls[-1][0]["difficulty"], "easy")

    def test_sessions_keep_scores_and_history_configs_separate(self):
        clear_session_history("session-a")
        clear_session_history("session-b")

    def test_interviewer_adds_previous_turns_without_mixing_sessions(self):
        chain = FakeChatChain()
        interviewer = InterviewerWithMemory(chain)
        config_a = {"configurable": {"session_id": "history-a"}}
        config_b = {"configurable": {"session_id": "history-b"}}

        interviewer.invoke({"input": "first A"}, config_a)
        interviewer.invoke({"input": "first B"}, config_b)
        interviewer.invoke({"input": "second A"}, config_a)

        previous_history = chain.calls[2]["history"]
        self.assertEqual([message.content for message in previous_history], ["first A", "Response 1"])
        self.assertEqual([message.type for message in previous_history], ["human", "ai"])
        self.assertEqual(
            [message.content for message in get_session_history("history-b")],
            ["first B", "Response 2"],
        )
        clear_session_history("history-a")
        clear_session_history("history-b")
        self.coach.start_interview("session-a", ["Python", "RAG"])
        self.coach.start_interview("session-b", ["Databases", "APIs"])
        self.coach.submit_answer("session-a", "8")

        self.assertEqual(self.coach.sessions["session-a"]["scores"], [8])
        self.assertEqual(self.coach.sessions["session-b"]["scores"], [])
        session_ids = [call[1]["configurable"]["session_id"] for call in self.interviewer.calls]
        self.assertIn("session-a", session_ids)
        self.assertIn("session-b", session_ids)

        get_session_history("session-a").append("message A")
        get_session_history("session-b").append("message B")
        self.assertEqual(get_session_history("session-a"), ["message A"])
        self.assertEqual(get_session_history("session-b"), ["message B"])
        clear_session_history("session-a")
        clear_session_history("session-b")

    def test_retrieved_job_evidence_is_saved_for_each_question(self):
        self.coach.retriever = FakeRetriever()
        self.coach.start_interview("rag", ["Python", "RAG"])
        first_evidence = self.coach.get_current_evidence("rag")
        self.assertEqual(first_evidence[0]["source"], "job-description.txt")
        self.assertIn("Python", self.interviewer.calls[0][0]["input"])

        result = self.coach.submit_answer("rag", "8")
        self.assertIn("RAG", self.interviewer.calls[-1][0]["input"])
        self.assertEqual(result["evidence"][0]["source"], "job-description.txt")


if __name__ == "__main__":
    unittest.main()
