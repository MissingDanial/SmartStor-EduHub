"""
CDES-Agent 后端 API — 课程设计专家系统
基于 Flask，覆盖教案生成、六维诊断、引导对话、人工复核、导出
"""

import os, re, json, io, uuid, datetime
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from functools import wraps

app = Flask(__name__, static_folder='.', static_url_path='')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), '_uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ─── 简易知识库（Mock 数据，用于演示检索链）─────────────────────

KNOWLEDGE_BASE = {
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
    }
}

# ─── 辅助函数 ──────────────────────────────────────────

def parse_uploaded_text(file_storage):
    """解析上传文件：支持 txt / 简单提取 docx 文本 / 简单提取 pdf 文本"""
    filename = file_storage.filename.lower()
    content = b''
    file_storage.seek(0)
    content = file_storage.read()
    if filename.endswith('.txt'):
        return content.decode('utf-8', errors='replace')
    elif filename.endswith('.docx'):
        try:
            import zipfile, xml.etree.ElementTree as ET
            z = zipfile.ZipFile(io.BytesIO(content))
            xml_data = z.read('word/document.xml')
            root = ET.fromstring(xml_data)
            ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            texts = []
            for t in root.findall('.//w:t', ns):
                if t.text:
                    texts.append(t.text)
            return '\n'.join(texts) if texts else "[无法解析此docx文本]"
        except Exception:
            return "[docx解析失败]"
    elif filename.endswith('.pdf'):
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(content))
            return '\n'.join(p.extract_text() for p in reader.pages if p.extract_text())
        except ImportError:
            return "[PDF解析需要安装PyPDF2; 回退文本]" + content.decode('utf-8', errors='replace')[:2000]
        except Exception:
            return "[PDF解析失败]"
    else:
        return content.decode('utf-8', errors='replace')

def search_knowledge_base(query, top_k=3):
    """简易关键词检索知识库"""
    results = []
    for cat, items in KNOWLEDGE_BASE.items():
        if not isinstance(items, list):
            continue
        for item in items:
            text = json.dumps(item, ensure_ascii=False)
            if any(kw in text for kw in query.split()):
                results.append({"category": cat, **item})
    return results[:top_k]

# ─── CORS 装饰器（开发用） ──────────────────────────

def cors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method == 'OPTIONS':
            resp = app.make_default_options_response()
        else:
            resp = fn(*args, **kwargs)
        if isinstance(resp, tuple):
            rv, code, *rest = resp
            resp = app.make_response((rv, code, *rest))
        else:
            resp = app.make_response(resp)
        resp.headers['Access-Control-Allow-Origin'] = '*'
        resp.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
        resp.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
        return resp
    return wrapper

# ─── API: 教案生成（含 Agent 审核循环模拟）────────

