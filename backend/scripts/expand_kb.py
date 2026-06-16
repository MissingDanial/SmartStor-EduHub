"""知识库扩写脚本（v2 — 第二轮）。

设计：
1. 读 Web 候选 JSON（人工用 WebSearch 抓的）
2. 对每个 (doc_type × 学科) 组合，调用 LLM 改写候选为标准格式
3. 落盘到 custom_data/，命名 {prefix}-custom-{NNN}.json
4. 跑 reindex_incremental.py 增量嵌入

为什么走 custom_data/ 而不是 seed_corpus.py 的 _APPENDED 数组？
- 不污染 git diff（demo / 实验性内容不进主干）
- custom 命名空间独立，reindex 自动按 id diff
- builtin 跑得稳了，custom 才容易回滚

用法:
    # 1) 人工用 WebSearch 抓候选, 存到 _gen_data/seeds.json:
    #    [
    #      {"target": "教学目标/case/计算机", "subject": "计算机",
    #       "doc_type": "case", "level": "A",
    #       "raw_text": "教创赛 2024 XX 大学《XX》目标 '能...' ..."},
    #      ...
    #    ]
    #
    # 2) 跑扩写:
    #    python scripts/expand_kb.py --dim 教学目标 \\
    #        --seeds _gen_data/seeds.json \\
    #        --out-dir custom_data
    #
    # 3) 嵌入:
    #    python scripts/reindex_incremental.py --collection 教学目标
    #
    # 4) 测试回归:
    #    pytest tests/ -v

参数:
    --dim           维度名（必填）：教学目标 / 教学内容 / ...
    --seeds         候选 JSON 文件路径
    --out-dir       输出目录（默认 custom_data）
    --prefix        id 前缀（默认从 DIM_TO_COLLECTION 自动取）
    --provider      LLM provider（默认 anthropic）
    --start-idx     起始编号（默认 002，跳过 001）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# 让脚本能找到 src/cdes
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pydantic import BaseModel, Field, ValidationError  # noqa: E402

from cdes.core.config import get_settings  # noqa: E402
from cdes.core.logging import configure_logging, get_logger  # noqa: E402
from cdes.knowledge import DIM_TO_COLLECTION, TEACHING_OBJECTIVE  # noqa: E402
from cdes.rag.llm.factory import get_llm_provider  # noqa: E402

log = get_logger("expand.kb")

# ── 常量 ────────────────────────────────────────────
PREFIX_TO_COLL: dict[str, str] = {
    "obj-": "dim_teaching_objective",
    "con-": "dim_teaching_content",
    "mod-": "dim_teaching_model",
    "met-": "dim_teaching_method",
    "org-": "dim_teaching_organization",
    "asm-": "dim_teaching_assessment",
    "mat-": "matrix_cross_subject",
}
COLL_TO_PREFIX: dict[str, str] = {v: k for k, v in PREFIX_TO_COLL.items()}
DIM_TO_PREFIX: dict[str, str] = {
    dim: COLL_TO_PREFIX[coll] for dim, coll in DIM_TO_COLLECTION.items()
}
# 跨学科矩阵不在 6 维里, 单独处理
MATRIX_PREFIX = "mat-"
MATRIX_COLL = "matrix_cross_subject"

VALID_DOC_TYPES = {"rubric", "case", "counter_example", "improvement"}
VALID_LEVELS = {"A", "B", "C", "D", "A+", "A-"}
# 学科白名单 (12 个枚举)
VALID_SUBJECTS = {
    # 理工 (6)
    "电子", "计算机", "物理", "化学", "工程", "生物", "医学",
    # 人文 (5)
    "文学", "历史", "哲学", "艺术", "思政",
    # 社科 (4)
    "管理", "教育", "心理", "经济",
}

# ── 已有 builtin id 集合（避免冲突）────────────────
def _builtin_ids() -> set[str]:
    """从 seed_corpus.py 的内置 6 维 + 跨学科里抽所有 id。"""
    from cdes.knowledge import COLLECTIONS

    ids: set[str] = set()
    for items in COLLECTIONS.values():
        for it in items:
            if "id" in it:
                ids.add(it["id"])
    return ids


# ── Pydantic 输出 schema ────────────────────────
class ItemMeta(BaseModel):
    """单条目的 metadata 字段（兼容 LLM 拍平/嵌套两种风格）."""

    dim: str = ""
    doc_type: str = ""
    level: str = ""
    subject: str = ""  # 跨学科可空
    model: str = ""  # 可选
    bloom: str = ""  # 可选
    source: str = ""  # 可选


class KBItem(BaseModel):
    """扩写输出的单条标准条目（接受平铺 + 嵌套 metadata 两种风格）."""

    id: str = "__ID__"
    content: str = Field(min_length=60, max_length=500)
    metadata: ItemMeta | None = None

    @classmethod
    def from_loose(cls, raw: dict[str, Any]) -> "KBItem":
        """从 LLM 输出的 dict (平铺或嵌套) 构造 KBItem, 容错处理."""
        r = dict(raw)
        # 平铺风格: 顶层有 dim/doc_type/level/subject/source/model/bloom
        # 嵌套风格: 在 metadata 子 dict 里
        meta_keys = {"dim", "doc_type", "level", "subject", "model", "bloom", "source"}
        flat_meta = {k: r.pop(k) for k in list(r.keys()) if k in meta_keys and k != "id"}
        meta = dict(r.get("metadata") or {})
        for k, v in flat_meta.items():
            meta.setdefault(k, v)
        # 兜底: id 在 metadata 里被误塞
        meta.pop("id", None)
        r["metadata"] = meta
        return cls.model_validate(r)


class KBItemList(BaseModel):
    """批量模式: LLM 一次返回 5 条标准条目."""

    items: list[KBItem]


# ── Prompt 模板 ─────────────────────────────────
SYSTEM_PROMPT = """你是 CDES-Agent 知识库扩写员。基于给定的【目标清单】（可能含/不含源素材），
批量生成 {batch_size} 条教学评估库标准条目，严格遵循已有 corpus 的中文风格。

