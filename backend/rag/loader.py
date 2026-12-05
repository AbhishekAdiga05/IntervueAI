# rag/loader.py
from pathlib import Path

from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_job_description(file_path: str):
    """Load a single job description file."""

    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Job description file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        loader = PyPDFLoader(file_path)
    elif suffix == ".docx":
        loader = Docx2txtLoader(file_path)
    elif suffix in {".txt", ".md", ".text"}:
        loader = TextLoader(file_path, encoding="utf-8", autodetect_encoding=True)
    else:
        raise ValueError(f"Unsupported job description file type: {suffix or 'no extension'}")

    documents = loader.load()

    # Add metadata
    for doc in documents:
        doc.metadata["source"] = path.name
        doc.metadata["type"] = "job_description"

    return documents

def load_all_documents(directory: str):
    """Load supported text, PDF, and Word documents recursively."""
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(f"Document directory not found: {root}")

    supported_suffixes = {".txt", ".md", ".text", ".pdf", ".docx"}
    documents = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in supported_suffixes:
            documents.extend(load_job_description(str(path)))
    return documents

def split_documents(documents, chunk_size=500, chunk_overlap=50):
    """Split documents into smaller chunks for embedding."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size")
    if not documents:
        raise ValueError("documents must contain at least one document")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    return splitter.split_documents(documents)
