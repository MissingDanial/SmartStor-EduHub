"""知识库：把 app.py 里的 KNOWLEDGE_BASE 灌进 SQLite + 提供内存查询。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cdes.core.logging import get_logger

log = get_logger("rag.kb")

# ── 默认种子数据（与原 app.py 保持一致）────────────────
DEFAULT_KNOWLEDGE_BASE: dict[str, Any] = {
    "案例库": [
        {"name": "西交大《创新思维训练》", "award": "教创赛国二(2022)", "points": ["悖论导入激发认知冲突", "BOPPPS桥接环节设计"], "subject": "创新"},
        {"name": "华南理工《电路原理》", "award": "教创赛国一(2021)", "points": ["三维目标与毕业指标精准对应", "学情诊断前置"], "subject": "电子"},
        {"name": "复旦《思政+专业融合》", "award": "教创赛省特(2023)", "points": ["学科史叙事融入思政", "思政元素自然渗透"], "subject": "思政"},
        {"name": "清华《创新管理》", "award": "省一(2022)", "points": ["PBL项目式学习完整框架", "跨学科迁移参照"], "subject": "管理"},
        {"name": "浙大《组织行为学》", "award": "省特等奖", "points": ["课堂节奏螺旋递进设计", "四阶段教学组织"], "subject": "心理"},
        {"name": "山大《PBL变式模型》", "award": "校特等(2023)", "points": ["BOPPPS+PBL混合模型", "参与式学习环节设计"], "subject": "教育"},
    ],
    "模型库": [
        {"name": "BOPPPS", "适用课型": "理论/混合", "环节": ["Bridge-in", "Objective", "Pre-assessment", "Participatory Learning", "Post-assessment", "Summary"]},
        {"name": "PBL", "适用课型": "项目/实践", "环节": ["项目发布", "团队组建", "探究实施", "成果展示", "反思评价"]},
        {"name": "对分课堂", "适用课型": "理论/研讨", "环节": ["讲授", "内化吸收", "讨论", "小结"]},
    ],
    "方法库": [
        {"name": "小组辩论", "布鲁姆层级": "评价", "互动类型": "高互动"},
        {"name": "案例教学", "布鲁姆层级": "应用/分析", "互动类型": "中互动"},
        {"name": "角色扮演", "布鲁姆层级": "应用", "互动类型": "高互动"},
        {"name": "实时投票", "布鲁姆层级": "理解", "互动类型": "低互动"},
    ],
    "迁移权重": {
        "历史→政治学": 0.9, "物理→工程": 0.85, "化学→生物": 0.7, "计算机→信管": 0.8,
    },
}


def _ensure_kb_table(db: Session) -> None:
    """轻量级：首启建 kb_items 表（避免主 ORM 变更波及）。"""
    from sqlalchemy import Column, Integer, String, Text, UniqueConstraint
    from sqlalchemy.orm import DeclarativeBase

    class _KBBase(DeclarativeBase):
        pass

    class _KBItem(_KBBase):
        __tablename__ = "kb_items"
        __table_args__ = (UniqueConstraint("category", "name", name="uq_kb_cat_name"),)
        id = Column(Integer, primary_key=True)
        category = Column(String(50), index=True, nullable=False)
        name = Column(String(200), index=True, nullable=False)
        payload_json = Column(Text, default="{}")

    # 注册到 metadata（如果未注册）
    _KBBase.metadata.create_all(db.get_bind(), tables=[_KBItem.__table__], checkfirst=True)
    return _KBItem  # type: ignore[return-value]


def seed_default_knowledge_base(db: Session) -> int:
    """灌种子知识库（幂等：已存在同名项跳过）。返回新增条数。"""
    _KBItem = _ensure_kb_table(db)
    inserted = 0
    for category, items in DEFAULT_KNOWLEDGE_BASE.items():
        if category == "迁移权重":
            # 迁移权重作单条特殊存储
            existing = db.execute(
                select(_KBItem).where(_KBItem.category == category, _KBItem.name == "__default__")
            ).scalar_one_or_none()
            if existing is None:
                db.add(
                    _KBItem(
                        category=category,
                        name="__default__",
                        payload_json=json.dumps(items, ensure_ascii=False),
                    )
                )
                inserted += 1
        else:
            for item in items:  # type: ignore[union-attr]
                name = item.get("name", "")
                if not name:
                    continue
                existing = db.execute(
                    select(_KBItem).where(_KBItem.category == category, _KBItem.name == name)
                ).scalar_one_or_none()
                if existing is None:
                    db.add(
                        _KBItem(
                            category=category,
                            name=name,
                            payload_json=json.dumps(item, ensure_ascii=False),
                        )
                    )
                    inserted += 1
    db.commit()
    if inserted:
        log.info("kb.seeded", items=inserted)
    return inserted


def load_kb(db: Session) -> dict[str, list[dict[str, Any]]]:
    """把 KB 整表读到内存（小型数据集，启动后全量加载即可）。"""
    _KBItem = _ensure_kb_table(db)
    out: dict[str, list[dict[str, Any]]] = {}
    for row in db.execute(select(_KBItem)).scalars().all():
        out.setdefault(row.category, []).append(json.loads(row.payload_json))
    return out
