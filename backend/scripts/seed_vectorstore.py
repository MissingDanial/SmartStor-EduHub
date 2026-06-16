"""向量化 6 维度评估库 + 跨学科迁移矩阵到 Chroma（持久化到本地）。

幂等：每个 collection 检查 count()，已有数据则跳过。
首次运行：
  1. 下载 BAAI/bge-small-zh-v1.5 模型到 HF 缓存
  2. 用模型嵌入 60 + 8 = 68 条文本
  3. 写入 chroma_data/

后续运行：
  - 直接复用磁盘上的向量，秒级完成
  - 不重新下载模型（已缓存）
  - 不重新计算 embedding
  - 业务代码启动时直接 query

用法：
    python scripts/seed_vectorstore.py            # 增量/首次
    python scripts/seed_vectorstore.py --reset    # 清空所有 collection 后重建
    python scripts/seed_vectorstore.py --dim 教学目标  # 只重建某个维度
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# 让脚本能找到 src/cdes
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cdes.core.logging import configure_logging, get_logger  # noqa: E402
from cdes.knowledge import COLLECTIONS, DIM_TO_COLLECTION  # noqa: E402
from cdes.vectorstore import Document  # noqa: E402
from cdes.vectorstore import get_embedder, get_vector_store  # noqa: E402

log = get_logger("seed.vectorstore")


def seed_collection(
    vs,
    embedder,
    collection: str,
    items: list[dict],
    *,
    reset: bool = False,
) -> dict[str, int]:
    """单个 collection 幂等 seed。"""
    if reset:
        deleted = vs.delete(collection, ids=None)
        log.info("seed.collection.reset", collection=collection, deleted=deleted)

    existing = vs.count(collection)
    if existing > 0 and not reset:
        log.info("seed.collection.skip", collection=collection, existing=existing)
        return {"existing": existing, "added": 0, "skipped": len(items)}

    # 嵌入（首次：耗时约 30-60s 取决于机器；后续：count > 0 时根本走不到这里）
    t0 = time.time()
    contents = [it["content"] for it in items]
    vectors = embedder.embed_texts(contents)
    embed_ms = int((time.time() - t0) * 1000)

    docs = [
        Document(id=it["id"], content=it["content"], embedding=vec, metadata=it.get("metadata", {}))
        for it, vec in zip(items, vectors, strict=True)
    ]
    added = vs.upsert(collection, docs)

    log.info(
        "seed.collection.done",
        collection=collection,
        total=len(items),
        added=added,
        embed_ms=embed_ms,
    )
    return {"existing": 0, "added": added, "skipped": 0, "embed_ms": embed_ms}


def main() -> int:
    parser = argparse.ArgumentParser(description="向量化 6 维度评估库")
    parser.add_argument("--reset", action="store_true", help="清空所有 collection 后重建")
    parser.add_argument("--dim", choices=list(DIM_TO_COLLECTION.keys()) + ["matrix", "all"], default="all",
                        help="只重建某个维度（默认全部）")
    args = parser.parse_args()

    configure_logging("INFO", json_output=False)
    log.info("seed.start", reset=args.reset, dim=args.dim)

    # 1) 初始化（首次会下载 BAAI/bge-small-zh-v1.5 模型，约 95MB）
    print("=" * 60)
    print("[1/3] 初始化向量数据库 + 嵌入器")
    print("=" * 60)
    t0 = time.time()
    vs = get_vector_store()
    embedder = get_embedder()
    print(f"  VectorStore: {vs.__class__.__name__}  Embedder: {embedder.name}  dim={embedder.dim}")
    print(f"  初始化耗时: {time.time() - t0:.1f}s")

    # 2) 选择要 seed 的 collection
    print()
    print("=" * 60)
    print(f"[2/3] Seed 向量库（dim={args.dim}）")
    print("=" * 60)

    if args.dim == "all":
        targets = list(COLLECTIONS.items())
    elif args.dim == "matrix":
        targets = [("matrix_cross_subject", COLLECTIONS["matrix_cross_subject"])]
    else:
        coll = DIM_TO_COLLECTION[args.dim]
        targets = [(coll, COLLECTIONS[coll])]

    total_added = 0
    total_skipped = 0
    for coll, items in targets:
        stats = seed_collection(vs, embedder, coll, items, reset=args.reset)
        total_added += stats["added"]
        total_skipped += stats["skipped"]
        flag = "SKIP" if stats["existing"] > 0 and not args.reset else "ADD"
        print(f"  [{flag:4s}] {coll:35s} count={vs.count(coll):3d}  added={stats['added']}")

    # 3) 验收
    print()
    print("=" * 60)
    print("[3/3] 验收：实际查询一次")
    print("=" * 60)

    sample_query = "教学目标要可测，要有布鲁姆动词"
    results = vs.search("dim_teaching_objective", sample_query, top_k=3)
    print(f"  Query: {sample_query!r}")
    for r in results:
        print(f"    [{r.score:.3f}] {r.id:8s} | {r.content[:80]}…")

    print()
    print(f"[OK] 共 {len(COLLECTIONS)} 个 collection，总计 {vs.count_total()} 条向量")
    print(f"[DB] 持久化目录: {Path('./chroma_data').resolve()}")
    if total_added == 0 and not args.reset:
        print("[INFO] 数据已存在，本次跳过 embed。下次启动仍可直接检索，不会重算。")
    return 0


# 给 ChromaStore 加一个便利方法
def _count_total(self):  # type: ignore[no-untyped-def]
    return sum(self.count(c) for c in self.list_collections())


# monkey-patch（ducktype）
from cdes.vectorstore.chroma_store import ChromaStore  # noqa: E402
ChromaStore.count_total = _count_total  # type: ignore[attr-defined]


if __name__ == "__main__":
    raise SystemExit(main())
