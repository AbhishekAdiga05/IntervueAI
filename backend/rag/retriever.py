# rag/retriever.py
from pathlib import Path
from typing import List, Optional

from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


class LocalChromaEmbeddings(Embeddings):
    """Use Chroma's local ONNX embedding model without a hosted API key."""

    def __init__(self) -> None:
        self.embedding_function = DefaultEmbeddingFunction()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [vector.tolist() for vector in self.embedding_function(texts)]

    def embed_query(self, text: str) -> List[float]:
        return self.embedding_function([text])[0].tolist()


def _create_embeddings() -> LocalChromaEmbeddings:
    return LocalChromaEmbeddings()


def create_vector_store(
    documents: List[Document], persist_directory: Optional[str] = None
) -> Chroma:
    """Create a vector store from documents."""
    if not documents:
        raise ValueError("documents must contain at least one document")
    embeddings = _create_embeddings()

    if persist_directory:
        vector_store = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=persist_directory
        )
    else:
        vector_store = Chroma.from_documents(
            documents=documents,
            embedding=embeddings
        )

    return vector_store

def load_vector_store(persist_directory: str):
    """Load an existing vector store."""
    if not Path(persist_directory).is_dir():
        raise FileNotFoundError(f"Vector store directory not found: {persist_directory}")
    embeddings = _create_embeddings()

    return Chroma(
        persist_directory=persist_directory,
        embedding_function=embeddings
    )

def create_retriever(vector_store, k: int = 4):
    """Create a retriever that finds similar documents."""
    if k < 1:
        raise ValueError("k must be at least 1")

    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k}
    )
