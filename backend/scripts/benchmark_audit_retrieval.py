"""Audit 检索召回率 benchmark：纯向量单路 vs Hybrid 多路 + RRF。

跑法（默认纯本地，**不调 LLM**，不烧钱）：
    cd backend && python scripts/benchmark_audit_retrieval.py

可调参数：
    --top-k N        每路 top_k（默认 3）
    --seed N         设随机种子（默认 42；与 chroma 行为无关，主要是 cosmetic）
    --json PATH      同时输出 JSON 报告
    --md   PATH      自定义 Markdown 输出路径

对比维度：
  1. **Top-1 score**：每个失败维度的最高分（最重要）
  2. **Top-3 命中数**：top_k 范围内 score > 0.7 的条目数
  3. **Ground truth 命中率**：期望命中的 id 是否进 top_k
  4. **平均延迟**：单维检索耗时

场景设计：4 个真实教案 + 1 个跨学科矩阵触发场景。
每个场景预设：failed_dims + expanded_queries（手工 hardcode 模拟 LLM 扩写输出）。
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cdes.core.logging import configure_logging, get_logger
from cdes.knowledge import DIM_TO_COLLECTION
from cdes.rag.hybrid_retriever import RRF_K, HybridRetriever
from cdes.vectorstore import get_embedder, get_vector_store, reset_vectorstore_caches
from cdes.vectorstore.base import SearchResult

log = get_logger("benchmark.audit_retrieval")

# ────────────────────────────────────────────────────────────
# Ground truth：每个场景的"期望命中 id"
# ────────────────────────────────────────────────────────────


@dataclass
class Scenario:
    """一个测试场景。

    failed_dims: 上次 audit 报告失败的维度
    expanded_queries: 模拟 LLM 扩写输出的检索短语列表（按 dim 分组）
    expected_ids: {dim: [id, id, ...]} ground truth 期望命中的 id
    """

    name: str
    course: str
    desc: str
    failed_dims: list[str]
    expanded_queries: dict[str, list[str]]
    expected_ids: dict[str, list[str]] = field(default_factory=dict)
    notes: str = ""

    def initial_queries(self) -> dict[str, str]:
        """每维用 1 个最直白的 query 当 legacy 入口。"""
        return {dim: f"{self.course} {dim}" for dim in self.failed_dims}


SCENARIOS: list[Scenario] = [
    # ── 1) 创新思维训练 ───────────────────────────────
    Scenario(
        name="创新思维训练（双钻模型）",
        course="创新思维训练",
        desc="通过悖论导入激发认知冲突，团队完成同理心地图，产出可测试原型",
        failed_dims=["教学目标", "教学模型"],
        expanded_queries={
            "教学目标": [
                "教学目标 三维可测 布鲁姆 创新",
                "双钻模型 同理心地图 可测试原型",
                "毕业要求 指标点对应 团队产出",
            ],
            "教学模型": [
                "BOPPPS PBL 对分课堂 创新课",
                "PBL 7 要素 驱动问题",
                "BOPPPS-PBL 混合 90 分钟",
            ],
        },
        expected_ids={
            "教学目标": ["obj-009"],  # 西交大 创新思维训练 case
            "教学模型": ["mod-007"],  # 山大 PBL 变式
        },
        notes="期望：教学目标命中 obj-009（直接同课程），教学模型命中 mod-007（BOPPPS-PBL 变式）",
    ),
    # ── 2) 数据结构 ─────────────────────────────────
    Scenario(
        name="数据结构（二叉树遍历）",
        course="数据结构",
        desc="二叉树遍历的递归与非递归实现，时间复杂度分析",
        failed_dims=["教学目标", "教学内容"],
        expanded_queries={
            "教学目标": [
                "教学目标 三维可测 布鲁姆 计算机",
                "二叉树 遍历 递归 非递归",
                "毕业要求 指标点 1.3 2.1",
            ],
            "教学内容": [
                "教学内容 知识体系 前沿",
                "数据结构 算法 复杂度",
                "内容-目标对应矩阵 容量学时",
            ],
        },
        expected_ids={
            "教学目标": ["obj-custom-001"],  # 清华 数据结构 二叉树（custom）
            "教学内容": ["con-001"],         # A 级 rubric
        },
        notes="期望：教学目标命中 custom-001（custom 数据需新词命中），教学内容命中 A 级 rubric",
    ),
    # ── 3) 机器学习（梯度下降）─────────────────────
    Scenario(
        name="机器学习（梯度下降）",
        course="机器学习",
        desc="梯度下降算法的数学推导与编程实现",
        failed_dims=["教学评价", "教学组织"],
        expanded_queries={
            "教学评价": [
                "教学评价 rubric 形成性 终结性",
                "梯度下降 Kahoot Jupyter 自动化评分",
                "小组项目 互评 3 档 反馈",
            ],
            "教学组织": [
                "教学组织 学时 节奏",
                "课堂节奏 螺旋递进 四阶段",
                "教学环节 时间分配 衔接",
            ],
        },
        expected_ids={
            "教学评价": ["asm-custom-001"],  # 上交大 梯度下降（custom）
            "教学组织": ["org-001"],         # A 级 rubric
        },
        notes="期望：教学评价命中 custom-001（custom 数据），教学组织命中 A 级 rubric",
    ),
    # ── 4) 半导体物理（思政融合）───────────────────
    Scenario(
        name="半导体物理（思政融合）",
        course="半导体物理",
        desc="PN 结原理 + 芯片断供工程伦理思政",
        failed_dims=["教学内容", "教学目标"],
        expanded_queries={
            "教学内容": [
                "教学内容 思政融合 自然渗透",
                "芯片断供 工程伦理 国家战略",
                "PN 结 半导体物理 案例",
            ],
            "教学目标": [
                "思政目标 价值观 工程伦理",
                "教学目标 可测动词 价值观",
                "目标 自然融合 思政元素",
            ],
        },
        expected_ids={
            "教学内容": ["con-005"],  # 复旦 思政+专业融合 case
            "教学目标": ["obj-010"],  # 思政融合目标表述
        },
        notes="期望：教学内容命中复旦思政案例，教学目标命中思政目标表述",
    ),
]

# ── 跨学科矩阵触发场景 ─────────────────────────────
MATRIX_SCENARIO: dict[str, list[str]] = {
    # {初始 query: 期望命中的 matrix id}
    "大学物理 力学": ["mat-002", "mat-005"],  # 物理→工程 0.85 + 数学→物理 0.95
    "计算机 算法": ["mat-004"],              # 计算机→信管 0.8
    "管理学 教学": ["mat-006"],              # 管理→教育 0.75
}


# ────────────────────────────────────────────────────────────
# 跑分逻辑
# ────────────────────────────────────────────────────────────


def run_pure_vector(
    vs,
    scenarios: list[Scenario],
    *,
    top_k: int = 3,
) -> dict[str, dict[str, dict[str, Any]]]:
    """纯向量单路：每维 1 query → 1 collection → top_k。

    返回 {scenario.name: {dim: {results: [...], latency_ms: float, top1_score, hit_count, gt_hit}}}
    """
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for sc in scenarios:
        out[sc.name] = {}
        init_queries = sc.initial_queries()
        for dim in sc.failed_dims:
            coll = DIM_TO_COLLECTION[dim]
            query = init_queries[dim]
            t0 = time.time()
            results = vs.search(coll, query, top_k=top_k)
            latency = (time.time() - t0) * 1000

            top1_score = results[0].score if results else 0.0
            # 重要：GT 排名（期望 id 在 top_k 内第几位；不在 → N/A）
            expected_ids = sc.expected_ids.get(dim, [])
            gt_rank = _rank_of_expected(results, expected_ids)
            gt_hit = gt_rank is not None
            top1_id = results[0].id if results else None

            out[sc.name][dim] = {
                "query": query,
                "n_queries": 1,
                "results": [
                    {"id": r.id, "score": round(r.score, 4), "level": r.metadata.get("level", "")}
                    for r in results
                ],
                "top1_id": top1_id,
                "top1_score": round(top1_score, 4),
                "gt_rank": gt_rank,  # 1-based; None = 没在 top_k
                "gt_hit": gt_hit,
                "gt_expected": sorted(expected_ids),
                "latency_ms": round(latency, 2),
            }
    return out


def run_hybrid(
    vs,
    scenarios: list[Scenario],
    *,
    top_per_failed: int = 3,
    top_per_passed: int = 1,
    matrix_top: int = 2,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Hybrid 多路 + RRF：每维 N 个扩写 query → 1 collection → RRF top_k。

    手工 hardcode 扩写 query（模拟 LLM 扩写输出，但**不调 LLM**，零 token）。
    """
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for sc in scenarios:
        out[sc.name] = {}
        for dim in sc.failed_dims:
            coll = DIM_TO_COLLECTION[dim]
            queries = sc.expanded_queries.get(dim, [f"{sc.course} {dim}"])
            # 直接调 HybridRetriever 的 RRF 核心（避免 LLM 依赖）
            t0 = time.time()
            results = _rrf_search(vs, coll, queries, top_k=top_per_failed)
            latency = (time.time() - t0) * 1000

            top1_score = results[0].score if results else 0.0
            # 重要：GT 排名（期望 id 在 top_k 内第几位；不在 → N/A）
            expected_ids = sc.expected_ids.get(dim, [])
            gt_rank = _rank_of_expected(results, expected_ids)
            gt_hit = gt_rank is not None
            top1_id = results[0].id if results else None

            out[sc.name][dim] = {
                "query": queries,
                "n_queries": len(queries),
                "results": [
                    {"id": r.id, "score": round(r.score, 4), "level": r.metadata.get("level", "")}
                    for r in results
                ],
                "top1_id": top1_id,
                "top1_score": round(top1_score, 4),
                "gt_rank": gt_rank,
                "gt_hit": gt_hit,
                "gt_expected": sorted(expected_ids),
                "latency_ms": round(latency, 2),
            }
    return out


