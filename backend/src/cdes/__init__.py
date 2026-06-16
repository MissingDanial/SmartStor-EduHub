"""CDES-Agent Backend.

课程设计专家系统智能体 — FastAPI 后端。
"""

__version__ = "1.0.0"

from cdes.main import create_app

__all__ = ["create_app", "__version__"]
