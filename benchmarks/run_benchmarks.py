"""CLI entrypoint for running IntervueAI RAG and LLM benchmarks."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmarks.config import BenchmarkConfig, REPORTS_DIR
from benchmarks.report import write_reports
from benchmarks.runner import run_benchmark_suite


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run IntervueAI RAG & LLM benchmarks.")
    parser.add_argument("--retrieval-only", action="store_true", help="Skip Groq LLM calls.")
    parser.add_argument("--retrieval-iterations", type=int, default=3)
    parser.add_argument("--llm-iterations", type=int, default=2)
    parser.add_argument("--llm-max-queries", type=int, default=20)
    parser.add_argument("--request-delay", type=float, default=1.0)
    parser.add_argument("--output-dir", type=Path, default=REPORTS_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = BenchmarkConfig(
        retrieval_iterations=max(1, args.retrieval_iterations),
        llm_iterations=max(1, args.llm_iterations),
        llm_max_queries=max(1, args.llm_max_queries),
        request_delay_seconds=max(0.0, args.request_delay),
        run_llm=not args.retrieval_only,
    )
    print(
        f"Running IntervueAI benchmarks (dataset v{cfg.dataset_version}, "
        f"retrieval_iters={cfg.retrieval_iterations}, run_llm={cfg.run_llm})..."
    )
    results = run_benchmark_suite(cfg)
    paths = write_reports(results, output_dir=args.output_dir)
    print("Generated reports:")
    for kind, path in paths.items():
        print(f"  - {kind}: {path}")


if __name__ == "__main__":
    main()
