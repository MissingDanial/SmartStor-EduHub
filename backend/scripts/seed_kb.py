"""手动灌种子知识库到 SQLite（一般 lifespan 自动执行，此脚本可独立运行）。"""

from __future__ import annotations

import sys
from pathlib import Path

# 让脚本能找到 src/cdes
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cdes.core.logging import configure_logging, get_logger  # noqa: E402
from cdes.db.session import session_scope  # noqa: E402
from cdes.rag.knowledge_base import seed_default_knowledge_base  # noqa: E402


def main() -> int:
    configure_logging("INFO", json_output=False)
    log = get_logger("seed")
    with session_scope() as db:
        n = seed_default_knowledge_base(db)
    log.info("seed.done", items=n)
    print(f"✅ Seeded {n} KB items.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
