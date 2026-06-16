"""reindex_incremental 单测：id diff 逻辑 + content hash 检测。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.reindex_incremental import (
    PREFIX_TO_COLLECTION,
    _content_hash,
    compute_diff,
    load_custom_data,
)


# ── _content_hash ─────────────────────────────────────
def test_content_hash_changes_on_content_edit():
    a = {"id": "x", "content": "hello", "metadata": {}}
    b = {"id": "x", "content": "hello world", "metadata": {}}
    assert _content_hash(a) != _content_hash(b)


def test_content_hash_changes_on_metadata_edit():
    a = {"id": "x", "content": "hello", "metadata": {"level": "A"}}
    b = {"id": "x", "content": "hello", "metadata": {"level": "B"}}
    assert _content_hash(a) != _content_hash(b)


def test_content_hash_stable_for_same_input():
    a = {"id": "x", "content": "hello", "metadata": {"level": "A", "k": "v"}}
    b = {"id": "x", "content": "hello", "metadata": {"k": "v", "level": "A"}}  # 不同顺序
    # metadata 排序后应一致
    assert _content_hash(a) == _content_hash(b)


# ── compute_diff ─────────────────────────────────────
def test_diff_add_new():
    exp = [{"id": "a", "content": "x", "metadata": {}}]
    exi: list[dict] = []
    to_add, to_remove, to_update = compute_diff(exp, exi)
    assert len(to_add) == 1
    assert to_remove == []
    assert to_update == []


def test_diff_remove_old():
    exp: list[dict] = []
    exi = [{"id": "a", "content": "x", "metadata": {}}]
    to_add, to_remove, to_update = compute_diff(exp, exi)
    assert to_add == []
    assert to_remove == ["a"]
    assert to_update == []


def test_diff_unchanged():
    item = {"id": "a", "content": "x", "metadata": {"k": "v"}}
    to_add, to_remove, to_update = compute_diff([item], [item])
    assert to_add == []
    assert to_remove == []
    assert to_update == []


def test_diff_update_on_content_change():
    a = {"id": "a", "content": "old", "metadata": {}}
    b = {"id": "a", "content": "new", "metadata": {}}
    to_add, to_remove, to_update = compute_diff([b], [a])
    assert to_add == []
    assert to_remove == []
    assert len(to_update) == 1
    assert to_update[0]["id"] == "a"
    assert to_update[0]["content"] == "new"


def test_diff_mixed():
    exp = [
        {"id": "kept", "content": "same", "metadata": {}},
        {"id": "new", "content": "fresh", "metadata": {}},
        {"id": "changed", "content": "v2", "metadata": {}},
    ]
    exi = [
        {"id": "kept", "content": "same", "metadata": {}},
        {"id": "old", "content": "going", "metadata": {}},
        {"id": "changed", "content": "v1", "metadata": {}},
    ]
    to_add, to_remove, to_update = compute_diff(exp, exi)
    assert sorted(x["id"] for x in to_add) == ["new"]
    assert to_remove == ["old"]
    assert sorted(x["id"] for x in to_update) == ["changed"]


# ── load_custom_data ────────────────────────────────
def test_load_custom_data_routes_by_prefix(tmp_path: Path, monkeypatch):
    """根据文件名前缀路由到正确 collection。"""
    (tmp_path / "obj-001.json").write_text(
        json.dumps({"id": "obj-001", "content": "hi", "metadata": {"dim": "教学目标"}}),
        encoding="utf-8",
    )
    (tmp_path / "mat-002.json").write_text(
        json.dumps({"id": "mat-002", "content": "hi", "metadata": {"dim": "matrix"}}),
        encoding="utf-8",
    )
    # 错误前缀应被跳过
    (tmp_path / "xxx-001.json").write_text(
        json.dumps({"id": "xxx-001", "content": "hi"}), encoding="utf-8"
    )

    # monkey-patch 路径
    import scripts.reindex_incremental as mod
    monkeypatch.setattr(mod, "CUSTOM_DATA_DIR", tmp_path)

    out = mod.load_custom_data()
    assert len(out["dim_teaching_objective"]) == 1
    assert out["dim_teaching_objective"][0]["id"] == "obj-001"
    assert len(out["matrix_cross_subject"]) == 1
    assert len(out["dim_teaching_content"]) == 0


def test_load_custom_data_skips_invalid(tmp_path: Path, monkeypatch):
    import scripts.reindex_incremental as mod
    monkeypatch.setattr(mod, "CUSTOM_DATA_DIR", tmp_path)

    # 1) id 与文件名不一致
    (tmp_path / "obj-001.json").write_text(
        json.dumps({"id": "obj-999", "content": "hi"}), encoding="utf-8"
    )
    # 2) 缺 id
    (tmp_path / "obj-002.json").write_text(
        json.dumps({"content": "hi"}), encoding="utf-8"
    )
    # 3) 缺 content
    (tmp_path / "obj-003.json").write_text(
        json.dumps({"id": "obj-003"}), encoding="utf-8"
    )
    # 4) 非法 JSON
    (tmp_path / "obj-004.json").write_text("not json", encoding="utf-8")
    # 5) 合法
    (tmp_path / "obj-005.json").write_text(
        json.dumps({"id": "obj-005", "content": "good"}), encoding="utf-8"
    )

    out = mod.load_custom_data()
    # 只有合法 1 条
    assert len(out["dim_teaching_objective"]) == 1
    assert out["dim_teaching_objective"][0]["id"] == "obj-005"


def test_load_custom_data_missing_dir(monkeypatch):
    """目录不存在应返回空，不报错。"""
    import scripts.reindex_incremental as mod
    monkeypatch.setattr(mod, "CUSTOM_DATA_DIR", Path("/nonexistent/path"))
    out = mod.load_custom_data()
    assert all(v == [] for v in out.values())


# ── PREFIX_TO_COLLECTION 完整性 ──────────────────────
def test_prefix_to_collection_covers_all_7():
    assert set(PREFIX_TO_COLLECTION.values()) == {
        "dim_teaching_objective",
        "dim_teaching_content",
        "dim_teaching_model",
        "dim_teaching_method",
        "dim_teaching_organization",
        "dim_teaching_assessment",
        "matrix_cross_subject",
    }
