import unittest
from unittest.mock import patch

from backend.rag.setup import retriever_from_texts


class RetrieverSetupTests(unittest.TestCase):
    def test_resume_and_job_description_keep_distinct_source_labels(self):
        with patch("backend.rag.setup.create_job_retriever", return_value="retriever") as create:
            result = retriever_from_texts(
                job_description="Experience with vector search required.",
                resume_text="Built a semantic search project.",
            )

        self.assertEqual(result, "retriever")
        documents = create.call_args.args[0]
        self.assertEqual(
            [document.metadata["source"] for document in documents],
            ["Job description", "Candidate resume"],
        )


if __name__ == "__main__":
    unittest.main()
