"""增量 reindex 向量数据库。

支持三种数据源：
1. 内置 seed_corpus.py（68 条基线）
2. custom_data/*.json（用户自添加）
3. 通过 --collection 限定某个维度

增量逻辑（按 id diff）：
  to_add    = expected - existing    → 新建（首次或用户新加的）
  to_remove = existing - expected    → 删除（用户删除/重命名后）
  to_update = 交集但 content 变了     → 重新嵌入（hash 比对）
  unchanged = 交集且 hash 相同        → 跳过（0 token / 0 ms）

用法：
    python scripts/reindex_incremental.py                     # 全部 7 个 collection
    python scripts/reindex_incremental.py --collection 教学目标 # 只 reindex 一个维度
    python scripts/reindex_incremental.py --dry-run            # 打印 diff 不写盘
    python scripts/reindex_incremental.py --reset              # 清空某 collection 后重建
    python scripts/reindex_incremental.py --skip-seed          # 跳过内置基线，只用 custom_data
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

# 让脚本能找到 src/cdes
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cdes.core.logging import configure_logging, get_logger  # noqa: E402
from cdes.knowledge import COLLECTIONS, DIM_TO_COLLECTION  # noqa: E402
from cdes.vectorstore import Document  # noqa: E402
from cdes.vectorstore import get_embedder, get_vector_store  # noqa: E402

log = get_logger("reindex.incremental")

# custom_data 目录约定
CUSTOM_DATA_DIR = Path(__file__).resolve().parents[1] / "custom_data"

# 文件名前缀 → collection 名
PREFIX_TO_COLLECTION: dict[str, str] = {
    "obj-": "dim_teaching_objective",
    "con-": "dim_teaching_content",
    "mod-": "dim_teaching_model",
    "met-": "dim_teaching_method",
    "org-": "dim_teaching_organization",
    "asm-": "dim_teaching_assessment",
    "mat-": "matrix_cross_subject",
}


def _content_hash(item: dict[str, Any]) -> str:
    """计算 content + metadata 的 hash，用于检测变更。"""
    h = hashlib.sha256()
    h.update((item.get("content") or "").encode("utf-8"))
    # metadata 也参与 hash（key 排序保证稳定）
    md_str = json.dumps(item.get("metadata", {}), sort_keys=True, ensure_ascii=False)
    h.update(md_str.encode("utf-8"))
    return h.hexdigest()[:16]


# ── 数据源加载 ──────────────────────────────────────────
def load_builtin_corpus() -> dict[str, list[dict[str, Any]]]:
    """从 seed_corpus.py 加载 68 条基线。"""
    return {coll: list(items) for coll, items in COLLECTIONS.items()}


def load_custom_data() -> dict[str, list[dict[str, Any]]]:
    """从 custom_data/*.json 加载用户自定义条目。"""
    out: dict[str, list[dict[str, Any]]] = {coll: [] for coll in COLLECTIONS}

    if not CUSTOM_DATA_DIR.exists():
        log.info("custom_data.dir_missing", path=str(CUSTOM_DATA_DIR))
        return out

    for fp in sorted(CUSTOM_DATA_DIR.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            log.warning("custom_data.json_invalid", file=fp.name, error=str(e))
            continue

        # 校验
        _id = data.get("id")
        if not _id:
            log.warning("custom_data.missing_id", file=fp.name)
            continue
        if not data.get("content"):
            log.warning("custom_data.missing_content", file=fp.name)
            continue
        if _id != fp.stem:
            log.warning(
                "custom_data.id_mismatch",
                file=fp.name,
                stem=fp.stem,
                id_field=_id,
            )
            continue

        # 根据文件名前缀路由 collection
        coll = None
        for prefix, target in PREFIX_TO_COLLECTION.items():
            if fp.name.startswith(prefix):
                coll = target
                break
        if coll is None:
            log.warning("custom_data.unknown_prefix", file=fp.name)
            continue

        out[coll].append(data)
        log.info("custom_data.loaded", file=fp.name, collection=coll)

    return out


# ── Diff 计算 ──────────────────────────────────────────
def compute_diff(
    expected: list[dict[str, Any]],
    existing: list[dict[str, Any]],
) -> tuple[list[dict], list[str], list[dict]]:
    """按 id diff。

    Returns:
        to_add:   expected 中新增的
        to_remove: existing 中要被删的
        to_update: 交集但 content 变化需要重新嵌入的
    """
    exp_by_id = {it["id"]: it for it in expected}
    ex_by_id = {it["id"]: it for it in existing}

    to_add = [exp_by_id[i] for i in exp_by_id.keys() - ex_by_id.keys()]
    to_remove = list(ex_by_id.keys() - exp_by_id.keys())

    to_update: list[dict] = []
    for _id in exp_by_id.keys() & ex_by_id.keys():
        if _content_hash(exp_by_id[_id]) != _content_hash(ex_by_id[_id]):
            to_update.append(exp_by_id[_id])

    return to_add, to_remove, to_update


# ── 主流程 ─────────────────────────────────────────────
def reindex_collection(
    vs,
    embedder,
    collection: str,
    expected: list[dict[str, Any]],
    *,
    reset: bool = False,
    dry_run: bool = False,
) -> dict[str, int]:
    """单个 collection 增量 reindex。"""
    if reset and not dry_run:
        deleted = vs.delete(collection, ids=None)
        log.info("reindex.collection.reset", collection=collection, deleted=deleted)

    # 取当前写盘的 ids + content
    existing_ids = vs.list_ids(collection)
    fetched = vs.get_many(collection, existing_ids)
    existing_items = [
        {
            "id": _id,
            "content": fetched.get(_id, {}).get("content", ""),
            "metadata": fetched.get(_id, {}).get("metadata", {}),
        }
        for _id in existing_ids
    ]

    to_add, to_remove, to_update = compute_diff(expected, existing_items)

    if dry_run:
        return {
            "to_add": len(to_add),
            "to_remove": len(to_remove),
            "to_update": len(to_update),
            "unchanged": len(expected) - len(to_add) - len(to_update),
        }

    # 1) 删
    if to_remove:
        vs.delete(collection, ids=to_remove)
        log.info("reindex.removed", collection=collection, n=len(to_remove))

    # 2) 增 + 改（一起重新 embed）
    to_write = to_add + to_update
    if to_write:
        t0 = time.time()
        vectors = embedder.embed_texts([it["content"] for it in to_write])
        embed_ms = int((time.time() - t0) * 1000)
        docs = [
            Document(
                id=it["id"],
                content=it["content"],
                embedding=vec,
                metadata=it.get("metadata", {}),
            )
            for it, vec in zip(to_write, vectors, strict=True)
        ]
        vs.upsert(collection, docs)
        log.info(
            "reindex.upserted",
            collection=collection,
            added=len(to_add),
            updated=len(to_update),
            embed_ms=embed_ms,
        )

    return {
        "to_add": len(to_add),
        "to_remove": len(to_remove),
        "to_update": len(to_update),
        "unchanged": len(expected) - len(to_add) - len(to_update),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="增量 reindex 向量数据库")
    parser.add_argument(
        "--collection",
        choices=list(DIM_TO_COLLECTION.keys()) + list(COLLECTIONS.keys()) + ["all"],
        default="all",
        help="只 reindex 某个维度（默认 all）",
    )
    parser.add_argument("--dry-run", action="store_true", help="只打印 diff 不写盘")
    parser.add_argument("--reset", action="store_true", help="先清空 collection 再重建")
    parser.add_argument("--skip-seed", action="store_true", help="跳过内置基线，只用 custom_data")
    args = parser.parse_args()

    configure_logging("INFO", json_output=False)
    log.info(
        "reindex.start",
        collection=args.collection,
        dry_run=args.dry_run,
        reset=args.reset,
        skip_seed=args.skip_seed,
    )

    # 1) 加载数据源
    print("=" * 60)
    print("[1/3] 加载数据源")
    print("=" * 60)
    builtin = {} if args.skip_seed else load_builtin_corpus()
    custom = load_custom_data()

    # 合并：custom 覆盖 builtin 同 id 项（用户优先）
    expected: dict[str, list[dict[str, Any]]] = {}
    for coll in COLLECTIONS:
        merged = {it["id"]: it for it in builtin.get(coll, [])}
        for it in custom.get(coll, []):
            merged[it["id"]] = it  # custom 覆盖 builtin
        expected[coll] = list(merged.values())

    total = sum(len(v) for v in expected.values())
    custom_total = sum(len(v) for v in custom.values())
    print(f"  内置基线: {sum(len(v) for v in builtin.values())} 条")
    print(f"  custom_data: {custom_total} 条 (来自 {CUSTOM_DATA_DIR})")
    print(f"  合并后: {total} 条")

    # 2) 选择要 reindex 的 collection
    print()
    print("=" * 60)
    print(f"[2/3] 增量 diff（{'DRY-RUN' if args.dry_run else 'WRITE'}）")
    print("=" * 60)

    if args.collection == "all":
        target_colls = list(COLLECTIONS.keys())
    else:
        coll = (
            DIM_TO_COLLECTION[args.collection]
            if args.collection in DIM_TO_COLLECTION
            else args.collection
        )
        target_colls = [coll]

    # 初始化（首次会下载模型；后续走本地缓存）
    vs = get_vector_store()
    embedder = get_embedder()

    grand_total = {"add": 0, "remove": 0, "update": 0, "unchanged": 0}
    for coll in target_colls:
        items = expected[coll]
        if not items:
            print(f"  [SKIP] {coll:35s}  无数据（custom_data 也没提供）")
            continue
        stats = reindex_collection(
            vs, embedder, coll, items, reset=args.reset, dry_run=args.dry_run
        )
        grand_total["add"] += stats["to_add"]
        grand_total["remove"] += stats["to_remove"]
        grand_total["update"] += stats["to_update"]
        grand_total["unchanged"] += stats["unchanged"]
        action = "DRY" if args.dry_run else "RUN"
        print(
            f"  [{action}] {coll:35s} "
            f"+{stats['to_add']:2d} ~{stats['to_update']:2d} "
            f"-{stats['to_remove']:2d} ={stats['unchanged']:2d}  "
            f"(total now={vs.count(coll) if not args.dry_run else 'N/A'})"
        )

    # 3) 验收
    print()
    print("=" * 60)
    print("[3/3] 总结")
    print("=" * 60)
    print(f"  新增: {grand_total['add']}")
    print(f"  更新: {grand_total['update']}（content/metadata 变化）")
    print(f"  删除: {grand_total['remove']}（用户移除/重命名）")
    print(f"  跳过: {grand_total['unchanged']}（hash 相同，无需重 embed）")
    if args.dry_run:
        print("\n  [DRY-RUN] 未写盘，去掉 --dry-run 真正执行")
    else:
        saved = grand_total["unchanged"]
        total_now = grand_total["add"] + grand_total["update"] + saved
        pct = 100 * saved / total_now if total_now > 0 else 0
        print(f"\n  [OK] 本次 reindex 节省了 {saved} 条 embed（{pct:.0f}% 命中率）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
