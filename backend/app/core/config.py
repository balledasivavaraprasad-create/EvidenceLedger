from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration loaded from environment or `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EvidenceLedger API"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_debug: bool = False
    app_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    mongodb_uri: str = "mongodb://127.0.0.1:27017"
    mongodb_db_name: str = "evidenceledger"
    mongodb_server_selection_timeout_ms: int = Field(default=3000, ge=500, le=30000)
    mongodb_connect_timeout_ms: int = Field(default=3000, ge=500, le=30000)
    mongodb_max_pool_size: int = Field(default=50, ge=1, le=200)
    mongodb_min_pool_size: int = Field(default=5, ge=0, le=50)

    artifact_storage_dir: Path = Path("./data/artifacts")
    max_artifact_bytes: int = Field(default=50 * 1024 * 1024, ge=1024, le=200 * 1024 * 1024)

    crossref_mailto: str | None = None
    openalex_api_key: str | None = None
    unpaywall_email: str | None = None
    ncbi_api_key: str | None = None
    ncbi_tool_email: str | None = None
    ncbi_tool_name: str = "EvidenceLedger"
    semantic_scholar_api_key: str | None = None

    enable_openalex: bool = True
    enable_crossref: bool = True
    enable_pubmed: bool = True
    enable_europe_pmc: bool = True
    enable_pmc: bool = True
    enable_unpaywall: bool = True
    enable_semantic_scholar: bool = True

    literature_request_timeout: float = Field(default=20.0, ge=1.0, le=120.0)
    literature_max_retries: int = Field(default=3, ge=0, le=8)
    literature_max_results_per_source: int = Field(default=20, ge=1, le=100)
    literature_cache_ttl_seconds: int = Field(default=3600, ge=60, le=86400)
    literature_max_concurrent_providers: int = Field(default=5, ge=1, le=10)
    ncbi_min_interval_with_key_sec: float = Field(default=0.11, ge=0.0, le=5.0)
    ncbi_min_interval_without_key_sec: float = Field(default=0.36, ge=0.0, le=5.0)

    research_max_search_variants: int = Field(default=2, ge=1, le=5)
    research_max_candidate_papers: int = Field(default=15, ge=1, le=40)
    research_max_fulltext_downloads: int = Field(default=4, ge=1, le=10)
    research_max_retrieved_passages: int = Field(default=16, ge=2, le=40)
    research_execution_timeout_sec: float = Field(default=90.0, ge=10.0, le=300.0)

    arxiv_min_interval_sec: float = Field(default=3.0, ge=0.0, le=30.0)
    http_timeout_sec: float = Field(default=15.0, ge=1.0, le=120.0)

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    enable_pinecone: bool = False
    pinecone_api_key: str | None = None
    pinecone_dense_index: str = "evidenceledger-dense-v1"
    pinecone_sparse_index: str = "evidenceledger-sparse-v1"
    pinecone_public_namespace: str = "public-corpus"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    embedding_model: str = "gemini-embedding-001"
    embedding_dimension: int = Field(default=768, ge=128, le=3072)
    embedding_model_version: str = "gemini-embedding-001-v1"
    sparse_embedding_model: str = "pinecone-sparse-english-v0"
    rerank_model: str = "bge-reranker-v2-m3"
    enable_reranking: bool = True
    enable_clamav: bool = False
    require_clamav_for_uploads: bool = False
    clamav_host: str = "127.0.0.1"
    clamav_port: int = Field(default=3310, ge=1, le=65535)
    clamav_timeout_sec: float = Field(default=5.0, ge=0.5, le=60.0)
    retrieval_dense_top_k: int = Field(default=50, ge=5, le=100)
    retrieval_sparse_top_k: int = Field(default=50, ge=5, le=100)
    retrieval_fusion_top_k: int = Field(default=30, ge=5, le=100)
    retrieval_rerank_top_k: int = Field(default=20, ge=5, le=50)
    retrieval_final_top_k: int = Field(default=10, ge=3, le=30)
    retrieval_rrf_k: int = Field(default=60, ge=1, le=200)
    retrieval_dense_weight: float = Field(default=1.5, ge=0.0, le=5.0)
    retrieval_sparse_weight: float = Field(default=0.4, ge=0.0, le=5.0)
    retrieval_bm25_weight: float = Field(default=0.6, ge=0.0, le=5.0)
    chunk_target_tokens: int = Field(default=450, ge=150, le=1200)
    chunk_overlap_tokens: int = Field(default=64, ge=0, le=300)

    enable_memory: bool = True
    enable_mem0: bool = True
    memory_lazy_warmup: bool = False
    mem0_pinecone_namespace: str = "mem0-personal-memory"
    mem0_history_db_path: str = "./data/mem0_history.db"
    memory_max_retrieved_items: int = Field(default=5, ge=1, le=20)
    memory_max_context_tokens: int = Field(default=450, ge=100, le=2000)
    memory_default_ttl_days: int = Field(default=180, ge=1, le=3650)
    memory_provider_timeout_sec: float = Field(default=6.0, ge=0.2, le=15.0)
    memory_write_timeout_sec: float = Field(default=10.0, ge=0.5, le=30.0)

    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_base_url: str = "https://cloud.langfuse.com"

    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-key-replace-in-prod-32chars",
        min_length=32,
    )
    jwt_access_ttl_minutes: int = Field(default=30, ge=5, le=120)
    jwt_refresh_ttl_days: int = Field(default=14, ge=1, le=60)
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    frontend_base_url: str = "http://localhost:5173"
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str = "http://localhost:5173/auth/oauth/callback"

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = "balledasivavaraprasad@gmail.com"
    smtp_password: str | None = None
    smtp_from_email: str = "balledasivavaraprasad@gmail.com"
    smtp_from_name: str = "EvidenceLedger"
    smtp_use_tls: bool = True
    brevo_api_key: str | None = None
    brevo_from_email: str | None = None
    resend_api_key: str | None = None
    resend_from_email: str | None = None
    staging_allowed_emails: list[str] = Field(default_factory=list)

    @field_validator("mongodb_db_name")
    @classmethod
    def validate_db_name(cls, value: str) -> str:
        """Reject blank MongoDB database names."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("mongodb_db_name must not be blank")
        return cleaned

    @field_validator("app_cors_origins")
    @classmethod
    def validate_cors_origins(cls, origins: list[str]) -> list[str]:
        """Disallow wildcard CORS origins across environments."""
        for origin in origins:
            if origin.strip() == "*":
                raise ValueError("Wildcard '*' CORS origin is not allowed")
        return origins

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Require explicit non-default JWT secret & hardened flags outside local dev/test."""
        if self.app_env in ("staging", "production"):
            if self.jwt_secret_key.startswith("dev-only-insecure") or len(self.jwt_secret_key) < 32:
                raise ValueError("Production/staging requires an explicit >=32 char jwt_secret_key")
            if self.app_debug:
                raise ValueError("app_debug must be False in staging/production")
            if not self.cookie_secure:
                raise ValueError("cookie_secure must be True in staging/production")
            if not self.app_cors_origins:
                raise ValueError("app_cors_origins must not be empty in staging/production")
        if self.enable_pinecone:
            required = {
                "pinecone_api_key": self.pinecone_api_key,
                "pinecone_dense_index": self.pinecone_dense_index,
                "pinecone_sparse_index": self.pinecone_sparse_index,
                "pinecone_cloud": self.pinecone_cloud,
                "pinecone_region": self.pinecone_region,
                "embedding_model": self.embedding_model,
            }
            missing = [k for k, v in required.items() if not (v and str(v).strip())]
            if missing:
                raise ValueError(
                    f"ENABLE_PINECONE=true requires non-empty settings: {', '.join(missing)}"
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