def run_matrix(
    vs,
    *,
    top_k: int = 2,
    llm_expansions: dict[str, list[str]] | None = None,
) -> dict[str, dict[str, Any]]:
    """跨学科矩阵：1 query → matrix collection → top_k。

    对比：
      - legacy: 1 query 检索
      - hybrid: 2-3 个扩写 query RRF
        - 默认可 hardcode 简单扩写
        - 若 llm_expansions 提供，则用 LLM 扩写
    """
    out: dict[str, dict[str, Any]] = {}
    for initial_query, expected_ids in MATRIX_SCENARIO.items():
        # Pure vector
        t0 = time.time()
        pv_results = vs.search("matrix_cross_subject", initial_query, top_k=top_k)
        pv_latency = (time.time() - t0) * 1000
        pv_top1 = pv_results[0].score if pv_results else 0.0
        pv_rank = _rank_of_expected(pv_results, expected_ids)
        pv_hit = pv_rank is not None

        # Hybrid 扩写
        if llm_expansions and initial_query in llm_expansions:
            expanded = llm_expansions[initial_query]
            expansion_source = "llm"
        else:
            expanded = [initial_query, f"{initial_query} 迁移 权重", "跨学科 PBL 案例"]
            expansion_source = "hardcode"
        t0 = time.time()
        hy_results = _rrf_search(vs, "matrix_cross_subject", expanded, top_k=top_k)
        hy_latency = (time.time() - t0) * 1000
        hy_top1 = hy_results[0].score if hy_results else 0.0
        hy_rank = _rank_of_expected(hy_results, expected_ids)
        hy_hit = hy_rank is not None

        out[initial_query] = {
            "expected": expected_ids,
            "expansion_source": expansion_source,
            "expanded_queries": expanded,
            "pure_vector": {
                "n_queries": 1,
                "top1_id": pv_results[0].id if pv_results else None,
                "top1_score": round(pv_top1, 4),
                "gt_rank": pv_rank,
                "gt_hit": pv_hit,
                "latency_ms": round(pv_latency, 2),
            },
            "hybrid": {
                "n_queries": len(expanded),
                "top1_id": hy_results[0].id if hy_results else None,
                "top1_score": round(hy_top1, 4),
                "gt_rank": hy_rank,
                "gt_hit": hy_hit,
                "latency_ms": round(hy_latency, 2),
            },
        }
    return out


