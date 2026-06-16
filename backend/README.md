# CDES-Agent Backend

> 课程设计专家系统智能体 — FastAPI 后端
> 重构自 `../app.py`（Flask 单文件），现为分层架构 + LangGraph 工作流 + 真实 LLM Provider。

## 技术栈

- **Python 3.11+** / **FastAPI 0.115+** / **uvicorn**
- **Pydantic v2** 强校验 + 自动 OpenAPI
- **SQLAlchemy 2.0** 同步 ORM + **SQLite**（WAL 模式，可迁 Postgres）
- **LangChain + LangGraph** 教案生成自审循环工作流
- **Anthropic Claude**（默认）/ **OpenAI** / **Ollama** / **Mock**（4 种 LLM Provider）
- **structlog** 结构化 JSON 日志 + **Prometheus** 指标
- **pytest** 单测/集成/E2E 三层覆盖

## 目录结构

```
backend/
├── src/cdes/
│   ├── core/        # 配置、错误、中间件、日志、CORS、lifespan（无业务依赖）
│   ├── db/          # SQLAlchemy session / Base
│   ├── models/      # 4 张 ORM（lessons / diagnoses / review_tickets / chat_messages）
│   ├── schemas/     # Pydantic v2 DTO（请求/响应）
│   ├── repositories/# 数据访问层
│   ├── services/    # 业务逻辑层
│   ├── rag/         # RAG + LangGraph（state / nodes / graph / prompts）+ LLM Provider
│   ├── parsers/     # 文件解析（txt / docx / pdf）
│   ├── routers/     # HTTP 路由（薄层）
│   └── observability/ # Prometheus 指标
├── tests/           # unit / integration / e2e
├── scripts/         # run_dev / seed_kb
├── pyproject.toml   # 依赖 + ruff/mypy/pytest 配置
└── .env.example     # 环境变量样例
```

## 快速开始

### 1. 安装依赖

```bash
cd backend
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
# 开发模式（pytest / ruff / mypy）：
pip install -r requirements-dev.txt
```

### 2. 配置环境

```bash
cp .env.example .env
# 编辑 .env，至少设置：
#   CDES_LLM_PROVIDER=mock         （先用 mock 不消耗 token）
#   CDES_ANTHROPIC_API_KEY=sk-ant-... （切到 anthropic 时必填）
```

### 3. 启动

```bash
# Linux/macOS:
bash scripts/run_dev.sh

# Windows (PowerShell):
python -m uvicorn cdes.main:app --reload --port 5000

# 或直接：
python -m uvicorn cdes.main:app --host 127.0.0.1 --port 5000
```

启动后访问：

- **前端 SPA**: <http://127.0.0.1:5000/>
- **Swagger UI**: <http://127.0.0.1:5000/docs>
- **ReDoc**: <http://127.0.0.1:5000/redoc>
- **OpenAPI JSON**: <http://127.0.0.1:5000/openapi.json>
- **健康检查**: <http://127.0.0.1:5000/health>
- **Prometheus 指标**: <http://127.0.0.1:5000/metrics>

## 接口契约（与前端 `../index.html` 完全兼容）

所有 6 个旧路径保留作主路径；同时挂 `/api/v1/*` 别名供后续版本化。

| 方法 | 主路径 / v1 别名 | 说明 |
|---|---|---|
| POST | `/api/lesson/generate`<br>`/api/v1/lesson/generate` | 生成教案（LangGraph 5 节点工作流） |
| POST | `/api/diagnose/six-dim`<br>`/api/v1/diagnose/six-dim` | 六维诊断 |
| POST | `/api/chat/socratic`<br>`/api/v1/chat/socratic` | 苏格拉底式引导对话 |
| POST | `/api/manual-review/request`<br>`/api/v1/manual-review/request` | 提交人工复核工单 |
| POST | `/api/upload/parse`<br>`/api/v1/upload/parse` | 文件上传解析（txt/docx/pdf） |
| POST | `/api/export/lesson`<br>`/api/v1/export/lesson` | 教案导出 docx |
| GET  | `/health` | 健康检查（DB + LLM provider） |
| GET  | `/metrics` | Prometheus 文本 |
| GET  | `/docs` | Swagger UI |
| GET  | `/version` | 版本号 |

## LLM Provider 切换

修改 `backend/.env`：

```bash
# Mock（默认，零消耗）
CDES_LLM_PROVIDER=mock

# Anthropic Claude
CDES_LLM_PROVIDER=anthropic
CDES_ANTHROPIC_API_KEY=sk-ant-...
CDES_ANTHROPIC_MODEL=claude-sonnet-4-6
CDES_ANTHROPIC_AUDIT_MODEL=claude-haiku-4-5-20251001   # 审计节点用便宜的 Haiku

# OpenAI
CDES_LLM_PROVIDER=openai
CDES_OPENAI_API_KEY=sk-...
CDES_OPENAI_MODEL=gpt-4o

# Ollama（本地）
CDES_LLM_PROVIDER=ollama
CDES_OLLAMA_BASE_URL=http://127.0.0.1:11434
CDES_OLLAMA_MODEL=llama3
```

## 测试

```bash
cd backend
pytest                                          # 全跑
pytest tests/unit -v                            # 单元
pytest tests/integration -v                     # 集成
pytest --cov=cdes --cov-report=term-missing     # 覆盖率
pytest --cov-fail-under=85                      # 严格门槛（CI 用）
```