@app.route('/api/lesson/generate', methods=['POST', 'OPTIONS'])
@cors
def api_generate_lesson():
    data = request.get_json(silent=True) or {}
    course_name = data.get('courseName', '未命名课程')
    hours = data.get('hours', '32')
    desc = data.get('desc', '')
    syllabus_text = data.get('syllabusText', '')

    # 模拟 RAG++ 检索
    kw = course_name + ' ' + desc
    refs = search_knowledge_base(kw)
    case_refs = [{"name": r["name"], "award": r.get("award", ""), "points": r.get("points", [])} for r in refs if r.get("award")]

    # 模拟 Agent 审核循环 — 实际返回 3 轮结果
    cycles = []
    for i in range(1, 4):
        passed = []
        failed = []
        dims = ["教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价"]
        if i == 1:
            passed = ["教学内容", "教学组织"]
            failed = ["教学目标", "教学模型", "教学方法", "教学评价"]
            suggestion = "教学目标C级, 教学方法待改进 → 触发修改"
        elif i == 2:
            passed = ["教学内容", "教学评价", "教学组织"]
            failed = ["教学目标", "教学模型"]
            suggestion = "教学内容/评价通过, 教学模型需细化 → 再次修改"
        else:
            passed = dims[:]
            failed = []
            suggestion = "全部维度达标 ✅ 审核通过"

        cycles.append({
            "cycle": i,
            "passed": passed,
            "failed": failed,
            "suggestion": suggestion,
            "overall_pass": len(failed) == 0
        })

    # 构造教案内容
    lesson_html = f"""
    <div class="space-y-4">
        <div class="border-l-4 border-indigo-400 pl-4">
            <h4 class="font-bold">📖 课程导入 (15min)</h4>
            <p>设计理由：基于BOPPPS模型bridge-in环节，结合学生认知冲突激发兴趣。</p>
            <p class="text-xs text-gray-400">案例支撑：{'、'.join(c['name'] for c in case_refs[:2]) if case_refs else '教创赛2022国一《设计思维》'}</p>
        </div>
        <div class="border-l-4 border-indigo-400 pl-4">
            <h4 class="font-bold">🧠 新知讲授 (45min) - 项目式学习</h4>
            <p>设计理由：匹配布鲁姆"应用/分析"层级，使用案例分析+小组研讨。</p>
            <p class="text-xs text-gray-400">📚 迁移学科案例权重 {KNOWLEDGE_BASE['迁移权重'].get('计算机→信管', 0.78)}</p>
        </div>
        <div class="border-l-4 border-indigo-400 pl-4">
            <h4 class="font-bold">💡 合作探究 & 成果展示 (30min)</h4>
            <p>设计理由：支架式教学，学生互评。形成性评价嵌入量规。</p>
            <p class="text-xs text-gray-400">案例依据：第五届教创赛一等奖"混合式对分课堂"组织策略</p>
        </div>
        <div><span class="badge-dim text-xs">✅ 课程名称：{course_name} | 学时：{hours}</span></div>
    </div>
    """

    return jsonify({
        "success": True,
        "lesson": {
            "html": lesson_html,
            "courseName": course_name,
            "hours": hours,
            "designRationale": "基于BOPPPS+PBL混合模型，融合跨学科迁移权重",
            "caseRefs": case_refs,
        },
        "auditCycles": cycles,
        "ragOptions": {
            "enhanced": True,
            "crossSubjectWeights": KNOWLEDGE_BASE["迁移权重"],
        }
    })

# ─── API: 六维诊断 ─────────────────────────────

@app.route('/api/diagnose/six-dim', methods=['POST', 'OPTIONS'])
@cors
def api_diagnose():
    data = request.get_json(silent=True) or {}
    doc_content = data.get('docContent', '')

    dimensions = [
        {"name": "教学目标", "level": "A (优秀)", "reason": "三维目标明确，动词可测，与毕业指标点对应",
         "case": "参考: 华南理工《电路原理》国一案例，目标设定高度匹配学情"},
        {"name": "教学内容", "level": "B+ (良好)", "reason": "前沿性体现充分，但思政元素融合略显生硬",
         "case": "对标: 复旦《思政+专业》融合教创赛获奖教案，建议增加学科史叙事"},
        {"name": "教学模型", "level": "A-", "reason": "采用BOPPPS结构完整，参与式学习环节充分",
         "case": "引用: BOPPPS模型库(2023版) + 山东大学PBL变式"},
        {"name": "教学方法", "level": "B", "reason": "方法多元但互动频率不足布鲁姆高阶",
         "case": "迁移学科: 心理学案例教学法权重0.82，建议增加角色扮演"},
        {"name": "教学组织", "level": "A", "reason": "环节衔接清晰，时间规划合理",
         "case": "获奖案例: 浙大《组织行为学》省特等奖课堂节奏设计"},
        {"name": "教学评价", "level": "B+", "reason": "形成性评价覆盖，但量规粒度可细化",
         "case": "评价库模板: 高阶量规rubric参考CMU教学设计范例"},
    ]

    return jsonify({"success": True, "dimensions": dimensions})

# ─── API: 苏格拉底对话 ─────────────────────────

