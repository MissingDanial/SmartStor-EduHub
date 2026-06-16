"""版本兼容路由：把 /api/* 注册为 /api/v1/* 同 handler。"""

from __future__ import annotations

from collections.abc import Iterable

from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute


def register_v1_aliases(app: FastAPI) -> None:
    """遍历 app.routes，对 /api/* 路径再注册一份 /api/v1/* 路径（指向同一 handler）。

    用 FastAPI 的 add_api_route 重新加一遍，确保 dependant / methods 完整初始化。
    """
    seen_paths: set[str] = set()
    for route in list(app.routes):
        if not isinstance(route, APIRoute):
            continue
        if not route.path.startswith("/api/"):
            continue
        if route.path.startswith("/api/v1/"):
            continue
        v1_path = "/api/v1" + route.path[len("/api"):]
        if v1_path in seen_paths:
            continue
        seen_paths.add(v1_path)
        methods = list(route.methods or [])
        if not methods:
            continue
        # 重新挂载到 v1 路径
        app.add_api_route(
            path=v1_path,
            endpoint=route.endpoint,
            methods=methods,
            name=route.name + "_v1" if route.name else None,
            response_model=getattr(route, "response_model", None),
            status_code=getattr(route, "status_code", None),
            tags=list(getattr(route, "tags", []) or []),
            summary=getattr(route, "summary", None),
            description=getattr(route, "description", None),
            response_description=getattr(route, "response_description", "Successful Response"),
            dependencies=list(getattr(route, "dependencies", []) or []),
        )


def collect_api_paths(router: APIRouter) -> Iterable[str]:
    """辅助：列出 router 里的全部路径（测试/文档用）。"""
    for r in router.routes:
        if isinstance(r, APIRoute):
            yield r.path