风格规范：
- content 长度 80-480 字（中文计字）
- 以"案例："/"反例："/"改进建议："/"A 级..."开头
- 含具体课程名、获奖名、教材版本、毕业指标点编号等可查证细节
- 思政元素自然融入（工程伦理 / 家国情怀 / 科学精神），不生硬贴标签
- 动词用布鲁姆可测动词：列出/复述/解释/归纳/执行/分析/评估/设计/创作
- source 字段标"2024 教创赛案例" / "中国大学MOOC" / "教学目标库" / "诊断反例库" / "改进模板库"

字段约束（metadata）：
- dim        必填，与指定维度一致
- doc_type   必填，仅限 rubric / case / counter_example / improvement
- level      必填，仅限 A / B / C / D / A+ / A-
- subject    必填，仅限 12 个枚举值（见下）
- source     必填

学科白名单 (12 个)：
  理工: 电子 / 计算机 / 物理 / 化学 / 工程 / 生物 / 医学
  人文: 文学 / 历史 / 哲学 / 艺术 / 思政
  社科: 管理 / 教育 / 心理 / 经济

id 命名：每条 id 字段填 "__ID__"，由脚本后处理替换为 {prefix}custom-NNN。

严格输出 JSON：{{"items": [<{batch_size} 条>}}。不要解释，不要前缀，不要 markdown 包裹。"""


def build_user_prompt_single(seed: dict[str, Any], dim: str) -> str:
    """构造单条扩写 prompt."""
    raw_text = seed.get("raw_text", "").strip()
    raw_block = (
        f"源素材:\n---\n{raw_text}\n---\n" if raw_text else "源素材: (无, 请自行创作)\n"
    )
    return f"""维度: {dim}
doc_type: {seed["doc_type"]}
level: {seed["level"]}
subject: {seed.get("subject", "")}
{raw_block}
请基于以上改写 1 条标准条目。"""


def build_user_prompt_batch(seeds: list[dict[str, Any]], dim: str) -> str:
    """构造 batch 模式 prompt（一次生成 N 条）."""
    lines = [f"维度: {dim}", f"共 {len(seeds)} 条目标（按顺序生成, 互不重复）", ""]
    is_matrix = dim == "跨学科矩阵"
    for i, seed in enumerate(seeds, 1):
        lines.append(f"--- 目标 {i} ---")
        if is_matrix:
            # 跨学科矩阵种子字段是 from/to/weight (不是 level/subject/doc_type)
            lines.append(f"from: {seed.get('from', '?')}")
            lines.append(f"to: {seed.get('to', '?')}")
            lines.append(f"weight: {seed.get('weight', 0.0)}")
        else:
            lines.append(f"doc_type: {seed['doc_type']}")
            lines.append(f"level: {seed['level']}")
            lines.append(f"subject: {seed.get('subject', '')}")
        raw_text = seed.get("raw_text", "").strip()
        if raw_text:
            lines.append(f"源素材:\n{raw_text[:500]}")
        else:
            lines.append("源素材: (无, 请自行创作)")
        lines.append("")
    if is_matrix:
        matrix_tail = (
            f"请生成 {len(seeds)} 条跨学科迁移矩阵条目, id 都填 \"__ID__\"。"
            "每条 content 用 'from→to 迁移权重 W：' 开头，"
            "说明迁移方法、典型案例、共用毕业要求指标点，80-300 字。"
            "metadata 仅写 dim='跨学科矩阵' 和 source='迁移矩阵'，"
            "from/to/weight 直接写入 content 文本即可，不要放进 metadata。"
        )
        lines.append(matrix_tail)
    else:
        lines.append(f"请生成 {len(seeds)} 条标准条目, id 都填 \"__ID__\"。")
    return "\n".join(lines)


# ── 扩写器 ─────────────────────────────────────
class KBExpander:
    """协调 Web 候选 + LLM 改写 + 落盘."""

    def __init__(self, *, provider_name: str = "anthropic") -> None:
        # 强制用指定的 provider（避免 lifespan 干扰）
        import os
        os.environ["CDES_LLM_PROVIDER"] = provider_name
        # 清 settings 缓存 + llm cache
        from cdes.core.config import reset_settings_cache
        from cdes.rag.llm.factory import clear_llm_provider_cache

        reset_settings_cache()
        clear_llm_provider_cache()
        self._llm = get_llm_provider()
        self._existing_ids = _builtin_ids()
        log.info("expand.init", provider=self._llm.name, existing=len(self._existing_ids))

    def expand_one(self, seed: dict[str, Any], dim: str) -> KBItem | None:
        """调用 LLM 改写 1 条（单条模式）."""
        user = build_user_prompt_single(seed, dim)
        try:
            obj = self._llm.invoke_json(
                system=SYSTEM_PROMPT.format(batch_size=1, prefix=""),
                user=user,
                schema=KBItem,
                max_tokens=2048,
                temperature=0.4,
            )
        except Exception as exc:
            log.error("expand.llm_failed", error=str(exc), seed_id=seed.get("target"))
            return None

        if obj.id == "__ID__" and not obj.content:
            log.warning("expand.empty_items", seed=seed.get("target"))
            return None
        return self._validate(obj, dim)

    def expand_batch(
        self, seeds: list[dict[str, Any]], dim: str, prefix: str, *, max_retries: int = 2
    ) -> list[KBItem]:
        """调用 LLM 一次返回 N 条 (batch 模式, 节省 token).

        用 invoke() 走纯文本路径（避开 MiniMax 嵌套 tool_use schema bug），
        手动解析 JSON 数组后 Pydantic 校验。
        """
        if not seeds:
            return []
        user = build_user_prompt_batch(seeds, dim)
        last_err: Exception | None = None
        for attempt in range(max_retries + 1):
            try:
                text = self._llm.invoke(
                    system=SYSTEM_PROMPT.format(batch_size=len(seeds), prefix=prefix),
                    user=user,
                    max_tokens=8192,
                    temperature=0.5,
                )
                items_raw = _parse_json_array(text)
                if not items_raw:
                    raise ValueError(f"无法从 LLM 输出解析 JSON 数组: {text[:200]!r}")
                # Pydantic 校验（容错平铺/嵌套 metadata）
                results: list[KBItem] = []
                for i, raw in enumerate(items_raw):
                    if not isinstance(raw, dict):
                        log.warning("expand.batch_item_not_dict", idx=i, type=type(raw).__name__)
                        continue
                    try:
                        item = KBItem.from_loose(raw)
                    except Exception as exc:
                        log.warning("expand.batch_item_invalid", idx=i, error=str(exc)[:120])
                        continue
                    valid = self._validate(item, dim)
                    if valid is None:
                        continue
                    results.append(valid)
                if results:
                    return results
                last_err = ValueError("所有 items 校验失败")
            except Exception as exc:
                last_err = exc
                log.warning("expand.batch_attempt_failed", attempt=attempt + 1, error=str(exc)[:200])
        log.error("expand.batch_failed", error=str(last_err)[:200] if last_err else "?", n=len(seeds))
        return []

    @staticmethod
    def _validate(item: KBItem, dim: str) -> KBItem | None:
        md = item.metadata
        if not md:
            log.warning("expand.no_metadata", id=item.id)
            return None
        if md.dim and md.dim != dim:
            log.warning("expand.dim_mismatch", got=md.dim, expected=dim)
        if dim == "跨学科矩阵":
            # 跨学科矩阵只校验 source, 不强求 doc_type/level/subject
            if not md.source:
                log.warning("expand.no_source", id=item.id)
                return None
            return item
        if md.doc_type not in VALID_DOC_TYPES:
            log.warning("expand.bad_doc_type", got=md.doc_type)
            return None
        if md.level not in VALID_LEVELS:
            log.warning("expand.bad_level", got=md.level)
            return None
        if md.subject and md.subject not in VALID_SUBJECTS:
            log.warning("expand.bad_subject", got=md.subject)
            return None
        return item

    def write_to_custom(
        self,
        item: KBItem,
        *,
        out_dir: Path,
        prefix: str,
        start_idx: int,
        used_idx: set[int],
    ) -> Path:
        """写一条到 custom_data/，分配 custom-NNN 编号."""
        # 找下一个未用编号
        n = start_idx
        while n in used_idx:
            n += 1
        used_idx.add(n)
        # 拼成 obj-custom-NNN (prefix 已含尾随 -)
        base = prefix.rstrip("-")  # "obj" / "con" / ...
        item.id = f"{base}-custom-{n:03d}"
        out_path = out_dir / f"{item.id}.json"
        out_path.write_text(
            json.dumps(item.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        log.info("expand.written", path=str(out_path), id=item.id)
        return out_path


def _parse_json_array(text: str) -> list[dict[str, Any]] | None:
    """从 LLM 输出中解析 JSON 数组（容忍 markdown / 前缀 / 截断）。"""
    import re

    if not text:
        return None
    # 去 markdown fence
    fence = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    if fence:
        try:
            data = json.loads(fence.group(1))
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass
    # 整体 parse
    try:
        data = json.loads(text.strip())
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and "items" in data and isinstance(data["items"], list):
            return data["items"]
    except json.JSONDecodeError:
        pass
    # 找第一个 [ 到最后一个 ]
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            data = json.loads(text[start : end + 1])
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass
    return None


# ── main ────────────────────────────────────────────
def main() -> int:
    parser = argparse.ArgumentParser(description="知识库扩写 (v2)")
    parser.add_argument("--dim", required=True, help="维度名: 教学目标 / 教学内容 / ...")
    parser.add_argument("--seeds", required=True, help="候选 JSON 文件路径")
    parser.add_argument("--out-dir", default="custom_data", help="输出目录")
    parser.add_argument("--provider", default="anthropic", help="LLM provider")
    parser.add_argument("--start-idx", type=int, default=2, help="起始 custom 编号 (跳过 001)")
    parser.add_argument("--batch-size", type=int, default=5, help="每批 LLM 调用的条目数 (1=单条, 5=批量)")
    args = parser.parse_args()

    configure_logging("INFO", json_output=False)
    dim = args.dim
    if dim == "跨学科矩阵":
        prefix = MATRIX_PREFIX
        coll = MATRIX_COLL
    elif dim in DIM_TO_COLLECTION:
        prefix = DIM_TO_PREFIX[dim]
        coll = DIM_TO_COLLECTION[dim]
    else:
        print(f"❌ 未知维度: {dim}. 可选: {list(DIM_TO_COLLECTION.keys())} / 跨学科矩阵")
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 读 seeds
    seeds_path = Path(args.seeds)
    if not seeds_path.exists():
        print(f"❌ 找不到 seeds 文件: {seeds_path}")
        return 1
    seeds = json.loads(seeds_path.read_text(encoding="utf-8"))
    print(f"📥 读到 {len(seeds)} 条候选 (dim={dim}, provider={args.provider})")

    # 找 custom_data 里已用编号
    used_idx: set[int] = set()
    for fp in out_dir.glob(f"{prefix}custom-*.json"):
        m = re.match(rf"{re.escape(prefix)}custom-(\d+)", fp.stem)
        if m:
            used_idx.add(int(m.group(1)))

    expander = KBExpander(provider_name=args.provider)
    written: list[Path] = []
    batch_size = max(1, args.batch_size)

    if batch_size == 1:
        # 单条模式 (demo 用)
        for i, seed in enumerate(seeds, 1):
            print(f"\n[{i}/{len(seeds)}] 目标: {seed.get('target', '?')}")
            item = expander.expand_one(seed, dim)
            if item is None:
                print("  ❌ LLM 改写失败, 跳过")
                continue
            path = expander.write_to_custom(
                item, out_dir=out_dir, prefix=prefix,
                start_idx=args.start_idx, used_idx=used_idx,
            )
            written.append(path)
            print(f"  ✓ {path.name}: {item.content[:60]}...")
    else:
        # 批量模式 (生产用, 节省 5x LLM 调用)
        n_batches = (len(seeds) + batch_size - 1) // batch_size
        for b, batch_start in enumerate(range(0, len(seeds), batch_size), 1):
            batch = seeds[batch_start : batch_start + batch_size]
            print(f"\n[Batch {b}/{n_batches}] {len(batch)} 条 (seeds[{batch_start}:{batch_start+len(batch)}])")
            items = expander.expand_batch(batch, dim, prefix)
            if not items:
                print(f"  ❌ 整批失败, 跳过 {len(batch)} 条")
                continue
            for item in items:
                path = expander.write_to_custom(
                    item, out_dir=out_dir, prefix=prefix,
                    start_idx=args.start_idx, used_idx=used_idx,
                )
                written.append(path)
                print(f"  ✓ {path.name}: {item.content[:60]}...")

    print(f"\n✅ 写入 {len(written)}/{len(seeds)} 条到 {out_dir}/")
    print(f"   下一步: python scripts/reindex_incremental.py --collection {dim}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
