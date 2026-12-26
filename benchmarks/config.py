"""Configuration and metadata for IntervueAI benchmarking."""

from dataclasses import asdict, dataclass
from pathlib import Path

from backend.chains.interviewer import DEFAULT_MODEL

BENCHMARKS_DIR = Path(__file__).resolve().parent
DATASET_PATH = BENCHMARKS_DIR / "dataset" / "data.json"
REPORTS_DIR = BENCHMARKS_DIR / "reports"

DATASET_VERSION = "1.0.0"
EMBEDDING_MODEL_NAME = "chromadb-default-onnx-all-MiniLM-L6-v2"
PRODUCTION_CHUNK_SIZE = 300
PRODUCTION_CHUNK_OVERLAP = 30
PRODUCTION_TOP_K = 3
EVAL_TOP_K = 5


@dataclass(frozen=True)
class BenchmarkConfig:
    """Reproducible benchmark run configuration."""

    dataset_version: str = DATASET_VERSION
    llm_model: str = DEFAULT_MODEL
    llm_temperature: float = 0.7
    embedding_model: str = EMBEDDING_MODEL_NAME
    chunk_size: int = PRODUCTION_CHUNK_SIZE
    chunk_overlap: int = PRODUCTION_CHUNK_OVERLAP
    retrieval_k: int = EVAL_TOP_K
    production_k: int = PRODUCTION_TOP_K
    retrieval_iterations: int = 3
    llm_iterations: int = 2
    llm_max_queries: int = 20
    request_delay_seconds: float = 1.0
    max_retries: int = 2
    run_llm: bool = True

    def to_dict(self) -> dict:
        return asdict(self)