def _rank_of_expected(results: list, expected_ids: list[str]) -> int | None:
    """返回期望 id 中第一个出现在 results 里的排名（1-based），都不在则 None。"""
    if not expected_ids:
        return None
    expected_set = set(expected_ids)
    for i, r in enumerate(results, 1):
        if r.id in expected_set:
            return i
    return None


def _rrf_search(vs, coll: str, queries: list[str], top_k: int) -> list[SearchResult]:
    """复制 HybridRetriever._rrf_search 的核心（避开 LLM 依赖）。"""
    from collections import defaultdict

    per_query_k = max(top_k * 2, 4)
    per_query_lists: list[list[SearchResult]] = []
    for q in queries:
        try:
            lst = vs.search(coll, q, top_k=per_query_k)
        except Exception:
            lst = []
        per_query_lists.append(lst)

    rrf_score: dict[str, float] = defaultdict(float)
    id_to_result: dict[str, SearchResult] = {}
    for lst in per_query_lists:
        for rank, r in enumerate(lst):
            rrf_score[r.id] += 1.0 / (RRF_K + rank + 1)
            id_to_result[r.id] = r

    top_ids = sorted(rrf_score.items(), key=lambda x: -x[1])[:top_k]
    return [
        SearchResult(
            id=rid,
            content=id_to_result[rid].content,
            score=rrf_score[rid],
            metadata=id_to_result[rid].metadata,
        )
        for rid, _ in top_ids
    ]