@app.route('/api/chat/socratic', methods=['POST', 'OPTIONS'])
@cors
def api_chat():
    data = request.get_json(silent=True) or {}
    message = data.get('message', '')
    context = data.get('context', [])

    # 模拟根据关键词回复 + 知识库引用
    refs = search_knowledge_base(message)
    ref_text = ""
    if refs:
        ref_text = " [参考案例: " + "、".join(r["name"] for r in refs[:2]) + "]"

    if '创新点' in message:
        reply = "您的创新点原始动机是什么？是基于学情数据的痛点还是课程高阶目标？" + ref_text
    elif 'BOPPPS' in message:
        reply = "BOPPPS模型的关键在于参与式学习环节，您准备设计什么样的互动来支撑教学目标？" + ref_text
    else:
        reply = "请进一步解释：您认为现有方案哪个环节证据链最薄弱？我可以引用获奖案例帮您诊断逻辑漏洞。" + ref_text

    return jsonify({"success": True, "reply": reply, "references": refs[:2]})

# ─── API: 人工复核请求 ─────────────────────────

REVIEW_TICKETS = {}

@app.route('/api/manual-review/request', methods=['POST', 'OPTIONS'])
@cors
def api_request_review():
    data = request.get_json(silent=True) or {}
    diagnosis_id = data.get('diagnosisId', '')
    dispute_points = data.get('disputePoints', [])

    ticket_id = "REV-" + uuid.uuid4().hex[:8].upper()
    REVIEW_TICKETS[ticket_id] = {
        "ticketId": ticket_id,
        "diagnosisId": diagnosis_id,
        "disputePoints": dispute_points,
        "status": "pending",
        "createdAt": datetime.datetime.now().isoformat(),
        "estimatedResponse": "24h"
    }

    return jsonify({"success": True, "ticketId": ticket_id, "status": "pending", "message": "已提交人工复核请求，专家将在24h内反馈"})

# ─── API: 导出教案（生成 Word 文件）─────────────

@app.route('/api/export/lesson', methods=['POST', 'OPTIONS'])
@cors
def api_export_lesson():
    data = request.get_json(silent=True) or {}
    html_content = data.get('html', '')

    # 生成简单 Word（用 docx 库，否则回退为 txt）
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        doc = Document()
        doc.add_heading('CDES-Agent 教案导出', 0)

        # 简单 HTML 标签剥离
        text = re.sub(r'<[^>]+>', '', html_content)
        text = re.sub(r'\n{3,}', '\n\n', text)
        for line in text.split('\n'):
            line = line.strip()
            if not line:
                continue
            if line.startswith('✅') or line.startswith('🏆'):
                doc.add_paragraph(line, style='Intense Quote')
            elif line.startswith('📖') or line.startswith('🧠') or line.startswith('💡'):
                doc.add_heading(line, level=2)
            else:
                p = doc.add_paragraph(line)
                for run in p.runs:
                    run.font.size = Pt(10.5)
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name=f"教案-{datetime.date.today()}.docx",
                         mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    except ImportError:
        # 没有 python-docx 时回退为 txt
        text = re.sub(r'<[^>]+>', '', html_content)
        text = re.sub(r'\n{3,}', '\n\n', text)
        buf = io.BytesIO(text.encode('utf-8'))
        return send_file(buf, as_attachment=True, download_name=f"教案-{datetime.date.today()}.txt",
                         mimetype='text/plain')

# ─── API: 文件上传解析 ──────────────────────────

@app.route('/api/upload/parse', methods=['POST', 'OPTIONS'])
@cors
def api_upload_parse():
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "未上传文件"}), 400
    f = request.files['file']
    if f.filename == '':
        return jsonify({"success": False, "error": "文件名空"}), 400
    text = parse_uploaded_text(f)
    return jsonify({"success": True, "filename": f.filename, "content": text[:5000]})

# ─── SPA 回退 ──────────────────────────────────

@app.route('/')
def index():
    return app.send_static_file('index.html')

# ─── 启动 ────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 50)
    print(" CDES-Agent 后端服务启动  http://127.0.0.1:5000")
    print("=" * 50)
    app.run(host='127.0.0.1', port=5000, debug=True)