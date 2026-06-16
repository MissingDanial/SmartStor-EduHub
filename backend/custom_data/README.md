# custom_data 目录

放**用户自定义**的评估条目。每条一个 JSON 文件，运行 `reindex_incremental.py` 后会被向量化进 Chroma。

## 文件命名规范

| 维度 | 命名 | 示例 |
|---|---|---|
| 教学目标 | `obj-*.json` | `obj-custom-001.json` |
| 教学内容 | `con-*.json` | `con-custom-001.json` |
| 教学模型 | `mod-*.json` | `mod-custom-001.json` |
| 教学方法 | `met-*.json` | `met-custom-001.json` |
| 教学组织 | `org-*.json` | `org-custom-001.json` |
| 教学评价 | `asm-*.json` | `asm-custom-001.json` |
| 跨学科矩阵 | `mat-*.json` | `mat-custom-001.json` |

> ⚠️ **id 字段值** 必须与文件名一致（去 `.json` 后缀），否则会报"id 不匹配"错误。

## JSON 字段

```json
{
  "id": "obj-custom-001",
  "content": "你希望被嵌入的中文文本（rubric / 案例 / 反例 / 改进建议，任意长度）",
  "metadata": {
    "dim": "教学目标",
    "doc_type": "rubric | example | case | counter_example | improvement",
    "level": "A | B | C | D",
    "subject": "电子（可选）",
    "model": "BOPPPS（可选）",
    "bloom": "应用（可选）",
    "source": "2024 教创赛案例（可选）"
  }
}
```

### 字段约束
- `id`、`content` 必填
- `metadata` 可选（但建议填，否则 filter 不灵）
- `metadata` 的 value 必须是 str/int/float/bool（Chroma 限制）

## 用法

```bash
# 1) 把你的 json 放进 custom_data/ 目录
cp my-awesome-case.json custom_data/obj-custom-001.json

# 2) 增量 reindex（只新增 / 删除 / 更新变化的）
python scripts/reindex_incremental.py

# 3) 预览 diff 不写盘
python scripts/reindex_incremental.py --dry-run

# 4) 只 reindex 某个维度
python scripts/reindex_incremental.py --collection dim_teaching_objective

# 5) 清空某个 collection 后重建
python scripts/reindex_incremental.py --collection dim_teaching_objective --reset
```

## 添加案例的最佳实践

1. **具体 > 抽象**："华南理工《电路原理》'能运用戴维南定理分析含源二端网络；能搭建仿真电路验证'（对标毕业指标点 1.2/2.3/3.1）" 比 "A 级三维目标" 命中率高
2. **包含学科关键词**：把"电路原理"、"戴维南"、"PN 结"等具体名词写进 content，BGE 会按这些做 embedding
3. **注明来源 + 等级**：在 metadata 标 level/source，filter 场景能直接用
4. **跨学科案例写两条**：同一案例在"教学组织"和"教学方法"两维度各放一条，分别检索

## 不修改内置数据

`src/cdes/knowledge/seed_corpus.py` 里的 68 条是项目内置基线，**不直接编辑**。如需修改内置数据：
1. 在 custom_data/ 里新建一条同 id 的（hash 不一致会被 update）
2. 或者把 `seed_corpus.py` 的 68 条当"模板"覆盖，reindex 用 `--reset`
