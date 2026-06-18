"""将 SQLite 向量知识库导出为独立 HTML 浏览页面。

用法:
    cd backend && PYTHONPATH=src .venv/Scripts/python.exe scripts/export_kb_html.py

输出:
    backend/kb_viewer.html  — 双击打开即可浏览全部知识库条目
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path("chroma_data/vectorstore.sqlite3")
OUTPUT_HTML = Path("kb_viewer.html")

COLLECTION_LABELS = {
    "dim_teaching_objective": ("教学目标", "#4c6ef5"),
    "dim_teaching_content": ("教学内容", "#20c997"),
    "dim_teaching_model": ("教学模型", "#f76707"),
    "dim_teaching_method": ("教学方法", "#ae3ec9"),
    "dim_teaching_organization": ("教学组织", "#e8590c"),
    "dim_teaching_assessment": ("教学评价", "#0ca678"),
    "matrix_cross_subject": ("跨学科矩阵", "#1c7ed6"),
}

DOC_TYPE_LABELS = {
    "case": ("获奖案例", "#e6f7ee"),
    "improvement": ("改进建议", "#fff8e1"),
    "rubric": ("评价量规", "#e8eaf6"),
    "counter_example": ("反例警示", "#fde8e8"),
}

BLOOM_LABELS = {
    "remember": "记忆", "understand": "理解", "apply": "应用",
    "analyze": "分析", "evaluate": "评价", "create": "创造",
}

LEVEL_LABELS = {
    "beginner": "初级", "intermediate": "中级",
    "advanced": "高级", "expert": "专家",
}

DIM_ABBREV = {
    "dim_teaching_objective": "objective",
    "dim_teaching_content": "content",
    "dim_teaching_model": "model",
    "dim_teaching_method": "method",
    "dim_teaching_organization": "organization",
    "dim_teaching_assessment": "assessment",
    "matrix_cross_subject": "cross_subject",
}


def load_documents():
    if not DB_PATH.exists():
        print(f"ERROR: Database not found: {DB_PATH}")
        sys.exit(1)
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute("SELECT collection, id, content, metadata FROM documents ORDER BY collection, id")
    rows = cur.fetchall()
    conn.close()
    docs = []
    for collection, doc_id, content, meta_str in rows:
        try:
            meta = json.loads(meta_str) if meta_str else {}
        except json.JSONDecodeError:
            meta = {}
        docs.append({
            "collection": collection,
            "dim": DIM_ABBREV.get(collection, collection),
            "id": doc_id, "content": content,
            "doc_type": meta.get("doc_type", ""),
            "subject": meta.get("subject", ""),
            "model": meta.get("model", ""),
            "bloom": meta.get("bloom", ""),
            "level": meta.get("level", ""),
            "source": meta.get("source", ""),
            "from": meta.get("from", ""),
            "to": meta.get("to", ""),
            "weight": meta.get("weight", None),
        })
    return docs


def compute_stats(docs):
    stats = {
        "total": len(docs), "by_collection": {}, "by_doc_type": {},
        "by_subject": {}, "by_bloom": {}, "by_level": {},
    }
    subjects = set()
    for d in docs:
        coll = d["collection"]
        stats["by_collection"][coll] = stats["by_collection"].get(coll, 0) + 1
        dt = d["doc_type"] or "(未分类)"
        stats["by_doc_type"][dt] = stats["by_doc_type"].get(dt, 0) + 1
        if d["subject"]:
            subjects.add(d["subject"])
        bl = d["bloom"]
        if bl:
            stats["by_bloom"][bl] = stats["by_bloom"].get(bl, 0) + 1
        lv = d["level"]
        if lv:
            stats["by_level"][lv] = stats["by_level"].get(lv, 0) + 1
    stats["subject_count"] = len(subjects)
    return stats


def render_html(docs, stats):
    id_to_doc = {d["id"]: d for d in docs}
    id_to_doc_json = json.dumps(id_to_doc, ensure_ascii=False)
    stats_json = json.dumps(stats, ensure_ascii=False)
    coll_labels_json = json.dumps(COLLECTION_LABELS, ensure_ascii=False)
    doc_type_labels_json = json.dumps(DOC_TYPE_LABELS, ensure_ascii=False)
    bloom_labels_json = json.dumps(BLOOM_LABELS, ensure_ascii=False)
    level_labels_json = json.dumps(LEVEL_LABELS, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CDES-Agent KB Browser — {stats['total']} entries</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif; background:#f5f7fa; color:#2c3e50; }}

.header {{ background: linear-gradient(135deg, #1a237e, #283593); color:#fff; padding:24px 32px; box-shadow:0 2px 12px rgba(0,0,0,.15); position:sticky; top:0; z-index:100; }}
.header h1 {{ font-size:24px; font-weight:700; margin-bottom:4px; }}
.header .sub {{ opacity:.8; font-size:13px; }}

.stat-bar {{ display:flex; gap:12px; padding:16px 32px; background:#fff; border-bottom:1px solid #e9ecef; flex-wrap:wrap; }}
.stat-card {{ flex:1; min-width:100px; padding:12px 16px; border-radius:10px; background:#f8f9fa; text-align:center; border:1px solid #e9ecef; cursor:pointer; transition: all .15s; }}
.stat-card:hover {{ background:#e9ecef; }}
.stat-card .num {{ font-size:28px; font-weight:800; }}
.stat-card .lbl {{ font-size:11px; color:#868e96; margin-top:2px; }}

.toolbar {{ display:flex; gap:10px; padding:12px 32px; background:#fff; border-bottom:1px solid #e9ecef; flex-wrap:wrap; align-items:center; }}
.toolbar input, .toolbar select {{ padding:8px 12px; border:1px solid #dee2e6; border-radius:8px; font-size:13px; outline:none; font-family:inherit; }}
.toolbar input:focus, .toolbar select:focus {{ border-color:#4c6ef5; box-shadow:0 0 0 3px rgba(76,110,245,.1); }}
.toolbar input {{ flex:2; min-width:200px; }}
.toolbar select {{ flex:1; min-width:120px; }}
.result-count {{ font-size:13px; color:#868e96; white-space:nowrap; margin-left:auto; }}
.btn-clear {{ padding:6px 14px; border:1px solid #dee2e6; border-radius:8px; background:#fff; cursor:pointer; font-size:12px; color:#868e96; }}
.btn-clear:hover {{ background:#f1f3f5; }}

.list-container {{ padding:16px 32px 40px; }}
.entry {{ background:#fff; border-radius:12px; padding:14px 18px; margin-bottom:8px; border:1px solid #e9ecef; cursor:pointer; transition: all .12s; position:relative; }}
.entry:hover {{ box-shadow:0 2px 12px rgba(0,0,0,.08); border-color:#bac8ff; }}
.entry.active {{ border-color:#4c6ef5; box-shadow:0 0 0 3px rgba(76,110,245,.12); background:#f8f9ff; }}
.entry .click-hint {{ position:absolute; right:14px; top:14px; color:#adb5bd; font-size:18px; opacity:0; transition:opacity .15s; }}
.entry:hover .click-hint {{ opacity:1; }}

.entry-header {{ display:flex; gap:8px; align-items:center; margin-bottom:6px; flex-wrap:wrap; }}
.badge {{ font-size:11px; padding:3px 10px; border-radius:20px; font-weight:600; white-space:nowrap; }}
.badge-dim {{ color:#fff; }}
.badge-type {{ font-size:11px; padding:3px 10px; border-radius:20px; font-weight:600; }}
.badge-subject {{ background:#e3f2fd; color:#1565c0; }}
.badge-model {{ background:#f3e5f5; color:#7b1fa2; }}
.badge-bloom {{ background:#e8f5e9; color:#2e7d32; }}
.badge-level {{ background:#fff3e0; color:#e65100; }}
.badge-id {{ background:#f5f5f5; color:#757575; font-family:monospace; font-size:10px; }}

.entry-summary {{ font-size:13px; line-height:1.6; color:#495057; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }}
.entry-meta {{ display:flex; gap:8px; margin-top:6px; font-size:11px; color:#90a4ae; flex-wrap:wrap; }}

.modal-overlay {{
    position:fixed; inset:0; background:rgba(0,0,0,.5); z-index:200;
    display:none; align-items:center; justify-content:center;
}}
.modal-overlay.show {{ display:flex; }}

.modal-dialog {{
    background:#fff; border-radius:16px; width:90vw; max-width:900px; max-height:85vh;
    display:flex; flex-direction:column; box-shadow:0 8px 40px rgba(0,0,0,.25);
    transform:scale(.95); transition:transform .2s ease;
}}
.modal-overlay.show .modal-dialog {{ transform:scale(1); }}

.modal-topbar {{
    display:flex; align-items:center; gap:12px; padding:14px 24px;
    border-bottom:1px solid #e9ecef; flex-shrink:0;
}}
.modal-topbar .nav-btns {{ display:flex; gap:4px; margin-right:auto; }}
.modal-topbar button {{
    width:34px; height:34px; border:1px solid #dee2e6; border-radius:8px;
    background:#fff; cursor:pointer; font-size:16px; display:flex;
    align-items:center; justify-content:center; transition:all .1s; color:#495057;
}}
.modal-topbar button:hover {{ background:#f1f3f5; border-color:#adb5bd; }}
.modal-topbar .btn-close {{ font-size:20px; margin-left:8px; }}
.btn-copy {{
    padding:6px 14px; border:1px solid #4c6ef5; border-radius:8px;
    background:#fff; color:#4c6ef5; cursor:pointer; font-size:12px; font-family:inherit; white-space:nowrap;
}}
.btn-copy:hover {{ background:#4c6ef5; color:#fff; }}
.btn-copy.copied {{ background:#2b8a3e; color:#fff; border-color:#2b8a3e; }}

.modal-body {{ flex:1; overflow-y:auto; padding:24px; }}

.meta-grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(160px,1fr)); gap:10px; margin-bottom:20px; }}
.meta-item {{ background:#f8f9fa; padding:10px 14px; border-radius:8px; }}
.meta-item .mkey {{ font-size:10px; color:#868e96; text-transform:uppercase; letter-spacing:.5px; margin-bottom:2px; }}
.meta-item .mval {{ font-size:14px; font-weight:600; color:#2c3e50; }}

.content-block {{ background:#f8f9fa; padding:20px 24px; border-radius:12px; border-left:4px solid #4c6ef5; }}
.content-block h3 {{ font-size:14px; color:#868e96; margin-bottom:10px; font-weight:500; }}
.content-block .full-text {{ font-size:15px; line-height:1.85; color:#2c3e50; white-space:pre-wrap; word-break:break-word; }}

.extra-fields {{ margin-top:16px; }}
.extra-fields .ef-row {{ display:flex; gap:8px; padding:6px 0; font-size:12px; border-bottom:1px solid #f1f3f5; }}
.extra-fields .ef-key {{ color:#868e96; min-width:60px; }}
.extra-fields .ef-val {{ color:#495057; }}

.toast {{
    position:fixed; bottom:32px; left:50%; transform:translateX(-50%);
    background:#2c3e50; color:#fff; padding:10px 24px; border-radius:20px;
    font-size:13px; z-index:999; opacity:0; transition:opacity .3s; pointer-events:none;
}}
.toast.show {{ opacity:1; }}

.empty {{ text-align:center; padding:60px 20px; color:#adb5bd; }}
.empty .icon {{ font-size:48px; margin-bottom:12px; }}

@media (max-width:768px) {{
    .header, .stat-bar, .toolbar, .list-container {{ padding-left:16px; padding-right:16px; }}
    .stat-card .num {{ font-size:22px; }}
    .modal-dialog {{ width:95vw; max-height:90vh; }}
}}

.loading {{ text-align:center; padding:40px; color:#868e96; }}
</style>
</head>
<body>

<div class="header">
    <h1>CDES-Agent KB Browser</h1>
    <div class="sub">7 libraries · {stats['total']} entries · {stats['subject_count']} subjects</div>
</div>

<div class="stat-bar" id="statBar"></div>

<div class="toolbar">
    <input type="text" id="searchInput" placeholder="Search..." oninput="onSearch()">
    <select id="collFilter" onchange="renderList()">
        <option value="">All libraries</option>
    </select>
    <select id="typeFilter" onchange="renderList()">
        <option value="">All types</option>
    </select>
    <button class="btn-clear" onclick="clearFilters()">Clear</button>
    <span class="result-count" id="resultCount"></span>
</div>

<div class="list-container" id="listContainer">
    <div class="loading">Loading...</div>
</div>

<div class="modal-overlay" id="modalOverlay" onclick="event.target===this && closeModal()">
    <div class="modal-dialog">
        <div class="modal-topbar">
            <div class="nav-btns">
                <button onclick="navDetail(-1)" title="Prev">←</button>
                <button onclick="navDetail(1)" title="Next">→</button>
            </div>
            <button class="btn-copy" id="btnCopy" onclick="copyLink()">Copy Link</button>
            <button class="btn-close" onclick="closeModal()" title="Close (Esc)">✕</button>
        </div>
        <div class="modal-body" id="modalBody"></div>
    </div>
</div>

<div class="toast" id="toast"></div>

<script>
var DOC_BY_ID = {id_to_doc_json};
var DOC_IDS = Object.keys(DOC_BY_ID);
var STATS = {stats_json};
var COLL_LABELS = {coll_labels_json};
var TYPE_LABELS = {doc_type_labels_json};
var BLOOM_LABELS = {bloom_labels_json};
var LEVEL_LABELS = {level_labels_json};

var currentFilteredIds = [];
var currentDetailId = null;

function init() {{
    var s = '<div class="stat-card" onclick="clearFilters()"><div class="num">' + STATS.total + '</div><div class="lbl">Total</div></div>';
    for (var coll in COLL_LABELS) {{
        var info = COLL_LABELS[coll];
        var cnt = STATS.by_collection[coll] || 0;
        s += '<div class="stat-card" style="border-left:3px solid ' + info[1] + '" onclick="filterByColl(\\'' + coll + '\\')"><div class="num" style="color:' + info[1] + '">' + cnt + '</div><div class="lbl">' + info[0] + '</div></div>';
    }}
    document.getElementById('statBar').innerHTML = s;

    var cf = document.getElementById('collFilter');
    for (var coll in COLL_LABELS) {{
        var cnt = STATS.by_collection[coll] || 0;
        cf.innerHTML += '<option value="' + coll + '">' + COLL_LABELS[coll][0] + ' (' + cnt + ')</option>';
    }}

    var tf = document.getElementById('typeFilter');
    for (var dt in TYPE_LABELS) {{
        tf.innerHTML += '<option value="' + dt + '">' + TYPE_LABELS[dt][0] + '</option>';
    }}

    document.addEventListener('keydown', onKeyDown);
    renderList();

    if (window.location.hash) {{
        var targetId = window.location.hash.slice(1);
        document.getElementById('collFilter').value = '';
        document.getElementById('typeFilter').value = '';
        document.getElementById('searchInput').value = '';
        renderList();
        openDetailById(targetId);
    }}
}}

function getFilteredIds() {{
    var st = document.getElementById('searchInput').value.toLowerCase();
    var cv = document.getElementById('collFilter').value;
    var tv = document.getElementById('typeFilter').value;
    return DOC_IDS.filter(function(id) {{
        var d = DOC_BY_ID[id];
        if (!d) return false;
        if (cv && d.collection !== cv) return false;
        if (tv && d.doc_type !== tv) return false;
        if (st) {{
            var h = (d.content + ' ' + d.id + ' ' + (d.subject||'') + ' ' + (d.model||'') + ' ' + (d.source||'') + ' ' + (d.from||'') + ' ' + (d.to||'')).toLowerCase();
            if (h.indexOf(st) < 0) return false;
        }}
        return true;
    }});
}}

function filterByColl(coll) {{
    document.getElementById('collFilter').value = coll;
    document.getElementById('typeFilter').value = '';
    document.getElementById('searchInput').value = '';
    renderList();
    window.scrollTo({{top:0, behavior:'smooth'}});
}}

function clearFilters() {{
    document.getElementById('collFilter').value = '';
    document.getElementById('typeFilter').value = '';
    document.getElementById('searchInput').value = '';
    renderList();
    closeModal();
    window.scrollTo({{top:0, behavior:'smooth'}});
}}

var searchTimer;
function onSearch() {{
    clearTimeout(searchTimer);
    searchTimer = setTimeout(renderList, 150);
}}

function renderList() {{
    currentFilteredIds = getFilteredIds();
    var c = document.getElementById('listContainer');
    document.getElementById('resultCount').textContent = currentFilteredIds.length + ' / ' + DOC_IDS.length;

    if (currentFilteredIds.length === 0) {{
        c.innerHTML = '<div class="empty"><div class="icon">?</div><div>No matching entries</div></div>';
        return;
    }}

    var maxShow = 200;
    var toShow = currentFilteredIds.slice(0, maxShow);
    var html = '';

    toShow.forEach(function(id) {{
        var d = DOC_BY_ID[id];
        if (!d) return;
        var collInfo = COLL_LABELS[d.collection] || [d.collection, '#868e96'];
        var typeInfo = TYPE_LABELS[d.doc_type] || [d.doc_type || 'Other', '#f8f9fa'];
        var summary = d.content.length > 150 ? d.content.slice(0, 150) + '...' : d.content;
        var metaHTML = '';
        if (d.subject) metaHTML += '<span class="badge badge-subject">' + esc(d.subject) + '</span>';
        if (d.model) metaHTML += '<span class="badge badge-model">' + esc(d.model) + '</span>';
        if (d.bloom) metaHTML += '<span class="badge badge-bloom">' + (BLOOM_LABELS[d.bloom] || d.bloom) + '</span>';
        if (d.level) metaHTML += '<span class="badge badge-level">' + (LEVEL_LABELS[d.level] || d.level) + '</span>';
        var sid = esc(d.id);
        html += '<div class="entry" id="entry-' + sid + '" onclick="openDetailById(\\'' + sid + '\\')">';
        html += '<span class="click-hint">></span>';
        html += '<div class="entry-header">';
        html += '<span class="badge badge-dim" style="background:' + collInfo[1] + '">' + collInfo[0] + '</span>';
        html += '<span class="badge-type" style="background:' + typeInfo[1] + '">' + typeInfo[0] + '</span>';
        html += '<span class="badge badge-id">' + sid + '</span>';
        html += '</div>';
        html += '<div class="entry-summary">' + esc(summary) + '</div>';
        if (metaHTML) html += '<div class="entry-meta">' + metaHTML + '</div>';
        html += '</div>';
    }});

    if (currentFilteredIds.length > maxShow) {{
        html += '<div style="text-align:center;padding:16px;color:#868e96;">... ' + (currentFilteredIds.length - maxShow) + ' more entries hidden (narrow search to see)</div>';
    }}

    c.innerHTML = html;
}}

function openDetailById(id) {{
    var d = DOC_BY_ID[id];
    if (!d) return;
    currentDetailId = id;
    var collInfo = COLL_LABELS[d.collection] || [d.collection, '#868e96'];
    var typeInfo = TYPE_LABELS[d.doc_type] || [d.doc_type || 'Other', '#f8f9fa'];
    window.location.hash = '#' + id;

    var els = document.querySelectorAll('.entry.active');
    for (var i = 0; i < els.length; i++) els[i].classList.remove('active');
    var entryEl = document.getElementById('entry-' + id);
    if (entryEl) {{ entryEl.classList.add('active'); entryEl.scrollIntoView({{behavior:'smooth', block:'nearest'}}); }}

    var h = '<div class="meta-grid">';
    h += mitem('Library', collInfo[0]);
    h += mitem('Type', typeInfo[0]);
    h += mitem('ID', esc(d.id));
    if (d.subject) h += mitem('Subject', esc(d.subject));
    if (d.model) h += mitem('Model', esc(d.model));
    if (d.bloom) h += mitem('Bloom', BLOOM_LABELS[d.bloom] || d.bloom);
    if (d.level) h += mitem('Level', LEVEL_LABELS[d.level] || d.level);
    if (d.from && d.to) {{
        h += mitem('Cross-subject', esc(d.from) + ' -> ' + esc(d.to));
        if (d.weight != null) h += mitem('Weight', d.weight.toFixed(2));
    }}
    h += '</div>';

    h += '<div class="content-block"><h3>Full Content</h3>';
    h += '<div class="full-text">' + esc(d.content).replace(/\\n/g, '<br>') + '</div></div>';

    h += '<div class="extra-fields">';
    if (d.source) h += efRow('Source', d.source);
    if (d.collection === 'matrix_cross_subject') {{
        h += efRow('From', d.from || '');
        h += efRow('To', d.to || '');
        if (d.weight != null) h += efRow('Weight', d.weight.toFixed(2));
    }}
    h += efRow('Collection', d.collection);
    h += '</div>';

    document.getElementById('modalBody').innerHTML = h;
    document.getElementById('modalOverlay').classList.add('show');
    document.getElementById('btnCopy').textContent = 'Copy Link';
    document.getElementById('btnCopy').classList.remove('copied');
}}

function mitem(key, value) {{
    return '<div class="meta-item"><div class="mkey">' + esc(key) + '</div><div class="mval">' + esc(value) + '</div></div>';
}}

function efRow(key, value) {{
    return '<div class="ef-row"><span class="ef-key">' + esc(key) + '</span><span class="ef-val">' + esc(value) + '</span></div>';
}}

function closeModal() {{
    document.getElementById('modalOverlay').classList.remove('show');
    var els = document.querySelectorAll('.entry.active');
    for (var i = 0; i < els.length; i++) els[i].classList.remove('active');
    currentDetailId = null;
}}

function navDetail(delta) {{
    if (!currentDetailId) return;
    var idx = currentFilteredIds.indexOf(currentDetailId);
    if (idx < 0) return;
    var newIdx = idx + delta;
    if (newIdx >= 0 && newIdx < currentFilteredIds.length) openDetailById(currentFilteredIds[newIdx]);
}}

function copyLink() {{
    var url = window.location.href;
    if (navigator.clipboard) {{
        navigator.clipboard.writeText(url).then(showCopySuccess);
    }} else {{
        var ta = document.createElement('textarea');
        ta.value = url;
        ta.style.cssText = 'position:fixed;left:-9999px;';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
        showCopySuccess();
    }}
}}

function showCopySuccess() {{
    var btn = document.getElementById('btnCopy');
    btn.textContent = 'Copied!';
    btn.classList.add('copied');
    showToast('Link copied to clipboard');
    setTimeout(function() {{ btn.textContent = 'Copy Link'; btn.classList.remove('copied'); }}, 2000);
}}

function showToast(msg) {{
    var t = document.getElementById('toast');
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(t._timer);
    t._timer = setTimeout(function() {{ t.classList.remove('show'); }}, 2000);
}}

function onKeyDown(e) {{
    if (e.key === 'Escape') closeModal();
    else if (e.key === 'ArrowLeft' && currentDetailId) {{ e.preventDefault(); navDetail(-1); }}
    else if (e.key === 'ArrowRight' && currentDetailId) {{ e.preventDefault(); navDetail(1); }}
}}

function esc(s) {{
    if (!s) return '';
    var div = document.createElement('div');
    div.appendChild(document.createTextNode(String(s)));
    return div.innerHTML;
}}

init();
</script>

</body>
</html>"""


def main():
    print("[1/3] Reading SQLite vector store...")
    docs = load_documents()
    print(f"      {len(docs)} documents loaded")

    stats = compute_stats(docs)
    print(f"      {len(stats['by_collection'])} collections, {stats['subject_count']} subjects")

    print("[2/3] Generating HTML...")
    html = render_html(docs, stats)

    print("[3/3] Writing output file...")
    OUTPUT_HTML.write_text(html, encoding="utf-8")
    file_size_mb = OUTPUT_HTML.stat().st_size / (1024 * 1024)
    print(f"      Done: {OUTPUT_HTML.resolve()} ({file_size_mb:.1f} MB)")
    print(f"Open {OUTPUT_HTML.name} in browser to view all entries.")


if __name__ == "__main__":
    main()