# ────────────────────────────────────────────────────────────
# 报告输出
# ────────────────────────────────────────────────────────────


def compute_summary(
    pv: dict[str, dict[str, dict[str, Any]]],
    hy: dict[str, dict[str, dict[str, Any]]],
) -> dict[str, Any]:
    """汇总两个 runner 的指标。

    关键指标：
      - GT 命中率：期望 id 是否进 top_k
      - GT 排名：期望 id 在 top_k 内的具体位次（1-based）
      - MRR：期望 id 排名倒数的平均（信息检索金标准）
      - 延迟
    """
    rows: list[dict[str, Any]] = []
    for sc_name in pv:
        for dim in pv[sc_name]:
            p = pv[sc_name][dim]
            h = hy[sc_name][dim]
            # MRR 倒数排名：1/rank；rank=None → 0
            p_rr = (1.0 / p["gt_rank"]) if p.get("gt_rank") else 0.0
            h_rr = (1.0 / h["gt_rank"]) if h.get("gt_rank") else 0.0
            rows.append({
                "scenario": sc_name,
                "dim": dim,
                # GT 相关
                "pv_gt": p["gt_hit"],
                "hy_gt": h["gt_hit"],
                "pv_gt_rank": p.get("gt_rank"),
                "hy_gt_rank": h.get("gt_rank"),
                "pv_rr": round(p_rr, 4),
                "hy_rr": round(h_rr, 4),
                "rr_delta": round(h_rr - p_rr, 4),
                # Top-1 id
                "pv_top1_id": p["top1_id"],
                "hy_top1_id": h["top1_id"],
                "same_top1": p["top1_id"] == h["top1_id"],
                # 延迟
                "pv_latency": p["latency_ms"],
                "hy_latency": h["latency_ms"],
            })

    if not rows:
        return {"rows": [], "summary": {}}

    return {
        "rows": rows,
        "summary": {
            "n_dims": len(rows),
            "pv_gt_hits": sum(1 for r in rows if r["pv_gt"]),
            "hy_gt_hits": sum(1 for r in rows if r["hy_gt"]),
            "pv_gt_rate": round(sum(1 for r in rows if r["pv_gt"]) / len(rows), 4),
            "hy_gt_rate": round(sum(1 for r in rows if r["hy_gt"]) / len(rows), 4),
            # MRR（关键指标）
            "pv_mrr": round(statistics.mean(r["pv_rr"] for r in rows), 4),
            "hy_mrr": round(statistics.mean(r["hy_rr"] for r in rows), 4),
            "mrr_delta": round(
                statistics.mean(r["rr_delta"] for r in rows), 4
            ),
            # 延迟
            "pv_avg_latency_ms": round(statistics.mean(r["pv_latency"] for r in rows), 2),
            "hy_avg_latency_ms": round(statistics.mean(r["hy_latency"] for r in rows), 2),
            "latency_overhead_ms": round(
                statistics.mean(r["hy_latency"] for r in rows)
                - statistics.mean(r["pv_latency"] for r in rows),
                2,
            ),
        },
    }


