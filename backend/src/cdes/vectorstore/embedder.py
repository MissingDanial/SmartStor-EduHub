"""中文 Embedder：BAAI/bge-small-zh-v1.5（512 维，C-MTEB 中文榜 top-5）。

特点：
- 首次调用自动从 HuggingFace 下载模型到本地缓存（./_model_cache）
- 模型一次加载，全局复用（lru_cache）
- 与设备无关：有 CUDA 用 CUDA，否则 CPU
- 支持单条 / 批量
- 国内网络默认走 hf-mirror.com 镜像（设 HF_ENDPOINT=... 可覆盖）
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger

log = get_logger("vectorstore.embedder")

DEFAULT_MODEL_NAME = "BAAI/bge-small-zh-v1.5"
DEFAULT_DIM = 512
DEFAULT_CACHE_DIR = "./_model_cache"
DEFAULT_HF_ENDPOINT = "https://hf-mirror.com"  # 国内直连镜像


def _has_local_snapshot(cache_dir: str, model_name: str) -> bool:
    cache_key = f"models--{model_name.replace('/', '--')}"
    snapshots = Path(cache_dir) / cache_key / "snapshots"
    if not snapshots.exists():
        return False
    return any((snapshot / "modules.json").exists() for snapshot in snapshots.iterdir() if snapshot.is_dir())


class BGESmallZhEmbedder:
    """BAAI/bge-small-zh-v1.5 中文嵌入器。"""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL_NAME,
        device: str | None = None,
        normalize: bool = True,
        cache_dir: str = DEFAULT_CACHE_DIR,
    ) -> None:
        self._model_name = model_name
        self._normalize = normalize
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise AppError(
                ErrorCode.INTERNAL,
                f"sentence-transformers 未安装: {exc}",
                status_code=500,
            ) from exc

        # 确保缓存目录存在
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        local_files_only = _has_local_snapshot(cache_dir, model_name)
        if local_files_only:
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

        log.info("embedder.loading", model=model_name, device=device or "auto", cache=cache_dir)
        self._model = SentenceTransformer(
            model_name,
            device=device,
            cache_folder=cache_dir,
            local_files_only=local_files_only,
        )
        # bge 模型 query 端要加 instruction prefix
        self._query_prefix = "为这个句子生成表示以用于检索相关文章："
        log.info("embedder.loaded", model=model_name, dim=self.dim)

    @property
    def name(self) -> str:
        return f"st:{self._model_name}"

    @property
    def dim(self) -> int:
        # 5.x 重命名了，新旧都试一下
        getter = getattr(self._model, "get_embedding_dimension", None) or \
                 getattr(self._model, "get_sentence_embedding_dimension")
        return int(getter())

    def _to_list(self, vec: Any) -> list[float]:
        return [float(x) for x in vec]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model.encode(
            texts,
            normalize_embeddings=self._normalize,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return [self._to_list(v) for v in vectors]

    def embed_query(self, text: str) -> list[float]:
        v = self._model.encode(
            self._query_prefix + text,
            normalize_embeddings=self._normalize,
            convert_to_numpy=True,
        )
        return self._to_list(v)


@lru_cache(maxsize=1)
def get_default_embedder() -> BGESmallZhEmbedder:
    """默认 embedder 单例（首次调用下载模型，后续直接复用）。"""
    from cdes.core.config import get_settings
    settings = get_settings()
    cache_dir = getattr(settings, "vectorstore_cache_dir", DEFAULT_CACHE_DIR)
    # 如果 .env 没设 HF_ENDPOINT，用 settings 里的兜底
    os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
    return BGESmallZhEmbedder(cache_dir=cache_dir)


def reset_embedder_cache() -> None:
    """测试用：清掉 lru_cache 强制重载。"""
    get_default_embedder.cache_clear()


__all__ = [
    "BGESmallZhEmbedder",
    "get_default_embedder",
    "reset_embedder_cache",
    "DEFAULT_MODEL_NAME",
    "DEFAULT_HF_ENDPOINT",
    "DEFAULT_CACHE_DIR",
]
