# CDES-Agent · 课程设计专家系统智能体

> 面向高校教师的课程设计专家系统智能体。
> 前端在 `index.html`（vanilla HTML + JS，无构建），后端在 `backend/`（FastAPI + LangGraph + RAG + LLM Provider）。

## 项目状态

- `index.html`：前端 SPA，调用后端兼容接口。
- `backend/`：正式后端，包含 API、数据库、RAG、LangGraph、LLM Provider、测试与脚本。
- `app.py`：旧 Flask 单文件版本，已 deprecated，仅作 legacy 参考。

## 快速开始

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # 编辑后填入 API key，或保持 mock provider
python -m uvicorn cdes.main:app --reload --port 5000
```

打开 <http://127.0.0.1:5000/> 使用前端，访问 <http://127.0.0.1:5000/docs> 查看接口文档。

## 目录梳理

```text
.
├── index.html                 # 前端 SPA
├── app.py                     # 旧 Flask 版本，deprecated
├── README.md                  # 项目总览
├── .gitignore                 # 根级 GitHub 忽略规则
├── .github/workflows/ci.yml   # CI 配置
├── backend/                   # FastAPI 后端
│   ├── README.md              # 后端运行、架构、测试文档
│   ├── pyproject.toml         # Python 工程与工具配置
│   ├── requirements*.txt      # 运行/开发依赖
│   ├── .env.example           # 环境变量样例，可提交
│   ├── src/cdes/              # 后端源码
│   ├── tests/                 # unit / integration / e2e 测试
│   ├── scripts/               # 启动、知识库、向量库脚本
│   ├── custom_data/           # 可提交的自定义知识数据
│   ├── _uploads/              # 本地上传目录，仅保留 .gitkeep
│   ├── chroma_data/           # 本地向量库，忽略
│   ├── _chroma_data/          # 本地向量库，忽略
│   ├── _model_cache/          # 本地模型缓存，忽略
│   └── app.db*                # SQLite 运行数据，忽略
└── _prd_extracted.txt         # PRD 提取文本，本地材料，忽略
```

## Agent 三模块流程

CDES-Agent 不是单一线性 Agent，而是由三个可独立调用、可通过业务 ID 串联的模块组成。

```mermaid
flowchart TD
    U[教师/前端工作台] --> G0[教案生成模块]
    U --> E0[教案评估模块]
    U --> S0[苏格拉底引导模块]

    subgraph G[模块一：教案生成]
        G0 --> G1[课程信息/教学大纲/上传材料]
        G1 --> G2[Hybrid Retriever 检索案例与知识库]
        G2 --> G3[LangGraph draft_lesson]
        G3 --> G4[LLM 输出 html + structured modules]
        G4 --> G5[self_audit / revise 自审循环]
        G5 --> G6[LessonService 水合证据/理由/风险]
        G6 --> G7[返回 lessonId + modules + auditCycles]
    end

    subgraph E[模块二：教案评估]
        E0 --> E1[教案文本/lessonId]
        E1 --> E2[检索六维评价标准与案例]
        E2 --> E3[LLM 六维诊断]
        E3 --> E4[输出 evidenceRefs / suggestions / benchmarkCase / riskTips]
        E4 --> E5[返回 diagnosisId + dimensions]
    end

    subgraph S[模块三：苏格拉底引导]
        S0 --> S1[教师问题 + context]
        S1 --> S2[可绑定 lessonId / diagnosisId / reviewTicketId]
        S2 --> S3[生成追问、反思提示与案例引用]
        S3 --> S4[返回 sessionId + reply + boundIds]
    end

    G7 -.可作为输入.-> E1
    G7 -.绑定上下文.-> S2
    E5 -.绑定上下文.-> S2
    S4 -.促进修订.-> G1

    style G0 fill:#bbdefb,color:#0d47a1
    style E0 fill:#c8e6c9,color:#1a5e20
    style S0 fill:#fff3e0,color:#e65100
    style S2 fill:#f3e5f5,color:#7b1fa2
```

## 核心接口

后端同时保留旧路径和 `/api/v1/*` 别名。

| 功能 | 主路径 | v1 别名 |
|---|---|---|
| 生成教案 | `/api/lesson/generate` | `/api/v1/lesson/generate` |
| 六维诊断 | `/api/diagnose/six-dim` | `/api/v1/diagnose/six-dim` |
| 苏格拉底对话 | `/api/chat/socratic` | `/api/v1/chat/socratic` |
| 人工复核 | `/api/manual-review/request` | `/api/v1/manual-review/request` |
| 文件上传解析 | `/api/upload/parse` | `/api/v1/upload/parse` |
| 教案导出 | `/api/export/lesson` | `/api/v1/export/lesson` |

## GitHub 上传建议

建议提交：源码、测试、README、`.env.example`、CI、必要的知识库 JSON。

不要提交：`.env`、API key、SQLite 数据库、向量库、模型缓存、上传文件、测试缓存、benchmark 临时报告、PRD 原始文档和提取文本。

## 更多文档

- 后端开发/运行/测试/部署：[backend/README.md](backend/README.md)
- 接口契约：启动服务后访问 `/docs`

## License

内部项目。