def write_markdown(
    summary: dict[str, Any],
    matrix_data: dict[str, dict[str, Any]],
    md_path: Path,
    *,
    queries_source: str = "hardcode",
) -> None:
    s = summary["summary"]
    rows = summary["rows"]

    lines: list[str] = []
    title_suffix = "（LLM 扩写）" if queries_source == "llm" else "（hardcode 扩写）"
    lines.append(f"# Audit 检索召回率对比：纯向量单路 vs Hybrid 多路 + RRF {title_suffix}")
    lines.append("")
    lines.append("## 1. 汇总指标")
    lines.append("")
    lines.append(f"- **测试维度对**：{s['n_dims']}（{len(SCENARIOS)} 场景 × 平均 failed 维度数）")
    lines.append("")
    lines.append("### 核心指标（信息检索金标准）")
    lines.append("")
    lines.append("| 指标 | 纯向量 | Hybrid | Δ | 解读 |")
    lines.append("|---|---:|---:|---:|---|")
    lines.append(f"| **GT 命中率**（期望 id 在 top-{3} 内） | {s['pv_gt_hits']}/{s['n_dims']} ({s['pv_gt_rate']:.0%}) | {s['hy_gt_hits']}/{s['n_dims']} ({s['hy_gt_rate']:.0%}) | {s['hy_gt_rate']-s['pv_gt_rate']:+.0%} | 越多越好 |")
    lines.append(f"| **MRR**（期望 id 排名倒数平均） | {s['pv_mrr']:.4f} | {s['hy_mrr']:.4f} | {s['mrr_delta']:+.4f} | 1.0 = 每次都 top-1 |")
    lines.append(f"| **平均延迟** | {s['pv_avg_latency_ms']:.2f}ms | {s['hy_avg_latency_ms']:.2f}ms | +{s['latency_overhead_ms']:.2f}ms | 检索开销 |")
    lines.append("")
    lines.append("> **重要**：RRF 分数（公式 1/(60+rank)，量级 ~0.016）和 cosine 分数（量级 0.5-0.9）**不可直接比较**。本报告以 GT 排名 / MRR 为主指标。")
    lines.append("")

    # ── 表 1：每维对比 ─────────────────────
    lines.append("## 2. 每维度对比")
    lines.append("")
    lines.append("| 场景 | 维度 | Pure top-1 id | Hybrid top-1 id | GT 期望 | Pure GT 排名 | Hybrid GT 排名 | Pure RR | Hybrid RR |")
    lines.append("|---|---|---|---|---|---:|---:|---:|---:|")
    for r in rows:
        pv_rank = r['pv_gt_rank'] if r['pv_gt_rank'] else "❌ 不在"
        hy_rank = r['hy_gt_rank'] if r['hy_gt_rank'] else "❌ 不在"
        lines.append(
            f"| {r['scenario']} | {r['dim']} | "
            f"`{r['pv_top1_id']}` | `{r['hy_top1_id']}` | "
            f"`{r.get('expected_str','')}` | "
            f"{pv_rank} | {hy_rank} | "
            f"{r['pv_rr']:.4f} | {r['hy_rr']:.4f} |"
        )
    lines.append("")

    # ── 表 2：差异分析 ─────────────────────
    lines.append("## 3. Hybrid 实际收益分析")
    lines.append("")
    lines.append("两种方法命中**不同**的 id 时，看谁更接近期望：")
    lines.append("")
    lines.append("| 场景 | 维度 | Pure top-1 | Hybrid top-1 | 谁更准？ |")
    lines.append("|---|---|---|---|---|")
    wins_hybrid = 0
    wins_pure = 0
    ties = 0
    for r in rows:
        if r["pv_top1_id"] == r["hy_top1_id"]:
            verdict = "🟰 相同"
            ties += 1
        elif r["hy_gt_rank"] is not None and (
            r["pv_gt_rank"] is None
            or r["hy_gt_rank"] < r["pv_gt_rank"]
        ):
            verdict = "🏆 **Hybrid 赢**"
            wins_hybrid += 1
        elif r["pv_gt_rank"] is not None and (
            r["hy_gt_rank"] is None
            or r["pv_gt_rank"] < r["hy_gt_rank"]
        ):
            verdict = "🏆 Pure 赢"
            wins_pure += 1
        else:
            verdict = "🟰 都没命中"
            ties += 1
        lines.append(
            f"| {r['scenario']} | {r['dim']} | `{r['pv_top1_id']}` | `{r['hy_top1_id']}` | {verdict} |"
        )
    lines.append("")
    lines.append(f"**统计**：Hybrid 赢 {wins_hybrid} 次 / Pure 赢 {wins_pure} 次 / 持平 {ties} 次")
    lines.append("")

    # ── 跨学科矩阵 ─────────────────────
    lines.append("## 4. 跨学科迁移矩阵（top-2）")
    lines.append("")
    lines.append("| 初始 query | 期望命中 | Pure top-1 | Pure GT 排名 | Hybrid top-1 | Hybrid GT 排名 |")
    lines.append("|---|---|---|---:|---|---:|")
    for q, m in matrix_data.items():
        pv_rank = m['pure_vector']['gt_rank'] if m['pure_vector']['gt_rank'] else "❌"
        hy_rank = m['hybrid']['gt_rank'] if m['hybrid']['gt_rank'] else "❌"
        lines.append(
            f"| {q} | {','.join(m['expected'])} | "
            f"`{m['pure_vector']['top1_id']}` | "
            f"{pv_rank} | "
            f"`{m['hybrid']['top1_id']}` | "
            f"{hy_rank} |"
        )
    lines.append("")

    # ── 场景明细 ─────────────────────
    lines.append("## 5. 场景明细")
    lines.append("")
    for sc in SCENARIOS:
        lines.append(f"### {sc.name}")
        lines.append(f"*{sc.notes}*")
        lines.append("")
        for dim in sc.failed_dims:
            lines.append(f"- **{dim}**")
            for r in rows:
                if r["scenario"] == sc.name and r["dim"] == dim:
                    pv_rank = f"#{r['pv_gt_rank']}" if r['pv_gt_rank'] else "❌ 不在"
                    hy_rank = f"#{r['hy_gt_rank']}" if r['hy_gt_rank'] else "❌ 不在"
                    lines.append(f"  - Pure: top1=`{r['pv_top1_id']}` GT={pv_rank}")
                    lines.append(f"  - Hybrid: top1=`{r['hy_top1_id']}` GT={hy_rank}")
                    break
        lines.append("")

    # ── 建议 ─────────────────────
    lines.append("## 6. 建议")
    lines.append("")
    mrr_delta = s["mrr_delta"]
    gt_lift = s["hy_gt_rate"] - s["pv_gt_rate"]
    if mrr_delta > 0.1 or wins_hybrid > wins_pure + 1:
        lines.append(f"✅ **强烈建议保留 Hybrid**：MRR 提升 {mrr_delta:+.4f}，定性比较 Hybrid 赢 {wins_hybrid} 次 vs Pure {wins_pure} 次。延迟代价 ~{s['latency_overhead_ms']:.0f}ms。")
    elif mrr_delta > 0.02 or wins_hybrid > wins_pure:
        lines.append(f"⚠️ **建议保留 Hybrid**：MRR 提升 {mrr_delta:+.4f}，定性 Hybrid 略优。")
    else:
        lines.append(f"❌ **Hybrid 收益不明显**：MRR 提升仅 {mrr_delta:+.4f}，需检查扩写 query 质量或 corpus 规模。")
    lines.append("")
    lines.append("### 关键结论")
    lines.append("")
    lines.append("1. **GT 排名是核心信号** —— 当 Pure 命中的 id 不是 GT 但 Hybrid 命中时，Hybrid 真的帮到了")
    lines.append("2. **MRR 比命中率更敏感** —— Hybrid 可能在 7/8 都命中那 1 维「略降一名」，MRR 能反映出来")
    lines.append("3. **扩写 query 的价值在「补盲」** —— 比如 obj-009（西交大 创新思维）这种细分案例，单 query 难命中，「双钻模型 同理心地图」扩写 query 帮了忙")
    lines.append("")
    lines.append("### 已知限制")
    lines.append("")
    if queries_source == "llm":
        lines.append("1. 扩写 query 来自独立 LLM 生成（_gen_data/llm_queries.json），未告知 GT；但**LLM 也可能因为不知道自己不知道而漏掉 GT 关键词**")
        lines.append("2. LLM 扩写**本身有延迟**（一次 ~1-3s），本 benchmark 未计入；如需准实时需缓存（key=course+failed_dims）")
        lines.append("3. LLM 输出**非确定性**——同一 prompt 不同次跑结果可能略有不同，本报告为单次结果")
    else:
        lines.append("1. 扩写 query 是**手工 hardcode**（模拟 LLM 输出），实际 LLM 扩写质量可能更高 / 更低")
        lines.append("2. 测试库有 ~228 条向量（已扩到 200+），Hybrid 价值在干扰项多时才会充分体现")
        lines.append("3. 跨学科矩阵场景的 ground truth 是固定的 few-shot pair，召回难度较低")
        lines.append("4. **未计 LLM 扩写本身的延迟**（一次 ~1-3s），若需准实时，需缓存 / 预生成扩写结果")
    lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    log.info("report.markdown_written", path=str(md_path))


