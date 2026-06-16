"""CORS 配置。"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cdes.core.config import Settings


def configure_cors(app: FastAPI, settings: Settings) -> None:
    """开发默认 *，生产改白名单（CDES_CORS_ALLOW_ORIGINS=comma,separated）。"""
    origins = settings.cors_allow_origins
    # 兼容字符串 "a,b,c" → ["a","b","c"]
    if isinstance(origins, str):
        origins = [o.strip() for o in origins.split(",") if o.strip()]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
