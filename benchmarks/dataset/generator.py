"""Generate a reproducible synthetic dataset of 10 resumes, 10 JDs, and 50 queries.

All candidate names, emails, and employers are synthetic placeholders.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from benchmarks.config import DATASET_PATH, DATASET_VERSION


def _build_domains() -> list[dict[str, Any]]:
    return [
        {
            "domain_id": "python_backend",
            "domain_name": "Backend Python & Distributed Systems",
            "position": "Senior Python Backend Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-01 | Senior Python Engineer | candidate01@example.invalid\n\n"
                "Summary: 6 years building high-throughput FastAPI microservices and event-driven "
                "pipelines in Python 3.11 for fintech settlement workloads.\n\n"
                "Experience - NovaPay Systems (2022-2026):\n"
                "Designed async FastAPI ingestion services handling 18,000 requests/min using "
                "asyncio, httpx connection pooling, and Redis rate limiting.\n\n"
                "Built Kafka consumer groups with idempotent PostgreSQL upserts and dead-letter "
                "queues, cutting duplicate ledger writes by 99.4%.\n\n"
                "Skills: Python, FastAPI, asyncio, PostgreSQL, Redis, Kafka, Docker, Kubernetes."
            ),
            "job_description": (
                "Senior Python Backend Engineer - ApexCloud\n\n"
                "About the Role:\n"
                "Join our Core Platform team to architect low-latency APIs and reliable "
                "event-driven data pipelines.\n\n"
                "Requirements:\n"
                "- 5+ years of production Python and FastAPI or Django experience.\n"
                "- Deep expertise in asyncio concurrency and connection pool tuning.\n"
                "- Hands-on experience with Kafka event streaming and idempotent consumers.\n"
                "- Strong PostgreSQL query optimization and Redis caching patterns.\n\n"
                "Nice to Have: Kubernetes horizontal pod autoscaling and Prometheus metrics."
            ),
            "queries": [
                {
                    "topic": "FastAPI asyncio concurrency and httpx connection pooling",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["httpx connection pooling", "asyncio concurrency"],
                    "expected_keywords": ["asyncio", "FastAPI", "connection", "concurrency"],
                },
                {
                    "topic": "Kafka idempotent consumers and dead-letter queues",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Kafka consumer groups", "idempotent consumers"],
                    "expected_keywords": ["Kafka", "idempotent", "dead-letter", "consumer"],
                },
                {
                    "topic": "PostgreSQL query optimization and Redis caching",
                    "difficulty": "medium",
                    "expected_sources": ["Job description", "Candidate resume"],
                    "expected_chunk_markers": ["PostgreSQL query optimization", "Redis rate limiting"],
                    "expected_keywords": ["PostgreSQL", "Redis", "cache", "query"],
                },
                {
                    "topic": "Kubernetes horizontal pod autoscaling and Prometheus monitoring",
                    "difficulty": "medium",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["Kubernetes horizontal pod autoscaling"],
                    "expected_keywords": ["Kubernetes", "autoscaling", "Prometheus", "metrics"],
                },
                {
                    "topic": "Fintech settlement microservices architecture",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["fintech settlement workloads"],
                    "expected_keywords": ["microservices", "settlement", "FastAPI", "Python"],
                },
            ],
        },
        {
            "domain_id": "frontend_nextjs",
            "domain_name": "Frontend React, Next.js & TypeScript",
            "position": "Senior Frontend Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-02 | Senior Frontend Engineer | candidate02@example.invalid\n\n"
                "Summary: 5 years crafting accessible React and Next.js App Router applications "
                "with strict TypeScript and Core Web Vitals optimization.\n\n"
                "Experience - LumaCommerce (2022-2026):\n"
                "Migrated storefront to Next.js Server Components and streaming SSR, reducing "
                "Largest Contentful Paint (LCP) from 3.4s to 1.3s.\n\n"
                "Implemented WCAG 2.1 AA design system components in Tailwind CSS with "
                "Playwright visual regression and Vitest unit coverage.\n\n"
                "Skills: TypeScript, React 19, Next.js App Router, Tailwind CSS, Playwright."
            ),
            "job_description": (
                "Senior Frontend Engineer - PixelCraft\n\n"
                "About the Role:\n"
                "Lead frontend architecture for our collaborative SaaS workspace.\n\n"
                "Requirements:\n"
                "- 4+ years with React, TypeScript, and Next.js App Router.\n"
                "- Proven track record optimizing Core Web Vitals (LCP, CLS, INP).\n"
                "- Experience with Server Components, streaming SSR, and caching.\n"
                "- Commitment to WCAG accessibility and automated Playwright E2E testing.\n\n"
                "Tech Stack: Next.js, TypeScript, Tailwind CSS, TanStack Query, Playwright."
            ),
            "queries": [
                {
                    "topic": "Next.js Server Components and streaming SSR",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Next.js Server Components", "streaming SSR"],
                    "expected_keywords": ["Next.js", "Server Components", "SSR", "streaming"],
                },
                {
                    "topic": "Core Web Vitals optimization for LCP and INP",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Largest Contentful Paint", "Core Web Vitals"],
                    "expected_keywords": ["LCP", "Core Web Vitals", "performance", "rendering"],
                },
                {
                    "topic": "WCAG 2.1 accessibility and design system components",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["WCAG 2.1 AA", "WCAG accessibility"],
                    "expected_keywords": ["WCAG", "accessibility", "ARIA", "components"],
                },
                {
                    "topic": "Playwright end-to-end and visual regression testing",
                    "difficulty": "easy",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Playwright visual regression", "Playwright E2E"],
                    "expected_keywords": ["Playwright", "testing", "regression", "E2E"],
                },
                {
                    "topic": "TanStack Query client state and server caching",
                    "difficulty": "medium",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["TanStack Query"],
                    "expected_keywords": ["TanStack", "caching", "state", "TypeScript"],
                },
            ],
        },
        {
            "domain_id": "ml_rag",
            "domain_name": "Machine Learning, NLP & RAG Systems",
            "position": "Senior GenAI / ML Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-03 | GenAI & ML Engineer | candidate03@example.invalid\n\n"
                "Summary: 5 years building production NLP pipelines, dense retrieval systems, "
                "and LLM evaluation harnesses.\n\n"
                "Experience - SynthMind Labs (2023-2026):\n"
                "Built hybrid BM25 + ChromaDB dense retrieval with cross-encoder reranking, "
                "improving Recall@5 from 0.68 to 0.91 on internal enterprise docs.\n\n"
                "Designed automated RAGAS faithfulness and hallucination guardrails for "
                "Llama 3 and Qwen models served on Groq and vLLM.\n\n"
                "Skills: Python, PyTorch, LangChain, ChromaDB, SentenceTransformers, RAGAS."
            ),
            "job_description": (
                "Senior GenAI Engineer - VectorScale\n\n"
                "About the Role:\n"
                "Own retrieval quality, chunking strategies, and LLM evaluation pipelines.\n\n"
                "Requirements:\n"
                "- Experience designing RAG pipelines with LangChain and vector databases.\n"
                "- Strong grasp of chunking trade-offs, embedding models, and hybrid search.\n"
                "- Experience evaluating RAG with Precision@K, MRR, and RAGAS faithfulness.\n"
                "- Production inference optimization with Groq, vLLM, or TensorRT-LLM.\n\n"
                "Tech Stack: Python, LangChain, ChromaDB, PyTorch, RAGAS, Groq."
            ),
            "queries": [
                {
                    "topic": "Hybrid BM25 and dense retrieval with cross-encoder reranking",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["hybrid BM25 + ChromaDB", "hybrid search"],
                    "expected_keywords": ["BM25", "reranking", "dense", "retrieval"],
                },
                {
                    "topic": "RAG evaluation metrics Precision@K, MRR, and faithfulness",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["RAGAS faithfulness", "Precision@K, MRR"],
                    "expected_keywords": ["Precision", "MRR", "faithfulness", "RAGAS"],
                },
                {
                    "topic": "Document chunking strategies and embedding model trade-offs",
                    "difficulty": "medium",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["chunking trade-offs"],
                    "expected_keywords": ["chunking", "embedding", "overlap", "context"],
                },
                {
                    "topic": "LLM inference optimization using Groq and vLLM",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Groq and vLLM", "Groq, vLLM"],
                    "expected_keywords": ["Groq", "vLLM", "latency", "inference"],
                },
                {
                    "topic": "Hallucination guardrails for enterprise RAG assistants",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["hallucination guardrails"],
                    "expected_keywords": ["hallucination", "guardrails", "grounding", "RAG"],
                },
            ],
        },
        {
            "domain_id": "data_engineering",
            "domain_name": "Data Engineering, ETL & Apache Spark",
            "position": "Staff Data Engineer",
            "level": "staff",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-04 | Staff Data Engineer | candidate04@example.invalid\n\n"
                "Summary: 8 years architecting petabyte-scale lakehouse pipelines with Apache "
                "Spark, dbt, and Airflow on AWS.\n\n"
                "Experience - VertexData Corp (2021-2026):\n"
                "Re-architected Spark structured streaming jobs writing to Apache Iceberg tables, "
                "cutting EMR compute spend by 42% via Z-order compaction.\n\n"
                "Built Great Expectations data quality contracts in Airflow DAGs with automated "
                "schema drift alerts for 140+ downstream analytics models.\n\n"
                "Skills: Python, PySpark, Apache Iceberg, Airflow, dbt, Snowflake, SQL."
            ),
            "job_description": (
                "Staff Data Engineer - OrbitAnalytics\n\n"
                "About the Role:\n"
                "Lead our lakehouse platform and streaming ETL reliability.\n\n"
                "Requirements:\n"
                "- 7+ years building distributed ETL/ELT pipelines with PySpark and SQL.\n"
                "- Deep expertise with Apache Iceberg or Delta Lake table formats.\n"
                "- Orchestration experience with Apache Airflow and dbt transformations.\n"
                "- Proven data quality testing and schema evolution governance.\n\n"
                "Tech Stack: PySpark, Apache Iceberg, Airflow, dbt, Snowflake, AWS S3."
            ),
            "queries": [
                {
                    "topic": "Apache Iceberg Z-order compaction and Spark streaming",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Z-order compaction", "Apache Iceberg"],
                    "expected_keywords": ["Iceberg", "Spark", "compaction", "streaming"],
                },
                {
                    "topic": "Data quality contracts and schema drift governance in Airflow",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Great Expectations", "schema evolution"],
                    "expected_keywords": ["Airflow", "schema", "quality", "contracts"],
                },
                {
                    "topic": "dbt incremental models and Snowflake warehouse optimization",
                    "difficulty": "medium",
                    "expected_sources": ["Job description", "Candidate resume"],
                    "expected_chunk_markers": ["dbt transformations", "Snowflake"],
                    "expected_keywords": ["dbt", "Snowflake", "SQL", "incremental"],
                },
                {
                    "topic": "PySpark shuffle tuning and partition skew mitigation",
                    "difficulty": "hard",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["distributed ETL/ELT pipelines with PySpark"],
                    "expected_keywords": ["PySpark", "shuffle", "partition", "skew"],
                },
                {
                    "topic": "Reducing AWS EMR compute costs for batch pipelines",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["cutting EMR compute spend by 42%"],
                    "expected_keywords": ["EMR", "cost", "Spark", "AWS"],
                },
            ],
        },
        {
            "domain_id": "devops_k8s",
            "domain_name": "DevOps, Cloud Infrastructure & Kubernetes",
            "position": "Senior DevOps / Platform Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-05 | Senior Platform Engineer | candidate05@example.invalid\n\n"
                "Summary: 6 years automating multi-region AWS infrastructure with Terraform, "
                "Kubernetes (EKS), and GitOps.\n\n"
                "Experience - CloudHarbor Inc (2022-2026):\n"
                "Managed 14 production EKS clusters with ArgoCD GitOps, Cilium eBPF networking, "
                "and Karpenter node autoscaling.\n\n"
                "Built reusable Terraform modules and OIDC-federated GitHub Actions pipelines, "
                "eliminating static IAM keys across 45 microservices.\n\n"
                "Skills: Terraform, Kubernetes, EKS, ArgoCD, AWS, GitHub Actions, Helm."
            ),
            "job_description": (
                "Senior Platform Engineer - StratosInfra\n\n"
                "About the Role:\n"
                "Scale our multi-tenant Kubernetes platform and zero-trust CI/CD pipelines.\n\n"
                "Requirements:\n"
                "- 5+ years managing production Kubernetes (EKS or GKE) clusters.\n"
                "- Infrastructure as Code mastery with Terraform state management.\n"
                "- GitOps deployment workflows using ArgoCD or Flux.\n"
                "- CI/CD security hardening with OIDC federation and secret scanning.\n\n"
                "Tech Stack: AWS, EKS, Terraform, ArgoCD, Helm, GitHub Actions, Cilium."
            ),
            "queries": [
                {
                    "topic": "ArgoCD GitOps workflows and Helm chart promotion",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["ArgoCD GitOps", "ArgoCD or Flux"],
                    "expected_keywords": ["ArgoCD", "GitOps", "Helm", "Kubernetes"],
                },
                {
                    "topic": "Terraform state locking and reusable module design",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Terraform modules", "Terraform state management"],
                    "expected_keywords": ["Terraform", "state", "modules", "IaC"],
                },
                {
                    "topic": "OIDC federation in GitHub Actions to eliminate static IAM keys",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["OIDC-federated GitHub Actions", "OIDC federation"],
                    "expected_keywords": ["OIDC", "IAM", "GitHub Actions", "security"],
                },
                {
                    "topic": "Karpenter node autoscaling and Cilium eBPF networking in EKS",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["Cilium eBPF networking"],
                    "expected_keywords": ["Karpenter", "Cilium", "EKS", "autoscaling"],
                },
                {
                    "topic": "Multi-tenant Kubernetes cluster isolation and network policies",
                    "difficulty": "hard",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["multi-tenant Kubernetes platform"],
                    "expected_keywords": ["multi-tenant", "Kubernetes", "network", "isolation"],
                },
            ],
        },
        {
            "domain_id": "fullstack_node",
            "domain_name": "Full-Stack Node.js, PostgreSQL & GraphQL",
            "position": "Mid-Level Full-Stack Engineer",
            "level": "mid",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-06 | Full-Stack Engineer | candidate06@example.invalid\n\n"
                "Summary: 3.5 years building B2B SaaS products with TypeScript, Node.js, "
                "GraphQL, and PostgreSQL.\n\n"
                "Experience - LedgerFlow (2023-2026):\n"
                "Developed Apollo GraphQL federated subgraphs backed by Prisma and PostgreSQL, "
                "using DataLoader batching to resolve N+1 query bottlenecks.\n\n"
                "Built React invoice dashboards with optimistic UI updates and role-based "
                "access control (RBAC) middleware.\n\n"
                "Skills: TypeScript, Node.js, GraphQL, Apollo, PostgreSQL, Prisma, React."
            ),
            "job_description": (
                "Full-Stack Engineer - FinPulse\n\n"
                "About the Role:\n"
                "Build customer-facing financial workflows across React and Node.js APIs.\n\n"
                "Requirements:\n"
                "- 3+ years with Node.js, TypeScript, and React.\n"
                "- Experience designing GraphQL schemas and preventing N+1 queries.\n"
                "- Strong PostgreSQL schema design, indexing, and transaction handling.\n"
                "- Familiarity with RBAC authorization and automated API integration tests.\n\n"
                "Tech Stack: TypeScript, Node.js, GraphQL, PostgreSQL, Prisma, React."
            ),
            "queries": [
                {
                    "topic": "Resolving GraphQL N+1 query bottlenecks with DataLoader",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["DataLoader batching", "preventing N+1 queries"],
                    "expected_keywords": ["GraphQL", "DataLoader", "N+1", "batching"],
                },
                {
                    "topic": "PostgreSQL transactions, indexing, and Prisma ORM trade-offs",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Prisma and PostgreSQL", "PostgreSQL schema design"],
                    "expected_keywords": ["PostgreSQL", "Prisma", "indexing", "transactions"],
                },
                {
                    "topic": "Role-based access control RBAC middleware in Node.js",
                    "difficulty": "easy",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["role-based access control", "RBAC authorization"],
                    "expected_keywords": ["RBAC", "authorization", "middleware", "Node.js"],
                },
                {
                    "topic": "Apollo GraphQL federated subgraphs architecture",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["Apollo GraphQL federated subgraphs"],
                    "expected_keywords": ["Apollo", "federated", "GraphQL", "subgraphs"],
                },
                {
                    "topic": "Optimistic UI updates in React financial dashboards",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["optimistic UI updates"],
                    "expected_keywords": ["React", "optimistic", "UI", "state"],
                },
            ],
        },
        {
            "domain_id": "mobile_ios",
            "domain_name": "Mobile Engineering (iOS Swift & React Native)",
            "position": "Senior iOS Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-07 | Senior iOS Engineer | candidate07@example.invalid\n\n"
                "Summary: 6 years building offline-first iOS applications in Swift, SwiftUI, "
                "and CoreData with 99.95% crash-free sessions.\n\n"
                "Experience - PulseHealth Mobile (2022-2026):\n"
                "Architected Swift Concurrency (async/await, Actors) sync engine with background "
                "URLSession transfers and SQLite conflict resolution.\n\n"
                "Reduced app cold launch time by 38% using Instruments Time Profiler and lazy "
                "SwiftUI view composition.\n\n"
                "Skills: Swift, SwiftUI, Swift Concurrency, CoreData, XCTest, Instruments."
            ),
            "job_description": (
                "Senior iOS Engineer - CareSync\n\n"
                "About the Role:\n"
                "Build reliable, offline-capable healthcare mobile experiences.\n\n"
                "Requirements:\n"
                "- 5+ years of native iOS development in Swift and SwiftUI.\n"
                "- Deep understanding of Swift Concurrency (actors, structured tasks).\n"
                "- Experience with offline persistence (CoreData or SQLite) and sync.\n"
                "- Proficiency profiling memory leaks and launch latency with Instruments.\n\n"
                "Tech Stack: Swift 6, SwiftUI, Actors, CoreData, XCTest, Fastlane."
            ),
            "queries": [
                {
                    "topic": "Swift Concurrency actors and structured task cancellation",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Swift Concurrency", "actors, structured tasks"],
                    "expected_keywords": ["Swift", "Actors", "async/await", "concurrency"],
                },
                {
                    "topic": "Offline-first persistence and conflict resolution in CoreData/SQLite",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["SQLite conflict resolution", "offline persistence"],
                    "expected_keywords": ["offline", "CoreData", "SQLite", "sync"],
                },
                {
                    "topic": "Profiling iOS cold launch latency and memory leaks with Instruments",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Instruments Time Profiler", "profiling memory leaks"],
                    "expected_keywords": ["Instruments", "launch", "memory", "profiling"],
                },
                {
                    "topic": "Background URLSession transfers in iOS",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["background URLSession transfers"],
                    "expected_keywords": ["URLSession", "background", "iOS", "sync"],
                },
                {
                    "topic": "SwiftUI state management and lazy view composition",
                    "difficulty": "easy",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["lazy SwiftUI view composition", "Swift and SwiftUI"],
                    "expected_keywords": ["SwiftUI", "view", "state", "performance"],
                },
            ],
        },
        {
            "domain_id": "appsec_iam",
            "domain_name": "Cybersecurity, AppSec & IAM",
            "position": "Senior Application Security Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-08 | Application Security Engineer | candidate08@example.invalid\n\n"
                "Summary: 5 years securing cloud-native APIs, OAuth2/OIDC identity flows, "
                "and CI/CD supply chains.\n\n"
                "Experience - ShieldBank (2022-2026):\n"
                "Led threat modeling and SAST/DAST automation (Semgrep, OWASP ZAP) in GitLab CI, "
                "reducing critical OWASP Top 10 findings in production by 76%.\n\n"
                "Hardened OAuth2 PKCE + JWT rotation flows and implemented HashiCorp Vault "
                "dynamic database credentials.\n\n"
                "Skills: AppSec, OAuth2, OIDC, JWT, Semgrep, OWASP ZAP, HashiCorp Vault."
            ),
            "job_description": (
                "Senior Application Security Engineer - VaultGate\n\n"
                "About the Role:\n"
                "Partner with product engineering to secure APIs, auth flows, and CI/CD.\n\n"
                "Requirements:\n"
                "- 4+ years in Application Security, threat modeling, and code review.\n"
                "- Deep knowledge of OAuth2, OIDC, PKCE, and JWT security pitfalls.\n"
                "- Experience integrating SAST/DAST tooling (Semgrep, ZAP) into CI/CD.\n"
                "- Familiarity with secrets management (HashiCorp Vault or AWS KMS).\n\n"
                "Tech Stack: OAuth2/OIDC, Semgrep, OWASP ZAP, HashiCorp Vault, Python."
            ),
            "queries": [
                {
                    "topic": "OAuth2 PKCE flow and JWT token rotation security",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["OAuth2 PKCE + JWT", "JWT security pitfalls"],
                    "expected_keywords": ["OAuth2", "PKCE", "JWT", "rotation"],
                },
                {
                    "topic": "Integrating Semgrep SAST and OWASP ZAP DAST into CI/CD",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Semgrep, OWASP ZAP", "SAST/DAST tooling"],
                    "expected_keywords": ["Semgrep", "OWASP", "SAST", "DAST"],
                },
                {
                    "topic": "Dynamic database credentials with HashiCorp Vault",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["HashiCorp Vault dynamic", "secrets management"],
                    "expected_keywords": ["Vault", "credentials", "secrets", "rotation"],
                },
                {
                    "topic": "Threat modeling methodology for cloud-native APIs",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Led threat modeling", "threat modeling"],
                    "expected_keywords": ["threat", "modeling", "OWASP", "API"],
                },
                {
                    "topic": "Preventing SSRF and broken object-level authorization (BOLA)",
                    "difficulty": "hard",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["secure APIs, auth flows"],
                    "expected_keywords": ["SSRF", "authorization", "API", "security"],
                },
            ],
        },
        {
            "domain_id": "sre_observability",
            "domain_name": "Site Reliability Engineering & Observability",
            "position": "Senior Site Reliability Engineer",
            "level": "senior",
            "interview_type": "system_design",
            "resume_text": (
                "Candidate-09 | Senior SRE | candidate09@example.invalid\n\n"
                "Summary: 6 years improving distributed system reliability, SLO governance, "
                "and OpenTelemetry observability.\n\n"
                "Experience - StreamGrid (2022-2026):\n"
                "Defined multi-window error budget burn-rate alerts in Prometheus/Alertmanager, "
                "cutting false-positive pager noise by 64%.\n\n"
                "Rolled out OpenTelemetry distributed tracing across 30 Go and Python services "
                "with Grafana Tempo, reducing MTTR from 48 minutes to 14 minutes.\n\n"
                "Skills: SRE, Prometheus, Grafana, OpenTelemetry,SLO/SLI, Kubernetes, Go."
            ),
            "job_description": (
                "Senior Site Reliability Engineer - HyperScale\n\n"
                "About the Role:\n"
                "Drive reliability, observability, and incident response for core services.\n\n"
                "Requirements:\n"
                "- 5+ years in SRE or production infrastructure engineering.\n"
                "- Expertise designing SLIs, SLOs, and error-budget burn-rate alerting.\n"
                "- Hands-on experience with OpenTelemetry, Prometheus, and Grafana.\n"
                "- Experience leading blameless postmortems and chaos engineering drills.\n\n"
                "Tech Stack: Prometheus, Grafana Tempo, OpenTelemetry, Kubernetes, Go, Python."
            ),
            "queries": [
                {
                    "topic": "Designing multi-window error budget burn-rate alerts",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["error budget burn-rate alerts", "burn-rate alerting"],
                    "expected_keywords": ["SLO", "error budget", "burn-rate", "Prometheus"],
                },
                {
                    "topic": "OpenTelemetry distributed tracing and Grafana Tempo for MTTR",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["OpenTelemetry distributed tracing", "OpenTelemetry, Prometheus"],
                    "expected_keywords": ["OpenTelemetry", "tracing", "Tempo", "MTTR"],
                },
                {
                    "topic": "Blameless postmortems and chaos engineering drills",
                    "difficulty": "medium",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["blameless postmortems and chaos engineering"],
                    "expected_keywords": ["postmortem", "chaos", "incident", "reliability"],
                },
                {
                    "topic": "Reducing pager fatigue and false-positive alerts",
                    "difficulty": "easy",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["false-positive pager noise by 64%"],
                    "expected_keywords": ["alerts", "pager", "noise", "Prometheus"],
                },
                {
                    "topic": "High-cardinality metrics challenges in Prometheus",
                    "difficulty": "hard",
                    "expected_sources": ["Job description", "Candidate resume"],
                    "expected_chunk_markers": ["Prometheus, and Grafana", "Prometheus/Alertmanager"],
                    "expected_keywords": ["Prometheus", "cardinality", "metrics", "observability"],
                },
            ],
        },
        {
            "domain_id": "qa_performance",
            "domain_name": "QA Automation & Performance Engineering",
            "position": "Lead QA & Performance Engineer",
            "level": "senior",
            "interview_type": "technical",
            "resume_text": (
                "Candidate-10 | Lead QA & Performance Engineer | candidate10@example.invalid\n\n"
                "Summary: 6 years building API contract tests, k6 load testing suites, and "
                "flake-free CI test gates.\n\n"
                "Experience - MetroCart (2022-2026):\n"
                "Built distributed k6 load tests simulating 25,000 concurrent checkout users, "
                "identifying a PostgreSQL connection pool bottleneck before Black Friday.\n\n"
                "Implemented Pact consumer-driven contract testing and pytest parallelization, "
                "cutting CI regression runtime from 45 minutes to 9 minutes.\n\n"
                "Skills: pytest, k6, Locust, Pact, Playwright, Python, PostgreSQL, CI/CD."
            ),
            "job_description": (
                "Lead QA & Performance Engineer - ScaleShop\n\n"
                "About the Role:\n"
                "Own automated quality gates, load testing, and release confidence.\n\n"
                "Requirements:\n"
                "- 5+ years in test automation with pytest or Playwright.\n"
                "- Experience designing load and stress tests using k6 or Locust.\n"
                "- Knowledge of P95/P99 latency profiling and bottleneck isolation.\n"
                "- Experience with API contract testing (Pact) in CI/CD pipelines.\n\n"
                "Tech Stack: Python, pytest, k6, Locust, Pact, Playwright, GitHub Actions."
            ),
            "queries": [
                {
                    "topic": "Designing distributed k6 load tests for peak checkout traffic",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["distributed k6 load tests", "k6 or Locust"],
                    "expected_keywords": ["k6", "load", "concurrent", "bottleneck"],
                },
                {
                    "topic": "Consumer-driven contract testing with Pact in CI/CD",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["Pact consumer-driven contract", "contract testing (Pact)"],
                    "expected_keywords": ["Pact", "contract", "API", "CI/CD"],
                },
                {
                    "topic": "pytest parallelization and eliminating flaky tests",
                    "difficulty": "medium",
                    "expected_sources": ["Candidate resume", "Job description"],
                    "expected_chunk_markers": ["pytest parallelization", "pytest or Playwright"],
                    "expected_keywords": ["pytest", "parallel", "flaky", "regression"],
                },
                {
                    "topic": "P95 and P99 latency profiling under stress",
                    "difficulty": "hard",
                    "expected_sources": ["Job description"],
                    "expected_chunk_markers": ["P95/P99 latency profiling"],
                    "expected_keywords": ["P95", "P99", "latency", "profiling"],
                },
                {
                    "topic": "Isolating database connection pool bottlenecks during load tests",
                    "difficulty": "hard",
                    "expected_sources": ["Candidate resume"],
                    "expected_chunk_markers": ["PostgreSQL connection pool bottleneck"],
                    "expected_keywords": ["connection pool", "PostgreSQL", "load", "bottleneck"],
                },
            ],
        },
    ]


def generate_dataset(output_path: Path | None = None) -> dict[str, Any]:
    """Build and optionally persist the reproducible 10-domain, 50-query dataset."""
    domains = _build_domains()
    queries: list[dict[str, Any]] = []
    q_idx = 1
    for domain in domains:
        for q in domain["queries"]:
            queries.append(
                {
                    "query_id": f"Q{q_idx:02d}",
                    "domain_id": domain["domain_id"],
                    "domain_name": domain["domain_name"],
                    "position": domain["position"],
                    "level": domain["level"],
                    "interview_type": domain["interview_type"],
                    "topic": q["topic"],
                    "difficulty": q["difficulty"],
                    "expected_sources": q["expected_sources"],
                    "expected_chunk_markers": q["expected_chunk_markers"],
                    "expected_keywords": q["expected_keywords"],
                }
            )
            q_idx += 1

    dataset = {
        "dataset_version": DATASET_VERSION,
        "synthetic_only": True,
        "num_resumes": len(domains),
        "num_job_descriptions": len(domains),
        "num_queries": len(queries),
        "documents": [
            {
                "domain_id": d["domain_id"],
                "domain_name": d["domain_name"],
                "position": d["position"],
                "level": d["level"],
                "interview_type": d["interview_type"],
                "resume_text": d["resume_text"],
                "job_description": d["job_description"],
            }
            for d in domains
        ],
        "queries": queries,
    }

    target = output_path or DATASET_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    return dataset


def load_dataset(path: Path | None = None) -> dict[str, Any]:
    """Load dataset from JSON, generating it deterministically if missing."""
    target = path or DATASET_PATH
    if not target.is_file():
        return generate_dataset(target)
    return json.loads(target.read_text(encoding="utf-8"))


if __name__ == "__main__":
    ds = generate_dataset()
    print(
        f"Generated dataset v{ds['dataset_version']}: "
        f"{ds['num_resumes']} resumes, {ds['num_job_descriptions']} JDs, "
        f"{ds['num_queries']} queries -> {DATASET_PATH}"
    )