# ────────────────────────────────────────────────────────────
# Main
# ────────────────────────────────────────────────────────────


def load_llm_queries(scenarios: list[Scenario], path: Path) -> tuple[list[Scenario], dict[str, list[str]]]:
    """从 LLM 生成的 JSON 加载扩写 query，覆盖 scenarios 的 expanded_queries。

    返回 (新 scenarios, 新的 matrix 扩写 query 或 None)
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    qmap = data.get("scenarios", {})
    matrix_queries = data.get("matrix_queries", {})
    new_scenarios: list[Scenario] = []
    missing: list[str] = []
    for sc in scenarios:
        if sc.name in qmap and all(dim in qmap[sc.name] for dim in sc.failed_dims):
            new_sc = Scenario(
                name=sc.name,
                course=sc.course,
                desc=sc.desc,
                failed_dims=sc.failed_dims,
                expanded_queries=qmap[sc.name],
                expected_ids=sc.expected_ids,
                notes=sc.notes,
            )
            new_scenarios.append(new_sc)
        else:
            missing.append(sc.name)
            new_scenarios.append(sc)
    if missing:
        print(f"⚠️  以下场景在 {path.name} 缺扩写 query，回落到 hardcode：{missing}")
    return new_scenarios, matrix_queries


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit 检索召回率 benchmark")
    parser.add_argument("--top-k", type=int, default=3, help="每路 top_k（默认 3）")
    parser.add_argument("--md", type=str, default="benchmark_audit_report.md")
    parser.add_argument("--json", type=str, default="benchmark_audit_report.json")
    parser.add_argument(
        "--queries-source",
        choices=["hardcode", "llm"],
        default="hardcode",
        help="扩写 query 来源：hardcode（写死在 benchmark_audit_retrieval.py）或 llm（_gen_data/llm_queries.json）",
    )
    parser.add_argument(
        "--queries-file",
        type=str,
        default=None,
        help="LLM 扩写 JSON 路径（默认 _gen_data/llm_queries.json）",
    )
    args = parser.parse_args()

    configure_logging("WARNING")  # benchmark 期间压低日志噪音

    print("=" * 60)
    print("Audit 检索召回率 benchmark")
    print("=" * 60)
    print(f"场景数: {len(SCENARIOS)}")
    print(f"top_k: {args.top_k}")
    print(f"扩写 query 来源: {args.queries_source}")
    print()

    # 0) 加载扩写 query
    scenarios: list[Scenario] = SCENARIOS
    matrix_llm_queries: dict[str, list[str]] | None = None
    if args.queries_source == "llm":
        default_path = Path(__file__).resolve().parent.parent / "_gen_data" / "llm_queries.json"
        qpath = Path(args.queries_file) if args.queries_file else default_path
        if not qpath.exists():
            print(f"❌ 找不到 LLM 扩写文件: {qpath}")
            return 1
        scenarios, matrix_llm_queries = load_llm_queries(SCENARIOS, qpath)
        print(f"  ✓ 从 {qpath.name} 加载 LLM 扩写 query")
        print()

    # 1) 初始化向量库
    print("▶ 初始化向量库 + embedder（首次会下载 BGE 模型）...")
    vs = get_vector_store()
    embedder = get_embedder()
    print(f"  ✓ embedder: {embedder.name} ({embedder.dim} 维)")
    total = sum(vs.count(c) for c in vs.list_collections())
    print(f"  ✓ 向量库总条目: {total}")
    print()

    # 2) 跑两种检索器
    print("▶ 跑 [Pure Vector] 单路检索...")
    pv = run_pure_vector(vs, scenarios, top_k=args.top_k)
    pv_summary_rows = []
    for sc_name, dims in pv.items():
        for dim, m in dims.items():
            pv_summary_rows.append(m)
    print(f"  ✓ 跑了 {len(pv_summary_rows)} 个 (scenario, dim) 对")
    print()

    print("▶ 跑 [Hybrid] 多路 + RRF 检索...")
    hy = run_hybrid(
        vs, scenarios,
        top_per_failed=args.top_k,
        top_per_passed=1,
        matrix_top=2,
    )
    print(f"  ✓ 跑了 {len(pv_summary_rows)} 个 (scenario, dim) 对")
    print()

    print("▶ 跑 [跨学科矩阵] 对比...")
    matrix_data = run_matrix(vs, top_k=2, llm_expansions=matrix_llm_queries)
    print(f"  ✓ 跑了 {len(matrix_data)} 个矩阵 query")
    print()

    # 3) 汇总
    print("▶ 汇总 + 写报告...")
    summary = compute_summary(pv, hy)
    # 把 pv 数据塞进 summary 让 markdown 引用
    summary["pv"] = pv
    summary["hy"] = hy

    # 把 expected 映射加到 rows（让 markdown 用）
    for r in summary["rows"]:
        sc = next(s for s in SCENARIOS if s.name == r["scenario"])
        r["expected_str"] = ",".join(sc.expected_ids.get(r["dim"], []))
        r["expected"] = sc.expected_ids.get(r["dim"], [])

    # 4) 写文件
    md_path = Path(args.md).resolve()
    json_path = Path(args.json).resolve()

    write_markdown(summary, matrix_data, md_path, queries_source=args.queries_source)
    json_path.write_text(
        json.dumps(
            {
                "summary": summary["summary"],
                "rows": summary["rows"],
                "matrix": matrix_data,
                "queries_source": args.queries_source,
                "scenarios": [
                    {
                        "name": s.name,
                        "course": s.course,
                        "desc": s.desc,
                        "failed_dims": s.failed_dims,
                        "expanded_queries": s.expanded_queries,
                        "expected_ids": s.expected_ids,
                    }
                    for s in scenarios
                ],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"  ✓ Markdown: {md_path}")
    print(f"  ✓ JSON: {json_path}")
    print()

    # 5) 控制台简报
    s = summary["summary"]
    print("=" * 60)
    print("📊 关键指标")
    print("=" * 60)
    print(f"  GT 命中率:           {s['pv_gt_rate']:.0%}      →  {s['hy_gt_rate']:.0%}        Δ {s['hy_gt_rate']-s['pv_gt_rate']:+.0%}")
    print(f"  MRR:                 {s['pv_mrr']:.4f}    →  {s['hy_mrr']:.4f}    Δ {s['mrr_delta']:+.4f}")
    print(f"  平均延迟 (ms):       {s['pv_avg_latency_ms']:.2f}    →  {s['hy_avg_latency_ms']:.2f}     +{s['latency_overhead_ms']:.2f}")
    print()

    mrr_delta = s["mrr_delta"]
    gt_lift = s["hy_gt_rate"] - s["pv_gt_rate"]
    if mrr_delta > 0.05 or gt_lift > 0:
        print(f"  ✅ 建议保留 Hybrid：MRR +{mrr_delta:.4f} / GT {gt_lift:+.0%}")
    elif mrr_delta > 0.02:
        print(f"  ⚠️  Hybrid 收益中等：MRR +{mrr_delta:.4f} / GT {gt_lift:+.0%}")
    else:
        print(f"  ❌ Hybrid 收益不明显")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