## 工具链

```bash
# 代码风格 + lint
ruff check src tests
ruff format src tests

# 静态类型
mypy src

# 一次跑齐（CI 风格）
ruff check src tests && mypy src && pytest --cov-fail-under=85
```

## 与旧 `app.py` 关系

- `../app.py`（Flask 单文件）保留作 legacy 参考，已 deprecated。
- 新接口、字段、错误响应、状态码均与原行为完全一致。
- 原路径 `/api/lesson/generate` 等 6 个接口**逐字保留**，前端 `../index.html` 零修改即可运行。
- 数据库：从内存 dict 迁到 SQLite 持久化（`backend/app.db`）。
- LLM：从 hardcoded mock 升级为可插拔 Provider 协议 + LangGraph 显式状态机。

## Agent 三模块工作流

CDES-Agent 后端包含三个相对独立的 Agent 能力模块。它们可以单独调用，也可以通过 `lessonId`、`diagnosisId`、`reviewTicketId` 形成产品闭环。

```mermaid
flowchart TD
    Client[前端/教师工作台] --> LessonAPI[/教案生成 API/]
    Client --> DiagnosisAPI[/教案评估 API/]
    Client --> ChatAPI[/苏格拉底引导 API/]

    subgraph Lesson[模块一：教案生成]
        LessonAPI --> L1[GenerateLessonReq]
        L1 --> L2[HybridRetriever 检索知识库/获奖案例]
        L2 --> L3[LangGraph draft_lesson]
        L3 --> L4[LLM DraftLLMResult]
        L4 --> L5[html + structured modules]
        L5 --> L6[self_audit / revise 循环]
        L6 --> L7[LessonService 水合 evidence/rationale/risk]
        L7 --> L8[GenerateLessonResp: lessonId + modules + auditCycles]
    end

    subgraph Diagnosis[模块二：教案评估]
        DiagnosisAPI --> D1[SixDimReq: docContent/diagnosisId]
        D1 --> D2[Retriever 获取六维标准/案例证据]
        D2 --> D3[LLM SixDimResp]
        D3 --> D4[dimensions + evidenceRefs + suggestions]
        D4 --> D5[DiagnosisRepository 持久化]
        D5 --> D6[返回 diagnosisId]
    end

    subgraph Chat[模块三：苏格拉底引导]
        ChatAPI --> C1[SocraticReq: message/context]
        C1 --> C2[绑定 lessonId/diagnosisId/reviewTicketId]
        C2 --> C3[模板/检索辅助生成追问]
        C3 --> C4[ChatMessageRepository 记录会话]
        C4 --> C5[SocraticResp: sessionId + reply + boundIds]
    end

    L8 -.教案文本可评估.-> D1
    L8 -.lessonId 作为对话上下文.-> C2
    D6 -.diagnosisId 作为对话上下文.-> C2
    C5 -.追问结果促进修订.-> L1

    style LessonAPI fill:#bbdefb,color:#0d47a1
    style DiagnosisAPI fill:#c8e6c9,color:#1a5e20
    style ChatAPI fill:#fff3e0,color:#e65100
    style C2 fill:#f3e5f5,color:#7b1fa2
```

关键设计：

- `DraftLLMResult` 原生输出 `html + design_rationale + modules`，后端优先使用结构化模块。
- `LessonService` 会为模块补齐证据、风险提示、审核建议；HTML 解析仅作兜底。
- `DiagnosisService` 走真实 LLM 六维诊断，并返回 evidenceRefs / suggestions / benchmarkCase / riskTips。
- `ChatService` 支持绑定 lessonId / diagnosisId / reviewTicketId，方便形成“生成/诊断 → 追问共创 → 复核”的闭环。
- Anthropic provider 对非 JSON、Markdown/HTML 漂移、schema 缺字段增加 JSON 修复重试。

## LangGraph 工作流（5 节点）

```
retrieve_context → draft_lesson → self_audit
                                       │
                       (failed_dims ∅?)│─yes─→ finalize → END
                                       │no
                                       ↓
                                     revise ──→ self_audit (循环)
```

- 最多 `CDES_MAX_AUDIT_CYCLES`（默认 3）轮自审。
- 条件边 `route_after_audit`：`failed` 为空 或 达到 max_cycles 时跳 finalize。
- 每个节点的 prompt 在 `src/cdes/rag/prompts.py` 集中维护。

## 错误响应

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "request_id": "abc123def456",
    "details": {"errors": [...]}
  }
}
```

错误码：`VALIDATION_ERROR` / `NOT_FOUND` / `PARSE_FAILED` / `LLM_ERROR` / `UPLOAD_TOO_LARGE` / `UNSUPPORTED_FORMAT` / `INTERNAL`

## 风险与缓解

| 风险 | 缓解 |
|---|---|
| LangGraph 异步与 FastAPI 路由循环冲突 | 路由 `def` 同步；node 全同步；`graph.invoke()` 同步跑 |
| SQLite 并发写锁 | uvicorn 强制 `--workers 1`；启用 WAL |
| 真实 LLM 失败/超时/限流 | tenacity retry；`AppError(LLM_ERROR)` 转 502 |
| LLM 输出非结构化 | Anthropic 用 `tool_use`、OpenAI 用 `json_object` 强制 schema |
| CORS 在生产要收紧 | `CDES_CORS_ALLOW_ORIGINS` 改白名单 |

## License

内部项目。
