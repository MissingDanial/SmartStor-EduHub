"""应用配置中心。

通过 pydantic-settings 读取环境变量（CDES_ 前缀）+ .env 文件。
测试可通过 Settings(...) 直接覆盖。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置。所有字段以 CDES_ 前缀读取环境变量。"""

    # ── 服务 ─────────────────────────────────
    app_name: str = "cdes-agent"
    debug: bool = True
    host: str = "127.0.0.1"
    port: int = 5000

    # ── 数据库 ────────────────────────────────
    db_url: str = "sqlite:///./app.db"
    db_echo: bool = False

    # ── 上传 ──────────────────────────────────
    upload_dir: Path = Field(default=Path("./_uploads"))
    max_upload_bytes: int = 10 * 1024 * 1024  # 10MB
    upload_truncate_chars: int = 5000

    # ── CORS ──────────────────────────────────
    cors_allow_origins: list[str] = Field(default_factory=lambda: ["*"])
    cors_allow_credentials: bool = False

    # ── LLM Provider ─────────────────────────
    llm_provider: Literal["anthropic", "openai", "ollama", "mock"] = "mock"
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 2
    llm_temperature: float = 0.3

    # Anthropic（含 Anthropic 兼容端点，如 MiniMax / 代理网关）
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-6"
    anthropic_audit_model: str = "claude-haiku-4-5-20251001"
    anthropic_base_url: str | None = None  # 留空走官方；填了就打自定义 endpoint

    # OpenAI
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o"

    # Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3"

    # ── 工作流 ────────────────────────────────
    max_audit_cycles: int = 3

    # ── 向量数据库 ────────────────────────────
    vectorstore_persist_dir: str = "./chroma_data"
    vectorstore_embedder: str = "bge-small-zh"  # 当前仅支持 bge-small-zh
    vectorstore_cache_dir: str = "./_model_cache"  # bge 模型本地缓存
    hf_endpoint: str = "https://hf-mirror.com"  # 国内镜像，海外可改 huggingface.co

    # ── 日志 ──────────────────────────────────
    log_level: str = "INFO"
    log_json: bool = True

    model_config = SettingsConfigDict(
        env_prefix="CDES_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    def ensure_upload_dir(self) -> None:
        """确保上传目录存在（同步调用，lifespan 阶段执行）。"""
        self.upload_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """获取配置单例。测试时可用 settings = Settings(...) 直接构造再传。"""
    return Settings()


def reset_settings_cache() -> None:
    """测试用：清掉 lru_cache 强制重读 env。"""
    get_settings.cache_clear()
