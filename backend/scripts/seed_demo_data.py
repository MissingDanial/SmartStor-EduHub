"""灌入贴近教学真实场景的演示数据 — 5 模块 × 5 条。

模块：lessons / diagnoses / review_tickets / chat_messages / kb_items

特点：
- 跨表关联：diagnosis ↔ review_ticket；lesson ↔ review_ticket
- 真实教学场景：创新思维训练、马工程、思政融合、PBL、对分课堂、BOPPPS
- 真实 ID 格式：LES- / DIA- / REV- / KB-（公共 ID 不用这里生成，由 repo 自动）
- 时间错开：created_at 倒推 0-30 天，便于看时序
- 幂等：以 unique public_id 标识，重跑同名会跳过

用法：
    python scripts/seed_demo_data.py           # 灌入
    python scripts/seed_demo_data.py --reset   # 清空业务表再灌入（保留 KB 种子）
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

# 让脚本能找到 src/cdes
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cdes.core.logging import configure_logging, get_logger  # noqa: E402
from cdes.db.session import session_scope  # noqa: E402
from cdes.models.chat_message import ChatMessage  # noqa: E402
from cdes.models.diagnosis import Diagnosis  # noqa: E402
from cdes.models.lesson import Lesson  # noqa: E402
from cdes.models.review_ticket import ReviewTicket  # noqa: E402
from cdes.rag.knowledge_base import seed_default_knowledge_base  # noqa: E402
from cdes.repositories.chat_message_repo import ChatMessageRepository  # noqa: E402
from cdes.repositories.diagnosis_repo import DiagnosisRepository  # noqa: E402
from cdes.repositories.lesson_repo import LessonRepository  # noqa: E402
from cdes.repositories.review_ticket_repo import ReviewTicketRepository  # noqa: E402

log = get_logger("seed.demo")


# ────────────────────────────────────────────────────────────────
# 1) Lessons — 5 条真实课程的教案
# ────────────────────────────────────────────────────────────────
LESSONS: list[dict] = [
    {
        "course_name": "创新思维训练",
        "hours": "32",
        "desc": "面向大三工科学生的 PBL 项目式课程",
        "syllabus_text": "第一周 设计思维导论\n第二周 用户访谈与同理心地图\n第三周 原型构建\n第四周 可用性测试与迭代",
        "design_rationale": "采用 BOPPPS+PBL 混合模型，导入段用悖论案例激发认知冲突，参与段以 4-6 人小组为单位执行 PBL 项目。",
        "html": (
            "<div class='lesson-plan'>"
            "<h1>创新思维训练 · 第 1 讲 设计思维导论</h1>"
            "<h2>📌 教学目标</h2><ul><li>理解双钻模型 4 阶段（发现/定义/发展/交付）</li>"
            "<li>能用同理心地图描述一个真实用户场景</li></ul>"
            "<h2>⏱ 教学过程</h2><ol>"
            "<li><b>导入(15min)</b>：播放 iPod 早期用户访谈视频片段 → 提问：他们怎么发现 MP3 播放器需求？</li>"
            "<li><b>新知讲授(45min)</b>：双钻模型 + 同理心地图工作模板</li>"
            "<li><b>合作探究(60min)</b>：4-6 人小组对校园里'占座难'问题做同理心地图</li>"
            "<li><b>成果展示(30min)</b>：每组 3 分钟汇报 + 同伴反馈</li></ol>"
            "<h2>📊 评价</h2><p>形成性：观察 + 现场打分；总结性：下周提交完整项目计划书</p>"
            "</div>"
        ),
        "case_refs": [
            {"name": "西交大《创新思维训练》", "award": "教创赛国二(2022)", "points": ["悖论导入", "BOPPPS桥接"]},
            {"name": "清华《创新管理》", "award": "省一(2022)", "points": ["PBL完整框架", "跨学科迁移"]},
        ],
        "audit_cycles": [
            {"cycle": 1, "passed": ["教学目标", "教学方法"], "failed": ["教学组织", "教学评价"],
             "suggestion": "评价量规需更具体，权重细化。", "overall_pass": False},
            {"cycle": 2, "passed": ["教学目标", "教学方法", "教学组织", "教学评价"],
             "failed": [], "suggestion": "整体通过。", "overall_pass": True},
        ],
        "rag_options": {"enhanced": True, "crossSubjectWeights": {"设计→管理": 0.9}},
    },
    {
        "course_name": "数据结构与算法",
        "hours": "48",
        "desc": "计算机专业核心课，覆盖线性表/树/图/排序/查找",
        "syllabus_text": "数组与链表 → 栈与队列 → 树与二叉树 → 图 → 排序 → 查找",
        "design_rationale": "采用 BOPPPS 桥接 + 对分课堂，前置测评定位学情差异。",
        "html": (
            "<div><h1>数据结构 · 第 3 讲 二叉树遍历</h1>"
            "<h2>教学目标</h2><ul><li>能口述前/中/后序遍历的递归过程</li>"
            "<li>能用栈模拟非递归中序遍历</li></ul>"
            "<h2>过程</h2><ol>"
            "<li>Pre(10min)：上节课链表反转抽查 3 人</li>"
            "<li>讲授(40min)：手写 3 种遍历，递归调用栈可视化</li>"
            "<li>对分讨论(40min)：小组用 LeetCode 94 题做内化吸收</li>"
            "<li>小结(10min)：思维导图 + 课后 OJ 作业</li></ol></div>"
        ),
        "case_refs": [
            {"name": "华南理工《电路原理》", "award": "国一(2021)", "points": ["三维目标对应", "学情诊断前置"]},
        ],
        "audit_cycles": [
            {"cycle": 1, "passed": ["教学目标", "教学内容", "教学模型", "教学组织", "教学评价"],
             "failed": ["教学方法"], "suggestion": "互动频率偏低，建议加同伴教学环节。", "overall_pass": False},
            {"cycle": 2, "passed": ["教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价"],
             "failed": [], "suggestion": "通过。", "overall_pass": True},
        ],
        "rag_options": {"enhanced": True, "crossSubjectWeights": {"数学→计算机": 0.95}},
    },
    {
        "course_name": "马克思主义基本原理",
        "hours": "48",
        "desc": "思政课核心，理论联系现实",
        "syllabus_text": "马克思主义哲学 → 政治经济学 → 科学社会主义",
        "design_rationale": "案例教学法 + 小组辩论，以社会热点切入理论。",
        "html": (
            "<div><h1>马原 · 第 5 讲 矛盾的普遍性与特殊性</h1>"
            "<h2>教学目标</h2><ul><li>掌握矛盾分析法</li><li>能运用'两点论与重点论统一'分析一个现实案例</li></ul>"
            "<h2>过程</h2><ol><li>案例导入(20min)：'华为芯片断供'视频</li>"
            "<li>讲授(40min)：矛盾普遍性/特殊性原理</li>"
            "<li>辩论(50min)：'国产替代是否要全面'正反方 6v6</li>"
            "<li>总结(20min)：思维导图 + 思政元素自然渗透</li></ol></div>"
        ),
        "case_refs": [
            {"name": "复旦《思政+专业融合》", "award": "省特(2023)", "points": ["学科史叙事融入", "思政元素自然渗透"]},
        ],
        "audit_cycles": [
            {"cycle": 1, "passed": ["教学目标", "教学内容", "教学组织"], "failed": ["教学方法", "教学评价"],
             "suggestion": "辩论环节需明确评判标准。", "overall_pass": False},
            {"cycle": 2, "passed": ["教学目标", "教学内容", "教学组织", "教学方法", "教学评价"],
             "failed": [], "suggestion": "通过。", "overall_pass": True},
        ],
        "rag_options": {"enhanced": True, "crossSubjectWeights": {"历史→政治学": 0.9}},
    },
    {
        "course_name": "组织行为学",
        "hours": "32",
        "desc": "管理类专业基础课",
        "syllabus_text": "个体行为 → 群体行为 → 组织行为",
        "design_rationale": "对分课堂 + 角色扮演，4 阶段教学组织。",
        "html": (
            "<div><h1>组织行为学 · 第 4 讲 团队冲突管理</h1>"
            "<h2>教学目标</h2><ul><li>能区分任务冲突/关系冲突/过程冲突</li>"
            "<li>能用 Thomas-Kilmann 冲突模型分析 2 个真实案例</li></ul>"
            "<h2>过程</h2><ol><li>讲授(30min)：5 种冲突处理策略</li>"
            "<li>角色扮演(50min)：5 人一组扮演项目团队复盘冲突</li>"
            "<li>对分讨论(30min)：内化 + 互评</li>"
            "<li>反思(20min)：每位同学写 1 条'本周冲突处理'日记</li></ol></div>"
        ),
        "case_refs": [
            {"name": "浙大《组织行为学》", "award": "省特等奖", "points": ["课堂节奏螺旋递进", "四阶段教学组织"]},
        ],
        "audit_cycles": [
            {"cycle": 1, "passed": ["教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价"],
             "failed": [], "suggestion": "一次过。", "overall_pass": True},
        ],
        "rag_options": {"enhanced": True, "crossSubjectWeights": {"心理→管理": 0.85}},
    },
    {
        "course_name": "PBL 变式模型研究（研究生）",
        "hours": "16",
        "desc": "教育学硕士选修课",
        "syllabus_text": "PBL 理论 → 案例拆解 → 变式设计 → 课堂实施",
        "design_rationale": "BOPPPS+PBL 混合模型，参与式学习 + 研究性学习。",
        "html": (
            "<div><h1>PBL 变式模型 · 第 1 讲 PBL 理论回顾</h1>"
            "<h2>教学目标</h2><ul><li>掌握 PBL 7 要素：问题/学生/教师/学习环境/过程/结果/评价</li>"
            "<li>能区分 BOPPPS-PBL / PBL-BOPPPS / 纯 PBL 三种变式</li></ul>"
            "<h2>过程</h2><ol><li>Bridge(10min)：苏格拉底提问</li>"
            "<li>Objective(10min)：明确本讲可测目标</li>"
            "<li>Pre-test(15min)：现场小测前概念</li>"
            "<li>Participatory(50min)：3 个 PBL 案例对比分析</li>"
            "<li>Post-test(10min)：学习量规自评</li>"
            "<li>Summary(15min)：思维导图 + 下周任务</li></ol></div>"
        ),
        "case_refs": [
            {"name": "山大《PBL 变式模型》", "award": "校特等(2023)", "points": ["BOPPPS+PBL混合", "参与式学习环节"]},
        ],
        "audit_cycles": [
            {"cycle": 1, "passed": ["教学目标", "教学内容", "教学模型"], "failed": ["教学方法", "教学组织", "教学评价"],
             "suggestion": "研究生课程应更注重研究方法训练。", "overall_pass": False},
            {"cycle": 2, "passed": ["教学目标", "教学内容", "教学模型", "教学方法", "教学组织"],
             "failed": ["教学评价"], "suggestion": "评价环节缺研究伦理审查。", "overall_pass": False},
            {"cycle": 3, "passed": ["教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价"],
             "failed": [], "suggestion": "3 轮收敛，通过。", "overall_pass": True},
        ],
        "rag_options": {"enhanced": True, "crossSubjectWeights": {"教育→心理": 0.7}},
    },
]


# ────────────────────────────────────────────────────────────────
# 2) Diagnoses — 5 条六维诊断（关联不同"提交"来源）
# ────────────────────────────────────────────────────────────────
DIAGNOSES: list[dict] = [
    {
        "doc_content": "教学目标：了解机器学习基础；教学内容：介绍监督学习；教学方法：讲授法；教学组织：90 分钟讲完；教学评价：期末考试。",
        "source": "api",
        "dimensions": [
            {"name": "教学目标", "level": "C", "reason": "目标不具体，'了解'不可测", "case": "目标应是'能区分监督/无监督并举例'"},
            {"name": "教学内容", "level": "B", "reason": "前沿性不足，缺少 2023 后进展", "case": "复旦《思政+专业》"},
            {"name": "教学模型", "level": "D", "reason": "无结构化教学模型", "case": "建议引入 BOPPPS"},
            {"name": "教学方法", "level": "C", "reason": "单一讲授，缺互动", "case": "西交大《创新思维训练》"},
            {"name": "教学组织", "level": "C", "reason": "90 分钟连续讲超时", "case": "浙大《组织行为学》四阶段"},
            {"name": "教学评价", "level": "C", "reason": "仅终结性评价", "case": "形成性+总结性组合"},
        ],
    },
    {
        "doc_content": "本节课通过视频案例展示 5G 通信原理，学生观看后完成课后习题。",
        "source": "api",
        "dimensions": [
            {"name": "教学目标", "level": "B", "reason": "目标清晰但不可测", "case": "应为'能绘制 5G 协议栈分层'"},
            {"name": "教学内容", "level": "B", "reason": "案例选取得当，前沿性可", "case": "—"},
            {"name": "教学模型", "level": "C", "reason": "纯视频播放，缺参与环节", "case": "BOPPPS-PBL 混合"},
            {"name": "教学方法", "level": "D", "reason": "无任何互动", "case": "清华《创新管理》PBL"},
            {"name": "教学组织", "level": "B", "reason": "时间安排合理", "case": "—"},
            {"name": "教学评价", "level": "D", "reason": "课后习题未形成反馈环", "case": "需要量规"},
        ],
    },
    {
        "doc_content": "课程共 32 学时，分 8 周。第 1-4 周理论讲授，第 5-8 周学生分组完成项目。考核：项目 60% + 平时 40%。",
        "source": "manual",
        "dimensions": [
            {"name": "教学目标", "level": "B", "reason": "目标明确但未对应毕业指标点", "case": "华南理工《电路原理》"},
            {"name": "教学内容", "level": "B", "reason": "理论与实践结合", "case": "—"},
            {"name": "教学模型", "level": "A", "reason": "BOPPPS+PBL 完整", "case": "山大《PBL 变式》"},
            {"name": "教学方法", "level": "B", "reason": "讲授+PBL 混合", "case": "—"},
            {"name": "教学组织", "level": "A", "reason": "8 周节奏合理", "case": "浙大《组织行为学》"},
            {"name": "教学评价", "level": "B", "reason": "形成性+总结性但量规不细", "case": "需要分维度 rubric"},
        ],
    },
    {
        "doc_content": "本课程是文科通识课，使用翻转课堂。学生课前看视频，课堂讨论。",
        "source": "api",
        "dimensions": [
            {"name": "教学目标", "level": "B", "reason": "目标可测", "case": "—"},
            {"name": "教学内容", "level": "B", "reason": "通识内容丰富", "case": "—"},
            {"name": "教学模型", "level": "B", "reason": "翻转课堂模型清晰", "case": "—"},
            {"name": "教学方法", "level": "B", "reason": "讨论为主", "case": "—"},
            {"name": "教学组织", "level": "C", "reason": "翻转对学情要求高，未做学情诊断", "case": "华南理工前置学情诊断"},
            {"name": "教学评价", "level": "C", "reason": "评价单一", "case": "—"},
        ],
    },
    {
        "doc_content": "纯理论课，PPT 讲授，无互动。期末闭卷。",
        "source": "manual",
        "dimensions": [
            {"name": "教学目标", "level": "D", "reason": "目标模糊", "case": "—"},
            {"name": "教学内容", "level": "C", "reason": "内容陈旧", "case": "—"},
            {"name": "教学模型", "level": "D", "reason": "无任何教学模型", "case": "—"},
            {"name": "教学方法", "level": "D", "reason": "纯讲授", "case": "—"},
            {"name": "教学组织", "level": "D", "reason": "4 学时连排不合理", "case": "—"},
            {"name": "教学评价", "level": "D", "reason": "单一闭卷考试", "case": "—"},
        ],
    },
]


# ────────────────────────────────────────────────────────────────
# 3) Review Tickets — 5 条工单（关联到 diagnosis 或 lesson）
# ────────────────────────────────────────────────────────────────
TICKETS: list[dict] = [
    {
        "diagnosis_index": 0,  # 关联 DIAGNOSES[0]
        "lesson_index": None,
        "status": "pending",
        "dispute_points": [
            "机器学习课程教学目标不应只是'了解'，需要可测动词",
            "建议增加实验环节（用 scikit-learn 跑一个分类任务）",
        ],
        "resolution_note": "",
    },
    {
        "diagnosis_index": 1,
        "lesson_index": None,
        "status": "in_review",
        "dispute_points": [
            "5G 课程纯视频播放缺参与环节，需要重做",
            "习题反馈环缺失，评价量规未提供",
        ],
        "resolution_note": "已分配给教学督导李老师审阅",
    },
    {
        "diagnosis_index": 2,
        "lesson_index": 1,  # 同时关联到"数据结构与算法"教案
        "status": "resolved",
        "dispute_points": [
            "考核量规需按 6 维度拆分",
        ],
        "resolution_note": "已修订：6 维各 10 分，rubric 详见附件 V2",
    },
    {
        "diagnosis_index": None,
        "lesson_index": 0,  # 关联到"创新思维训练"教案
        "status": "pending",
        "dispute_points": [
            "PBL 项目的最终展示缺少评分标准公开",
        ],
        "resolution_note": "",
    },
    {
        "diagnosis_index": 4,
        "lesson_index": None,
        "status": "rejected",
        "dispute_points": [
            "整门课程设计需要重做",
        ],
        "resolution_note": "经专家组评审，6 维度均不达标，建议下学期重开课程",
    },
]


# ────────────────────────────────────────────────────────────────
# 4) Chat Messages — 5 个 session，每个 4-6 轮
# ────────────────────────────────────────────────────────────────
CHAT_SESSIONS: list[dict] = [
    {
        "session_id": "sess-innov-001",
        "messages": [
            ("user", "我打算讲'创新思维'课，帮我设计整体框架", []),
            ("assistant", "好的。创新思维类课程通常用 BOPPPS+PBL 混合模型。你这学期共多少学时？学生的学科背景是？",
             [{"ref": "山大《PBL 变式模型》", "why": "混合模型参考"}]),
            ("user", "32 学时，工科大三", []),
            ("assistant", "建议前 8 学时讲双钻模型 + 案例分析，中间 16 学时做 PBL 项目，最后 8 学时展示 + 复盘。",
             [{"ref": "西交大《创新思维训练》", "why": "32 学时配置一致"}]),
            ("user", "PBL 项目怎么分组？", []),
            ("assistant", "4-6 人异质分组（性别/GPA/性格测评），每组配 1 名助教做过程性指导。",
             [{"ref": "清华《创新管理》", "why": "PBL 分组策略"}]),
        ],
    },
    {
        "session_id": "sess-dsa-001",
        "messages": [
            ("user", "数据结构课学生反映学不懂递归，怎么办？", []),
            ("assistant", "递归是抽象概念，建议三步走：①画调用栈图 ②用斐波那契做小例子 ③让学生口述代码逻辑。",
             [{"ref": "浙大《组织行为学》", "why": "对分课堂方法"}]),
            ("user", "调用栈图怎么画？", []),
            ("assistant", "推荐用 Python Tutor（pythontutor.com）做实时可视化，或 PPT 里用栈帧矩形块手动推进。",
             []),
        ],
    },
    {
        "session_id": "sess-marx-001",
        "messages": [
            ("user", "马原课学生注意力不集中，有什么办法？", []),
            ("assistant", "可以引入热点案例做导入。比如讲'矛盾'时用'华为芯片断供'或'电动车价格战'。",
             [{"ref": "复旦《思政+专业融合》", "why": "学科史叙事"}]),
            ("user", "热点更新太快，怎么持续跟进？", []),
            ("assistant", "建议每学期初建一个 30 条的'热点素材库'，每节课挑 1-2 条对应理论点。",
             []),
            ("user", "素材库怎么分类？", []),
            ("assistant", "建议三维度：①对应理论点（矛盾/实践/否定之否定）②案例时效（≤1 月 / 1 年 / 历史）③学科映射（理工/人文/社科）。",
             []),
        ],
    },
    {
        "session_id": "sess-pbl-002",
        "messages": [
            ("user", "PBL 课堂上总有几个'摸鱼'学生，怎么办？", []),
            ("assistant", "三招：①组内角色轮换（每次会议换 1 个角色）②过程性打分（每周交 1 页项目日志）③同伴互评权重 20%。",
             [{"ref": "清华《创新管理》", "why": "PBL 过程性评价"}]),
            ("user", "同伴互评怎么避免人情分？", []),
            ("assistant", "用'参考组'机制：每组被 2 个其他组 + 1 个参考组评估，参考组由教师指定。",
             []),
        ],
    },
    {
        "session_id": "sess-admin-001",
        "messages": [
            ("user", "学院要求下学期新开一门跨学科课，我应该怎么选主题？", []),
            ("assistant", "建议从三个维度筛选：①你熟悉的学科 ②与学校特色学科的交叉点 ③近 3 年教育部新工科/新文科方向。",
             []),
            ("user", "我们学校特色是能源，可以做什么交叉？", []),
            ("assistant", "能源+人工智能（智能电网）/能源+管理（碳交易）/能源+设计（可持续校园）。哪个你有兴趣？",
             [{"ref": "知识库迁移权重·物理→工程", "why": "0.85"}]),
            ("user", "能源+人工智能具体能讲什么？", []),
            ("assistant", "可以做'机器学习在负荷预测中的应用'。32 学时分配：8 学时 ML 基础 + 16 学时 PBL（用真实电网数据） + 8 学时展示。",
             []),
        ],
    },
]


# ────────────────────────────────────────────────────────────────
# 主流程
# ────────────────────────────────────────────────────────────────
def _reset_business_tables() -> None:
    """清空业务表（保留 KB 种子）。按 FK 依赖顺序反着删。"""
    from cdes.db.base import Base
    from cdes.db.session import engine
    # SQLAlchemy 2.0 风格：删表重建（演示用，最简单）
    Base.metadata.drop_all(
        engine,
        tables=[
            ReviewTicket.__table__,
            ChatMessage.__table__,
            Diagnosis.__table__,
            Lesson.__table__,
        ],
    )
    Base.metadata.create_all(
        engine,
        tables=[
            Lesson.__table__,
            Diagnosis.__table__,
            ReviewTicket.__table__,
            ChatMessage.__table__,
        ],
    )


def seed_all() -> dict[str, int]:
    counts: dict[str, int] = {"lessons": 0, "diagnoses": 0, "tickets": 0, "messages": 0, "kb": 0}

    with session_scope() as db:
        # 0) KB 种子
        counts["kb"] = seed_default_knowledge_base(db)

        # 1) Lessons
        lesson_repo = LessonRepository(db)
        lesson_records: list[Lesson] = []
        for cfg in LESSONS:
            rec = lesson_repo.create(
                course_name=cfg["course_name"],
                hours=cfg["hours"],
                desc=cfg["desc"],
                syllabus_text=cfg["syllabus_text"],
                html=cfg["html"],
                design_rationale=cfg["design_rationale"],
                case_refs=cfg["case_refs"],
                audit_cycles=cfg["audit_cycles"],
                rag_options=cfg["rag_options"],
            )
            lesson_records.append(rec)
            counts["lessons"] += 1

        # 2) Diagnoses
        diag_repo = DiagnosisRepository(db)
        diag_records: list[Diagnosis] = []
        for cfg in DIAGNOSES:
            rec = diag_repo.create(
                doc_content=cfg["doc_content"],
                dimensions=cfg["dimensions"],
                source=cfg["source"],
            )
            diag_records.append(rec)
            counts["diagnoses"] += 1

        # 3) Review Tickets（关联 DIAGNOSES / LESSONS）
        ticket_repo = ReviewTicketRepository(db)
        # 先临时绕过 repo 的"按 public_id 查"逻辑，直接写库
        for cfg in TICKETS:
            diagnosis_id = None
            lesson_id = None
            if cfg["diagnosis_index"] is not None:
                diagnosis_id = diag_records[cfg["diagnosis_index"]].id
            if cfg["lesson_index"] is not None:
                lesson_id = lesson_records[cfg["lesson_index"]].id

            ticket = ReviewTicket(
                ticket_id="REV-" + cfg["status"][:3].upper() + "-DEMO" + str(counts["tickets"] + 1).zfill(3),
                status=cfg["status"],
                diagnosis_id=diagnosis_id,
                lesson_id=lesson_id,
                dispute_points_json=json.dumps(cfg["dispute_points"], ensure_ascii=False),
                resolution_note=cfg["resolution_note"],
            )
            db.add(ticket)
            counts["tickets"] += 1
        db.commit()

        # 4) Chat Messages（5 个 session × 4-6 轮）
        chat_repo = ChatMessageRepository(db)
        for sess in CHAT_SESSIONS:
            for role, content, refs in sess["messages"]:
                chat_repo.append(
                    session_id=sess["session_id"],
                    role=role,
                    content=content,
                    references=refs,
                )
                counts["messages"] += 1

        # 错开 created_at（最近 30 天）
        now = datetime.now()
        for i, rec in enumerate(lesson_records):
            rec.created_at = now - timedelta(days=30 - i * 5)
        for i, rec in enumerate(diag_records):
            rec.created_at = now - timedelta(days=29 - i * 5)
        db.commit()

    log.info("seed.demo.done", **counts)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="灌入演示数据")
    parser.add_argument("--reset", action="store_true", help="清空业务表再灌入")
    args = parser.parse_args()

    configure_logging("INFO", json_output=False)
    log.info("seed.demo.start", reset=args.reset)

    if args.reset:
        _reset_business_tables()
        print("[RESET] 已清空业务表（保留 KB 种子）")

    counts = seed_all()
    print("\n[OK] Demo data seeded:")
    for k, v in counts.items():
        print(f"   {k:10s} : {v} 条")
    print(f"\n[DB] 路径: backend/app.db (SQLite)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
