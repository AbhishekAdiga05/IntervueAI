"""Small helpers for preparing a job description for retrieval."""

from langchain_core.documents import Document

from backend.rag.loader import load_job_description, split_documents
from backend.rag.retriever import create_retriever, create_vector_store


def create_job_retriever(documents: list[Document]):
    """Split job documents, index them, and return a retriever."""
    chunks = split_documents(documents, chunk_size=300, chunk_overlap=30)
    store = create_vector_store(chunks)
    return create_retriever(store, k=3)


def retriever_from_file(path: str):
    return create_job_retriever(load_job_description(path))


def retriever_from_text(text: str):
    if not text or not text.strip():
        raise ValueError("Job description text must not be empty")
    return retriever_from_texts(job_description=text)


def retriever_from_texts(
    job_description: str | None = None,
    resume_text: str | None = None,
):
    """Index a job description and resume while preserving source labels."""
    documents = []
    if job_description and job_description.strip():
        documents.append(
            Document(
                page_content=job_description.strip(),
                metadata={"source": "Job description", "type": "job_description"},
            )
        )
    if resume_text and resume_text.strip():
        documents.append(
            Document(
                page_content=resume_text.strip(),
                metadata={"source": "Candidate resume", "type": "resume"},
            )
        )
    if not documents:
        raise ValueError("Provide a job description or resume to enable RAG")
    return create_job_retriever(documents)
