#!/usr/bin/env python3
"""
《CUDA 与昇腾（Ascend）运行时与任务调度原理与源码精讲》
内容质量校验器 & 静态 HTML 教材构建系统

用法：
  python3 tools/schema_and_build.py --validate data/sections/ch00_01.json
  python3 tools/schema_and_build.py --validate data/exams/exam_ch00.json
  python3 tools/schema_and_build.py --build [--strict-all]
"""

import argparse
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REF_REPOS = {
    "cann-runtime": Path("/home/antigravity/ref_repos/cann-runtime"),
    "open-gpu-kernel-modules": Path("/home/antigravity/ref_repos/open-gpu-kernel-modules"),
    "torch_npu": Path("/home/antigravity/ref_repos/torch_npu"),
    "pytorch": Path("/home/antigravity/ref_repos/pytorch"),
    "sglang": Path("/home/antigravity/jiawencai542-netizen/sglang"),
}
DATA_DIR = REPO_ROOT / "data"
SECTIONS_DIR = DATA_DIR / "sections"
EXAMS_DIR = DATA_DIR / "exams"
CHAPTERS_OUT = REPO_ROOT / "chapters"
EXAMS_OUT = REPO_ROOT / "exams"


def resolve_ref_file(fpath: str):
    if not fpath or "/" not in fpath:
        return None
    repo_key, rel = fpath.split("/", 1)
    base = REF_REPOS.get(repo_key)
    if base is None:
        return None
    return base / rel


SVG_DEFS = """<svg width="0" height="0" style="position:absolute;overflow:hidden;pointer-events:none" aria-hidden="true">
  <defs>
    <marker id="arr-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--primary)" />
    </marker>
    <marker id="arr-m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--muted-foreground)" />
    </marker>
    <marker id="arr-s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--success)" />
    </marker>
    <marker id="arr-e" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--error)" />
    </marker>
  </defs>
</svg>"""


def load_syllabus():
    with open(DATA_DIR / "syllabus.json", "r", encoding="utf-8") as f:
        return json.load(f)


def check_svg(svg_str: str, label: str, errors: list):
    if not svg_str or not isinstance(svg_str, str):
        errors.append(f"{label}: SVG 不能为空")
        return
    s = svg_str.strip()
    if not s.startswith("<svg") or not s.endswith("</svg>"):
        errors.append(f"{label}: SVG 必须以 <svg 开头并以 </svg> 结尾")
        return
    if "viewBox=" not in s:
        errors.append(f"{label}: SVG 缺少 viewBox 属性")
    try:
        root = ET.fromstring(s)
    except ET.ParseError as e:
        errors.append(f"{label}: SVG XML 解析失败: {e}")
        return

    # Check font sizes and forbidden hardcoded dark/light fills
    for elem in root.iter():
        fs = elem.attrib.get("font-size")
        if fs:
            m = re.match(r"^(\d+(?:\.\d+)?)", fs.strip())
            if m and float(m.group(1)) < 11:
                errors.append(f"{label}: SVG 存在过小字号 font-size={fs}（最低 12）")
        for attr in ("fill", "stroke"):
            val = elem.attrib.get(attr, "").strip().lower()
            if val in ("#fff", "#ffffff", "white", "#000", "#000000", "black"):
                errors.append(f"{label}: SVG 禁止硬编码 {attr}=\"{val}\"，请使用语义变量 var(--card)/var(--foreground) 等")


def count_chinese_chars(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text or ""))


def validate_quiz_common(data: dict, is_exam: bool, errors: list):
    quiz = data.get("quiz")
    if not isinstance(quiz, dict):
        errors.append("缺少 quiz 字段")
        return

    kps = data.get("knowledge_points", [])
    kp_ids = [kp["id"] for kp in kps if isinstance(kp, dict) and "id" in kp]
    if not kp_ids:
        errors.append("缺少 knowledge_points 列表")
        return

    tf = quiz.get("tf", [])
    mc = quiz.get("mc", [])
    fill = quiz.get("fill", [])
    essay = quiz.get("essay", [])

    if is_exam:
        expected_total = data.get("total_points", 100)
        min_tf, min_mc, min_fill, min_essay = (6, 6, 4, 3) if expected_total == 100 else (8, 8, 6, 4)
    else:
        expected_total = 100
        min_tf = len(kp_ids)
        min_mc = len(kp_ids)
        min_fill = len(kp_ids)
        min_essay = 3

    if len(tf) < min_tf:
        errors.append(f"判断题数量不足：当前 {len(tf)}，至少需要 {min_tf}")
    if len(mc) < min_mc:
        errors.append(f"选择题数量不足：当前 {len(mc)}，至少需要 {min_mc}")
    if len(fill) < min_fill:
        errors.append(f"填空题数量不足：当前 {len(fill)}，至少需要 {min_fill}")
    if len(essay) < min_essay:
        errors.append(f"解答题数量不足：当前 {len(essay)}，至少需要 {min_essay}")

    multi_count = sum(1 for q in mc if q.get("multi") is True)
    if multi_count < 1:
        errors.append("选择题中至少需包含 1 道多选题 (multi: true)")

    seen_ids = set()
    kp_hits = {k: set() for k in kp_ids}
    total_pts = 0

    for q in tf:
        qid = q.get("id", "")
        if not qid or qid in seen_ids:
            errors.append(f"判断题 id 缺失或重复: {qid}")
        seen_ids.add(qid)
        if q.get("ans") not in ("T", "F"):
            errors.append(f"判断题 {qid} 的 ans 必须为 'T' 或 'F'")
        k = q.get("k")
        if k not in kp_hits:
            errors.append(f"判断题 {qid} 的考点 k={k} 不在 knowledge_points 中")
        else:
            kp_hits[k].add(qid)
        total_pts += q.get("pts", 0)

    for q in mc:
        qid = q.get("id", "")
        if not qid or qid in seen_ids:
            errors.append(f"选择题 id 缺失或重复: {qid}")
        seen_ids.add(qid)
        opts = q.get("opts", [])
        if len(opts) < 4:
            errors.append(f"选择题 {qid} 至少需 4 个选项")
        for oi, o in enumerate(opts):
            if not isinstance(o, dict) or not o.get("v") or not o.get("t") or len(str(o.get("v"))) > 2:
                errors.append(f"选择题 {qid} 选项 {oi+1} 必须同时包含合法单字母 v 与文本 t")
        opt_vals = {o.get("v") for o in opts}
        ans = q.get("ans", [])
        if not isinstance(ans, list) or not ans or not set(ans).issubset(opt_vals):
            errors.append(f"选择题 {qid} 的 ans={ans} 无效")
        if q.get("multi") and len(ans) < 2:
            errors.append(f"多选题 {qid} 至少应有 2 个正确选项")
        if not q.get("multi") and len(ans) != 1:
            errors.append(f"单选题 {qid} 必须恰好有 1 个正确选项")
        if q.get("svg"):
            check_svg(q["svg"], f"选择题 {qid} 题干图", errors)
        k = q.get("k")
        if k not in kp_hits:
            errors.append(f"选择题 {qid} 的考点 k={k} 不在 knowledge_points 中")
        else:
            kp_hits[k].add(qid)
        total_pts += q.get("pts", 0)

    for q in fill:
        qid = q.get("id", "")
        if not qid or qid in seen_ids:
            errors.append(f"填空题 id 缺失或重复: {qid}")
        seen_ids.add(qid)
        blanks = q.get("blanks", [])
        if len(blanks) < 2:
            errors.append(f"填空题 {qid} 建议包含 2 个空（当前 {len(blanks)}）")
        for bi, b in enumerate(blanks):
            if not b.get("accept") or not b.get("std"):
                errors.append(f"填空题 {qid} 空{bi+1} 缺少 accept 或 std")
        k = q.get("k")
        if k not in kp_hits:
            errors.append(f"填空题 {qid} 的考点 k={k} 不在 knowledge_points 中")
        else:
            kp_hits[k].add(qid)
        total_pts += q.get("pts", 0)

    seen_rids = set()
    for q in essay:
        qid = q.get("id", "")
        if not qid or qid in seen_ids:
            errors.append(f"解答题 id 缺失或重复: {qid}")
        seen_ids.add(qid)
        if q.get("svg"):
            check_svg(q["svg"], f"解答题 {qid} 题干图", errors)
        rubric = q.get("rubric", [])
        if len(rubric) < 2:
            errors.append(f"解答题 {qid} 至少需 2 条采分点")
        r_sum = 0
        for r in rubric:
            rid = r.get("id", "")
            if not rid or rid in seen_rids:
                errors.append(f"解答题 {qid} 采分点 id 缺失或重复: {rid}")
            seen_rids.add(rid)
            rk = r.get("k")
            if rk not in kp_hits:
                errors.append(f"解答题 {qid} 采分点 {rid} 考点 k={rk} 无效")
            else:
                kp_hits[rk].add(qid)
            r_sum += r.get("pts", 0)
        for k in q.get("ks", []):
            if k in kp_hits:
                kp_hits[k].add(qid)
        if r_sum != q.get("pts"):
            errors.append(f"解答题 {qid} 采分点分值之和 ({r_sum}) != 题目分值 ({q.get('pts')})")
        if not q.get("demo") or len(q.get("demo", "")) < 30:
            errors.append(f"解答题 {qid} 缺少完整参考解答示范 (demo)")
        total_pts += q.get("pts", 0)

    if total_pts != expected_total:
        errors.append(f"全卷分值之和 ({total_pts}) != 规定满分 ({expected_total})")

    # Enforce coverage per knowledge point
    min_hits = 3 if not is_exam else 2
    for k, qset in kp_hits.items():
        if len(qset) < min_hits:
            errors.append(f"考点 {k} 考察频次不足：当前仅出现 {len(qset)} 次 ({sorted(qset)})，至少需要 {min_hits} 遍")

    # Validate solutions
    solutions = data.get("solutions", [])
    if len(solutions) < 2:
        errors.append(f"解析板块过少：当前 {len(solutions)}，至少需要 2 个专题解析")
    svg_sol_count = 0
    for idx, sol in enumerate(solutions):
        if sol.get("svg"):
            check_svg(sol["svg"], f"解析板块 {idx+1} 配图", errors)
            svg_sol_count += 1
        if count_chinese_chars(sol.get("body_html", "")) < 40:
            errors.append(f"解析板块 {idx+1} 文字解析过短")
    min_sol_svgs = 2 if expected_total == 100 else 4
    if svg_sol_count < min_sol_svgs:
        errors.append(f"解析配图数量不足：当前 {svg_sol_count} 张，至少需要 {min_sol_svgs} 张图文解析图")


def validate_section_data(data: dict) -> list:
    errors = []
    for field in ("id", "chapter", "section", "title", "subtitle", "stars", "knowledge_points", "principle_blocks", "sandbox", "code_mapping", "quiz", "solutions"):
        if field not in data:
            errors.append(f"缺少必填字段: {field}")
    if errors:
        return errors

    kps = data["knowledge_points"]
    if not (5 <= len(kps) <= 6):
        errors.append(f"knowledge_points 应为 5~6 个，当前为 {len(kps)}")

    # Principle blocks: pure Chinese, substantial depth, restrained SVGs (1-3), NO code blocks or raw CUDA/C++ syntax leaks
    pblocks = data["principle_blocks"]
    if len(pblocks) < 4:
        errors.append(f"principle_blocks 至少需 4 个板块，当前 {len(pblocks)}")
    total_zh = 0
    p_svg_count = 0
    covered_kp = set()
    code_leak_re = re.compile(r"(<<<|__global__|__device__|__shared__|threadIdx\.|blockIdx\.|blockDim\.|gridDim\.|template\s*<|\bself\.|\baclrtError\s+|\bcudaError_t\s+|\bNV_STATUS\s+)")
    for i, pb in enumerate(pblocks):
        body = pb.get("body_html", "")
        if "<pre" in body or "```" in body:
            errors.append(f"原理板块 {i+1} ({pb.get('title')}) 禁止夹杂代码块 (<pre>/```)，请将代码移至 code_mapping")
        m_leak = code_leak_re.search(body)
        if m_leak:
            errors.append(f"原理板块 {i+1} ({pb.get('title')}) 检测到代码语法泄漏 ({m_leak.group(0)})，原理精讲必须纯中文脱码")
        total_zh += count_chinese_chars(body)
        for k in pb.get("k_ids", []):
            covered_kp.add(k)
        if pb.get("svg"):
            check_svg(pb["svg"], f"原理板块 {i+1} 配图", errors)
            p_svg_count += 1
    if total_zh < 1100:
        errors.append(f"原理精讲中文总字数偏少（当前 {total_zh} 字，最低要求 1100 字，确保讲透全貌）")
    if p_svg_count < 1 or p_svg_count > 3:
        errors.append(f"原理精讲配图数量应克制在 1~3 张（当前 {p_svg_count} 张）")
    missing_kp = {kp["id"] for kp in kps} - covered_kp
    if missing_kp:
        errors.append(f"原理精讲遗漏考点: {sorted(missing_kp)}")

    # Sandbox
    steps = data["sandbox"].get("steps", [])
    if not (4 <= len(steps) <= 6):
        errors.append(f"动态推演沙盘步骤应为 4~6 步（当前 {len(steps)} 步）")
    for idx, st in enumerate(steps):
        check_svg(st.get("svg", ""), f"沙盘第 {idx+1} 步图", errors)
        if len(st.get("points", [])) < 2:
            errors.append(f"沙盘第 {idx+1} 步推演要点至少 2 条")
        if len(st.get("metrics", [])) < 2:
            errors.append(f"沙盘第 {idx+1} 步指标读数至少 2 项")

    # Code mapping: verify files exist in 5 ref repos & Chinese explanation before code
    cm = data["code_mapping"]
    if len(cm.get("dictionary", [])) < 4:
        errors.append("code_mapping.dictionary 至少需 4 条中英对照")
    cards = cm.get("cards", [])
    if len(cards) < 2:
        errors.append("code_mapping.cards 至少需 2 张源码精读卡")
    for idx, c in enumerate(cards):
        if count_chinese_chars(c.get("explain_html", "")) < 45:
            errors.append(f"源码卡片 {idx+1} 前置中文释义过短（必须先用中文讲透再展代码）")
        code_lines = [ln for ln in (c.get("code") or "").splitlines() if ln.strip()]
        if len(code_lines) < 5:
            errors.append(f"源码卡片 {idx+1} 代码过短")
        if "#" not in (c.get("code") or "") and "//" not in (c.get("code") or ""):
            errors.append(f"源码卡片 {idx+1} 缺少逐行中文注释")
        fpath = c.get("file", "")
        if fpath:
            resolved = resolve_ref_file(fpath)
            if resolved is None or not resolved.exists():
                errors.append(f"源码卡片 {idx+1} 引用的文件不存在于五大参考仓库 (cann-runtime/open-gpu-kernel-modules/torch_npu/pytorch/sglang): {fpath}")

    validate_quiz_common(data, is_exam=False, errors=errors)
    return errors


def validate_exam_data(data: dict) -> list:
    errors = []
    for field in ("id", "title", "subtitle", "total_points", "duration_min", "scope", "knowledge_points", "quiz", "solutions"):
        if field not in data:
            errors.append(f"试卷缺少必填字段: {field}")
    if errors:
        return errors
    validate_quiz_common(data, is_exam=True, errors=errors)
    return errors


# =============================================================================
# HTML Rendering Helpers
# =============================================================================

def render_sidebar(syllabus: dict, active_id: str, prefix: str) -> str:
    """prefix is '' for root pages, '../' for chapters/ and exams/ pages."""
    lines = []
    lines.append(f'<aside class="tb-sidebar" id="tb-sidebar" aria-label="全书目录导航">')
    lines.append('  <div class="tb-nav-top">')
    lines.append(f'    <a class="tb-nav-pill {"active" if active_id == "home" else ""}" href="{prefix}index.html">📚 全书目录</a>')
    lines.append(f'    <a class="tb-nav-pill {"active" if active_id == "mistake_book" else ""}" href="{prefix}mistake_book.html">📝 错题本<span class="tb-mistake-count"></span></a>')
    lines.append('  </div>')

    last_vol = None
    for ch in syllabus["chapters"]:
        if ch["volume"] != last_vol:
            last_vol = ch["volume"]
            vol_desc = "上卷 · 异构底座与 CUDA 运行时调度（第 0~6 章）" if last_vol == "上卷" else "下卷 · 开源昇腾 CANN 与双平台对决（第 7~14 章）"
            lines.append(f'  <div class="tb-vol-label">{vol_desc}</div>')

        ch_sec_ids = {s["id"] for s in ch["sections"]} | {ch["exam_id"]}
        is_open = " open" if active_id in ch_sec_ids or active_id == "home" and ch["num"] == 0 else ""
        short_ch = ch["title"].split("——")[0]
        lines.append(f'  <details class="tb-ch-details"{is_open}>')
        lines.append(f'    <summary><span>{html.escape(short_ch)}</span><span class="tb-xs tb-muted">{len(ch["sections"])}节</span></summary>')
        lines.append('    <div class="tb-ch-list">')
        for sec in ch["sections"]:
            act = " active" if active_id == sec["id"] else ""
            lines.append(
                f'      <a class="tb-ch-link{act}" data-nav-id="{sec["id"]}" href="{prefix}chapters/{sec["id"]}.html">'
                f'<span>{html.escape(sec["sec"])} {html.escape(sec["title"])}</span>'
                f'<span class="tb-done-dot"></span></a>'
            )
        e_act = " active" if active_id == ch["exam_id"] else ""
        lines.append(
            f'      <a class="tb-ch-link exam-link{e_act}" data-nav-id="{ch["exam_id"]}" href="{prefix}exams/{ch["exam_id"]}.html">'
            f'<span>✎ 第 {ch["num"]} 章测试卷 (100分)</span>'
            f'<span class="tb-done-dot"></span></a>'
        )
        lines.append('    </div>')
        lines.append('  </details>')

        # Insert Midterm / Final right after their configured chapters
        for me in syllabus["major_exams"]:
            if me["after_chapter"] == ch["num"]:
                m_act = " active" if active_id == me["id"] else ""
                icon = "🚩" if me["id"] == "exam_midterm" else "🏆"
                lines.append(
                    f'  <a class="tb-ch-link exam-link{m_act}" style="margin:6px 0;padding:7px 8px;border:1px solid var(--border);background:var(--card);" '
                    f'data-nav-id="{me["id"]}" href="{prefix}exams/{me["id"]}.html">'
                    f'<span>{icon} {html.escape(me["title"])}</span>'
                    f'<span class="tb-done-dot"></span></a>'
                )

    lines.append('</aside>')
    lines.append('<div class="tb-sidebar-backdrop" id="tb-sidebar-backdrop"></div>')
    return "\n".join(lines)


def render_shell(title: str, crumb: str, active_id: str, page_mode: str, prefix: str, syllabus: dict, body_html: str, page_data_json: str = None) -> str:
    sidebar_html = render_sidebar(syllabus, active_id, prefix)
    data_script = ""
    if page_data_json is not None:
        safe_json = page_data_json.replace("</", "<\\/")
        data_script = f"<script>window.TB_PAGE_DATA = {safe_json};</script>\n"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} · CUDA 与昇腾运行时调度精讲教材</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%236d28d9'/%3E%3Ctext x='16' y='22' font-size='16' font-weight='700' text-anchor='middle' fill='white'%3ER%3C/text%3E%3C/svg%3E" />
  <link rel="stylesheet" href="{prefix}assets/textbook.css?v=2" />
</head>
<body data-page-mode="{page_mode}">
  {SVG_DEFS}
  <header class="tb-topbar">
    <div class="tb-topbar-left">
      <button type="button" id="tb-menu-btn" class="tb-icon-btn" aria-label="展开或收起目录">☰ 目录</button>
      <a href="{prefix}index.html" class="tb-brand">CUDA 与昇腾运行时调度精讲</a>
      <span class="tb-crumb">/ {html.escape(crumb)}</span>
    </div>
    <div class="tb-topbar-actions">
      <a href="{prefix}mistake_book.html" class="tb-icon-btn">📝 错题本<span class="tb-mistake-count"></span></a>
      <button type="button" id="tb-font-btn" class="tb-icon-btn">字号: 标</button>
      <button type="button" id="tb-theme-btn" class="tb-icon-btn">🌙 护眼暗色</button>
    </div>
  </header>

  <div class="tb-shell">
    {sidebar_html}
    <main class="tb-main">
      <div class="tb-container">
        {body_html}
      </div>
    </main>
  </div>

  {data_script}<script src="{prefix}assets/engine.js?v=2"></script>
</body>
</html>
"""


def render_quiz_section_html(data: dict, is_exam: bool) -> str:
    quiz = data["quiz"]
    kps = data["knowledge_points"]
    tf_list = quiz["tf"]
    mc_list = quiz["mc"]
    fill_list = quiz["fill"]
    essay_list = quiz["essay"]

    total_q = len(tf_list) + len(mc_list) + len(fill_list) + len(essay_list)
    total_pts = data.get("total_points", 100)
    tf_pts = sum(q["pts"] for q in tf_list)
    mc_pts = sum(q["pts"] for q in mc_list)
    fill_pts = sum(q["pts"] for q in fill_list)
    essay_pts = sum(q["pts"] for q in essay_list)
    obj_pts = tf_pts + mc_pts + fill_pts
    multi_n = sum(1 for q in mc_list if q.get("multi"))
    single_n = len(mc_list) - multi_n

    # Build K-point coverage matrix
    kp_map = {kp["id"]: {"name": kp["name"], "tf": [], "mc": [], "fill": [], "essay": []} for kp in kps}
    for i, q in enumerate(tf_list, 1):
        if q["k"] in kp_map:
            kp_map[q["k"]]["tf"].append(f"Q{i}")
    offset_mc = len(tf_list)
    for i, q in enumerate(mc_list, offset_mc + 1):
        if q["k"] in kp_map:
            tag = "多选" if q.get("multi") else "单选"
            kp_map[q["k"]]["mc"].append(f"Q{i}({tag})")
    offset_fill = offset_mc + len(mc_list)
    for i, q in enumerate(fill_list, offset_fill + 1):
        if q["k"] in kp_map:
            kp_map[q["k"]]["fill"].append(f"Q{i}")
    offset_essay = offset_fill + len(fill_list)
    for i, q in enumerate(essay_list, offset_essay + 1):
        ks_in_q = set(q.get("ks", [])) | {r["k"] for r in q.get("rubric", [])}
        for k in ks_in_q:
            if k in kp_map:
                kp_map[k]["essay"].append(f"Q{i}")

    matrix_rows = []
    for kp in kps:
        m = kp_map[kp["id"]]
        cnt = len(m["tf"]) + len(m["mc"]) + len(m["fill"]) + len(m["essay"])
        matrix_rows.append(
            f'<tr>'
            f'<td style="font-weight:700">{html.escape(kp["id"])} {html.escape(kp["name"])}</td>'
            f'<td class="tb-mono">{", ".join(m["tf"]) or "—"}</td>'
            f'<td class="tb-mono">{", ".join(m["mc"]) or "—"}</td>'
            f'<td class="tb-mono">{", ".join(m["fill"]) or "—"}</td>'
            f'<td class="tb-mono">{", ".join(m["essay"]) or "—"}</td>'
            f'<td class="tb-success" style="font-weight:700">{cnt} 遍 ✓</td>'
            f'</tr>'
        )

    parts = []
    # Header + Matrix card
    heading = data["title"] if is_exam else f'{data["section"]} 同步全知识点习题集'
    parts.append(f"""
    <section class="tb-card">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:14px;">
        <div>
          <h2 style="margin-bottom:4px;">{html.escape(heading)}（共 {total_q} 题 · 满分 {total_pts} 分）</h2>
          <div class="tb-xs tb-muted">卷面结构：判断（{len(tf_list)}题 · {tf_pts}分）＋ 选择（{single_n}单选/{multi_n}多选 · {mc_pts}分）＋ 填空（{len(fill_list)}题 · {fill_pts}分）＋ 解答（{len(essay_list)}题 · {essay_pts}分）</div>
        </div>
        <div class="no-print" style="display:flex;flex-wrap:wrap;gap:8px;">
          <button type="button" class="tb-btn tb-btn-sm" onclick="tbFillDemo()">填入示范答卷</button>
          <button type="button" class="tb-btn tb-btn-sm" onclick="tbResetQuiz()">清空重做</button>
          <button type="button" class="tb-btn tb-btn-sm tint-primary tb-primary" onclick="tbUnlockSolutions()">直接预览图文解析</button>
          {"<button type='button' class='tb-btn tb-btn-sm' onclick='window.print()'>🖨️ 打印试卷</button>" if is_exam else ""}
        </div>
      </div>
      <div class="tb-table-wrap">
        <table class="tb-table">
          <thead>
            <tr><th>核心考点</th><th>判断题</th><th>选择题</th><th>填空题</th><th>综合解答题</th><th>覆盖频次</th></tr>
          </thead>
          <tbody>{"".join(matrix_rows)}</tbody>
        </table>
      </div>
    </section>""")

    # 1. TF
    tf_cards = []
    for idx, q in enumerate(tf_list, 1):
        tf_cards.append(f"""
        <div class="tb-q-card">
          <div class="tb-small" style="font-weight:600;">{idx}. （{q["pts"]}分）<span class="tb-badge tint-muted">{html.escape(q["k"])}</span> {html.escape(q["text"])}</div>
          <div class="tb-grid-2" id="opts-{q["id"]}">
            <button type="button" class="tb-q-opt" data-val="T" onclick="tbPickTF('{q["id"]}','T')">✓ 正确</button>
            <button type="button" class="tb-q-opt" data-val="F" onclick="tbPickTF('{q["id"]}','F')">✗ 错误</button>
          </div>
          <div id="fb-{q["id"]}" class="tb-fb tb-hidden"></div>
        </div>""")
    parts.append(f"""
    <section class="tb-card">
      <div class="tb-section-divider">
        <h2 style="margin:0;">第一大题：判断题（共 {len(tf_list)} 题，共 {tf_pts} 分）</h2>
        <span class="tb-xs tb-muted">概念扫雷 · 第 1 遍覆盖</span>
      </div>
      <div class="tb-grid-2">{"".join(tf_cards)}</div>
    </section>""")

    # 2. MC
    mc_cards = []
    for idx, q in enumerate(mc_list, offset_mc + 1):
        qtype = "多选 · 全对得分" if q.get("multi") else "单选"
        svg_html = f'<div class="tb-figure">{q["svg"]}</div>' if q.get("svg") else ""
        opts_html = "".join(
            f'<button type="button" class="tb-q-opt" data-val="{html.escape(o["v"])}" onclick="tbPickMC(\'{q["id"]}\',\'{html.escape(o["v"])}\',{"true" if q.get("multi") else "false"})">{html.escape(o["t"])}</button>'
            for o in q["opts"]
        )
        grid_cls = "tb-grid-2" if q.get("svg") else ""
        mc_cards.append(f"""
        <div class="tb-q-card">
          <div class="tb-small" style="font-weight:600;">{idx}. （{qtype} · {q["pts"]}分）<span class="tb-badge tint-muted">{html.escape(q["k"])}</span> {html.escape(q["text"])}</div>
          {svg_html}
          <div class="{grid_cls}" style="display:grid;gap:8px;" id="opts-{q["id"]}">{opts_html}</div>
          <div id="fb-{q["id"]}" class="tb-fb tb-hidden"></div>
        </div>""")
    parts.append(f"""
    <section class="tb-card">
      <div class="tb-section-divider">
        <h2 style="margin:0;">第二大题：选择题（共 {len(mc_list)} 题，共 {mc_pts} 分 ｜ {single_n} 单选 + {multi_n} 多选）</h2>
        <span class="tb-xs tb-muted">深化辨析与看图识态 · 第 2 遍覆盖</span>
      </div>
      <div style="display:flex;flex-direction:column;gap:14px;">{"".join(mc_cards)}</div>
    </section>""")

    # 3. Fill
    fill_cards = []
    for idx, q in enumerate(fill_list, offset_fill + 1):
        inputs_html = "".join(
            f'<input id="in-{q["id"]}-{bi}" type="text" class="tb-input tb-mono" placeholder="{html.escape(b["ph"])}" />'
            for bi, b in enumerate(q["blanks"])
        )
        fill_cards.append(f"""
        <div class="tb-q-card">
          <div class="tb-small" style="font-weight:600;">{idx}. （{q["pts"]}分）<span class="tb-badge tint-muted">{html.escape(q["k"])}</span> {html.escape(q["prompt"])}</div>
          <div class="tb-grid-2">{inputs_html}</div>
          <div id="fb-{q["id"]}" class="tb-fb tb-hidden"></div>
        </div>""")
    parts.append(f"""
    <section class="tb-card">
      <div class="tb-section-divider">
        <h2 style="margin:0;">第三大题：填空题（共 {len(fill_list)} 题，共 {fill_pts} 分）</h2>
        <span class="tb-xs tb-muted">精确概念与数值计算 · 第 3 遍覆盖</span>
      </div>
      <div class="tb-grid-2">{"".join(fill_cards)}</div>
    </section>""")

    # 4. Essay
    essay_cards = []
    for idx, q in enumerate(essay_list, offset_essay + 1):
        svg_html = f'<div class="tb-figure">{q["svg"]}</div>' if q.get("svg") else ""
        ks_tag = " + ".join(q.get("ks", []))
        rubric_rows = "".join(
            f'<label class="tb-rubric-row"><input type="checkbox" id="{r["id"]}" onchange="tbToggleRubric(\'{r["id"]}\')" /><span>{html.escape(r["label"])}</span></label>'
            for r in q["rubric"]
        )
        essay_cards.append(f"""
        <div class="tb-q-card">
          <div style="font-weight:700;" class="tb-primary">{idx}. {html.escape(q["title"])}（{q["pts"]}分）<span class="tb-badge tint-muted">{html.escape(ks_tag)}</span></div>
          <div class="tb-small">{html.escape(q["prompt"])}</div>
          {svg_html}
          <textarea id="ta-{q["id"]}" rows="3" class="tb-textarea" placeholder="在此写下你的完整分析与推演过程（交卷后将展开采分点自评核对表与图文解析）..."></textarea>
          <div id="rubric-{q["id"]}" class="tb-rubric-box tb-hidden">
            <div class="tb-xs tb-primary" style="font-weight:700;">【采分点自评核对表】对照下方图文详解，勾选你答出的得分点（实时汇总至总分）：</div>
            {rubric_rows}
          </div>
        </div>""")
    parts.append(f"""
    <section class="tb-card">
      <div class="tb-section-divider">
        <h2 style="margin:0;">第四大题：综合解答题（共 {len(essay_list)} 题，共 {essay_pts} 分）</h2>
        <span class="tb-xs tb-muted">综合推演与工程设计 · 第 4~5 遍巩固</span>
      </div>
      <div style="display:flex;flex-direction:column;gap:16px;">{"".join(essay_cards)}</div>
    </section>""")

    # Submit & Diagnostics Panel
    parts.append(f"""
    <section class="tb-card no-print">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;">
        <div>
          <div id="tb-score-title" style="font-weight:700;">完成作答后点击右侧「交卷批改」，自动核分客观题并解锁图文详解</div>
          <div class="tb-xs tb-muted">客观题满分 {obj_pts} 分自动判分；解答题满分 {essay_pts} 分按采分点自评实时合算，失分题自动归档错题本。</div>
        </div>
        <button type="button" class="tb-btn tb-btn-primary" onclick="tbGradeAll()">交卷批改并解锁全卷图文详解</button>
      </div>
      <div id="tb-diag-panel" class="tb-hidden" style="margin-top:16px;padding-top:14px;border-top:1px solid var(--card-border);">
        <div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-bottom:12px;">
          <span id="tb-diag-total" class="tb-badge tint-primary tb-primary" style="font-size:14px;padding:5px 12px;">总分：0 / {total_pts}</span>
          <span id="tb-diag-split" class="tb-xs tb-muted"></span>
        </div>
        <div id="tb-diag-bars" class="tb-grid-6"></div>
      </div>
    </section>""")

    # Locked Solution Book
    sol_cards = []
    for sol in data["solutions"]:
        fig_html = ""
        if sol.get("svg"):
            cap = f'<div class="tb-figure-caption">{html.escape(sol["svg_caption"])}</div>' if sol.get("svg_caption") else ""
            fig_html = f'<div class="tb-figure">{cap}{sol["svg"]}</div>'
        sol_cards.append(f"""
        <div class="tb-card">
          <div class="tb-section-divider">
            <h3 style="margin:0;">{html.escape(sol["title"])}</h3>
          </div>
          {fig_html}
          <div class="tb-small">{sol["body_html"]}</div>
        </div>""")

    parts.append(f"""
    <div id="tb-sol-lock" class="tb-lock-box no-print">
      <div style="font-weight:700;margin-bottom:6px;">🔒 《全卷图文详解与采分点讲评》防偷看锁定中</div>
      <div class="tb-xs tb-muted">提交答卷后自动解锁；如需直接检查解析内容，可点击卷首「直接预览图文解析」。</div>
    </div>
    <div id="tb-sol-book" class="tb-hidden" style="display:flex;flex-direction:column;gap:16px;">
      <div class="tb-card tint-primary">
        <h2 style="margin-bottom:4px;" class="tb-primary">🔓 全卷分步图文详解与阅卷采分讲评</h2>
        <div class="tb-xs tb-muted">请逐题核对解题逻辑与解析配图，确认自己遗漏的采分点并回到上方解答题核分框勾选自评。</div>
      </div>
      {"".join(sol_cards)}
    </div>""")

    return "\n".join(parts)


def render_lesson_page(data: dict, syllabus: dict, flat_nav: list) -> str:
    # Find prev/next links
    idx = next((i for i, item in enumerate(flat_nav) if item["id"] == data["id"]), -1)
    prev_item = flat_nav[idx - 1] if idx > 0 else None
    next_item = flat_nav[idx + 1] if 0 <= idx < len(flat_nav) - 1 else None

    ch_obj = next(c for c in syllabus["chapters"] if c["num"] == data["chapter"])
    crumb = f'第 {data["chapter"]} 章 / {data["section"]} 节'

    # Knowledge points overview
    kp_cards = "".join(
        f'<div class="tb-kp-item"><strong class="tb-primary">{html.escape(kp["id"])} {html.escape(kp["name"])}：</strong>{html.escape(kp["summary"])}</div>'
        for kp in data["knowledge_points"]
    )

    # Principle blocks
    pblocks_html = []
    for pb in data["principle_blocks"]:
        fig_html = ""
        if pb.get("svg"):
            cap = f'<div class="tb-figure-caption">{html.escape(pb["svg_caption"])}</div>' if pb.get("svg_caption") else ""
            fig_html = f'<div class="tb-figure">{cap}{pb["svg"]}</div>'
        pblocks_html.append(f"""
        <section class="tb-card">
          <div class="tb-meta-row" style="margin-bottom:10px;padding-bottom:8px;">
            <span class="tb-badge tint-primary tb-primary">{html.escape(pb["badge"])}</span>
            <span class="tb-xs tb-muted">纯中文原理讲解 · 无代码干扰</span>
          </div>
          <h2>{html.escape(pb["title"])}</h2>
          <div>{pb["body_html"]}</div>
          {fig_html}
        </section>""")

    # Code mapping dictionary & card tabs
    cm = data["code_mapping"]
    dict_rows = "".join(
        f'<tr><td style="font-weight:700">{html.escape(r["concept"])}</td><td class="tb-mono">{html.escape(r["symbol"])}</td><td class="tb-mono tb-xs tb-muted">{html.escape(r.get("file",""))}</td><td>{html.escape(r["note"])}</td></tr>'
        for r in cm["dictionary"]
    )
    card_tabs = "".join(
        f'<button type="button" id="code-tab-{i}" class="tb-btn tb-btn-sm" onclick="tbSelectCodeCard({i})">{html.escape(c["tab_label"])}</button>'
        for i, c in enumerate(cm["cards"])
    )

    quiz_html = render_quiz_section_html(data, is_exam=False)

    pager_left = f'<a class="tb-btn" href="../{prev_item["href"]}">← 上一课：{html.escape(prev_item["label"])}</a>' if prev_item else '<span></span>'
    pager_right = f'<a class="tb-btn tb-btn-primary" href="../{next_item["href"]}">下一课：{html.escape(next_item["label"])} →</a>' if next_item else '<span></span>'

    prereq_html = ""
    if data.get("prerequisites"):
        prereq_html = f'<span class="tb-xs tb-muted">前置衔接：{" / ".join(html.escape(x) for x in data["prerequisites"])}</span>'

    body = f"""
    <section class="tb-card">
      <div class="tb-meta-row">
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
          <span class="tb-badge tint-primary tb-primary">{html.escape(ch_obj["volume"])} · 第 {data["chapter"]} 章 · {html.escape(data["section"])} 节</span>
          <span>考频：<strong>{html.escape(data["stars"])}</strong></span>
        </div>
        {prereq_html}
      </div>
      <h1>{html.escape(data["section"])} {html.escape(data["title"])}</h1>
      <p class="tb-muted tb-small">{html.escape(data["subtitle"])}</p>
      <div class="tb-tabs no-print" role="tablist">
        <button type="button" id="tab-btn-principle" class="tb-tab-btn active" onclick="tbSwitchTab('principle')">一、完整原理精讲（纯中文 · 脱码）</button>
        <button type="button" id="tab-btn-sandbox" class="tb-tab-btn" onclick="tbSwitchTab('sandbox')">二、动态推演沙盘（{len(data["sandbox"]["steps"])}步演进）</button>
        <button type="button" id="tab-btn-code" class="tb-tab-btn" onclick="tbSwitchTab('code')">三、进阶源码对照（先释义后见码）</button>
        <button type="button" id="tab-btn-quiz" class="tb-tab-btn" onclick="tbSwitchTab('quiz')">四、同步全覆盖习题与图文详解</button>
      </div>
    </section>

    <div id="panel-principle" style="display:flex;flex-direction:column;gap:18px;">
      <section class="tb-card">
        <div class="tb-section-divider">
          <h2 style="margin:0;">本节核心考点清单（共 {len(data["knowledge_points"])} 个考点 · 习题每点至少考 3~4 遍）</h2>
        </div>
        <div class="tb-grid-3">{kp_cards}</div>
      </section>
      {"".join(pblocks_html)}
      <div style="display:flex;justify-content:flex-end;" class="no-print">
        <button type="button" class="tb-btn tb-btn-primary" onclick="tbSwitchTab('sandbox')">下一步：进入动态推演沙盘 →</button>
      </div>
    </div>

    <div id="panel-sandbox" class="tb-hidden" style="display:flex;flex-direction:column;gap:18px;">
      <section class="tb-card">
        <div class="tb-section-divider" style="flex-wrap:wrap;">
          <div>
            <h2 style="margin:0;">{html.escape(data["sandbox"]["title"])}</h2>
            <div class="tb-xs tb-muted">{html.escape(data["sandbox"]["subtitle"])}</div>
          </div>
          <div style="display:flex;align-items:center;gap:8px;">
            <button type="button" id="sb-prev" class="tb-btn tb-btn-sm" onclick="tbStepDelta(-1)">← 上一步</button>
            <span id="sb-indicator" class="tb-xs tb-mono" style="font-weight:700;"></span>
            <button type="button" id="sb-next" class="tb-btn tb-btn-sm tb-btn-primary" onclick="tbStepDelta(1)">下一步 →</button>
          </div>
        </div>
        <div id="sb-pills" class="tb-step-pills" style="margin-bottom:14px;"></div>
        <div class="tb-callout tint-muted" style="margin-bottom:14px;">
          <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:6px;">
            <span id="sb-badge" class="tb-badge tint-primary tb-primary"></span>
            <strong id="sb-title"></strong>
          </div>
          <div id="sb-desc" class="tb-small"></div>
        </div>
        <div class="tb-sandbox-layout">
          <div class="tb-figure" style="margin:0;">
            <div id="sb-svg"></div>
          </div>
          <div class="tb-sandbox-meta">
            <div id="sb-metrics" class="tb-grid-2"></div>
            <div class="tb-callout tint-muted" style="margin:0;">
              <div id="sb-status" class="tb-xs tb-primary" style="font-weight:700;margin-bottom:6px;"></div>
              <div class="tb-xs" style="font-weight:700;margin-bottom:4px;">本步推演要点（纯中文逻辑）：</div>
              <ul id="sb-points" class="tb-xs" style="margin:0;padding-left:18px;"></ul>
            </div>
          </div>
        </div>
        <div style="display:flex;justify-content:flex-end;margin-top:14px;" class="no-print">
          <button type="button" class="tb-btn tb-btn-primary" onclick="tbSwitchTab('code')">下一步：查看“先释义后见码”源码对照 →</button>
        </div>
      </section>
    </div>

    <div id="panel-code" class="tb-hidden" style="display:flex;flex-direction:column;gap:18px;">
      <section class="tb-card">
        <div class="tb-section-divider">
          <h2 style="margin:0;">进阶源码对照：把学懂的运行时与调度原理映射到真实开源源码</h2>
        </div>
        <p class="tb-small tb-muted">{html.escape(cm["intro"])}</p>
        <h3>第一步：中文概念 ↔ CUDA / 开源昇腾 CANN / PyTorch / SGLang 源码速查词典</h3>
        <div class="tb-table-wrap">
          <table class="tb-table">
            <thead><tr><th>中文核心概念</th><th>源码类 / 函数 / 结构体标识</th><th>仓库路径</th><th>职责说明</th></tr></thead>
            <tbody>{dict_rows}</tbody>
          </table>
        </div>
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin:18px 0 10px;">
          <h3 style="margin:0;">第二步：核心控制面与调度源码逐行精读（先读中文设计，再看注释源码）</h3>
          <div style="display:flex;flex-wrap:wrap;gap:6px;">{card_tabs}</div>
        </div>
        <div id="code-card-explain" class="tb-callout tint-primary tb-small"></div>
        <div style="border:1px solid var(--border);border-radius:9px;padding:12px;background:var(--code-bg);">
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;padding-bottom:8px;margin-bottom:8px;border-bottom:1px solid var(--card-border);font-size:12px;">
            <strong id="code-card-title"></strong>
            <span id="code-card-file" class="tb-mono tb-muted"></span>
          </div>
          <pre id="code-card-pre" style="border:none;padding:0;background:transparent;"></pre>
        </div>
        <div style="display:flex;justify-content:flex-end;margin-top:14px;" class="no-print">
          <button type="button" class="tb-btn tb-btn-primary" onclick="tbSwitchTab('quiz')">进入本节全覆盖同步习题集 →</button>
        </div>
      </section>
    </div>

    <div id="panel-quiz" class="tb-hidden" style="display:flex;flex-direction:column;gap:18px;">
      {quiz_html}
    </div>

    <nav class="tb-pager no-print" aria-label="上一课下一课导航">
      {pager_left}
      {pager_right}
    </nav>
    """

    # Slim JSON passed to client JS (sandbox + code_mapping + quiz + metadata, excluding large principle_blocks HTML already rendered statically)
    client_data = {
        "id": data["id"],
        "section": data["section"],
        "title": data["title"],
        "total_points": 100,
        "knowledge_points": data["knowledge_points"],
        "sandbox": data["sandbox"],
        "code_mapping": {"cards": cm["cards"]},
        "quiz": data["quiz"],
    }
    return render_shell(
        title=f'{data["section"]} {data["title"]}',
        crumb=crumb,
        active_id=data["id"],
        page_mode="lesson",
        prefix="../",
        syllabus=syllabus,
        body_html=body,
        page_data_json=json.dumps(client_data, ensure_ascii=False),
    )


def render_exam_page(data: dict, syllabus: dict, flat_nav: list) -> str:
    idx = next((i for i, item in enumerate(flat_nav) if item["id"] == data["id"]), -1)
    prev_item = flat_nav[idx - 1] if idx > 0 else None
    next_item = flat_nav[idx + 1] if 0 <= idx < len(flat_nav) - 1 else None
    pager_left = f'<a class="tb-btn" href="../{prev_item["href"]}">← 返回：{html.escape(prev_item["label"])}</a>' if prev_item else '<span></span>'
    pager_right = f'<a class="tb-btn tb-btn-primary" href="../{next_item["href"]}">继续学习：{html.escape(next_item["label"])} →</a>' if next_item else '<a class="tb-btn tb-btn-primary" href="../index.html">返回全书总目录 →</a>'

    quiz_html = render_quiz_section_html(data, is_exam=True)
    body = f"""
    <section class="tb-card">
      <div class="tb-meta-row">
        <span class="tb-badge tint-warning tb-warning">全真模拟考场 · 满分 {data["total_points"]} 分 · 建议用时 {data["duration_min"]} 分钟</span>
        <span class="tb-xs tb-muted">考查范围：{html.escape(data["scope"])}</span>
      </div>
      <h1>{html.escape(data["title"])}</h1>
      <p class="tb-small tb-muted">{html.escape(data["subtitle"])}</p>
    </section>
    {quiz_html}
    <nav class="tb-pager no-print">
      {pager_left}
      {pager_right}
    </nav>
    """
    client_data = {
        "id": data["id"],
        "title": data["title"],
        "total_points": data["total_points"],
        "knowledge_points": data["knowledge_points"],
        "quiz": data["quiz"],
    }
    return render_shell(
        title=data["title"],
        crumb=data["title"],
        active_id=data["id"],
        page_mode="exam",
        prefix="../",
        syllabus=syllabus,
        body_html=body,
        page_data_json=json.dumps(client_data, ensure_ascii=False),
    )


def render_home_page(syllabus: dict, stats: dict) -> str:
    vol1_cards = []
    vol2_cards = []
    vol1_lessons = 0
    vol2_lessons = 0
    for ch in syllabus["chapters"]:
        sec_rows = []
        for s in ch["sections"]:
            sec_rows.append(
                f'<a class="tb-ch-link" style="padding:7px 10px;border:1px solid var(--card-border);background:var(--background);" '
                f'data-home-lesson="{s["id"]}" href="chapters/{s["id"]}.html">'
                f'<span><strong>{html.escape(s["sec"])}</strong> {html.escape(s["title"])} <span class="tb-xs tb-muted">({html.escape(s["stars"])})</span></span>'
                f'<span class="home-status tb-badge tint-muted">未开始</span></a>'
            )
        sec_rows.append(
            f'<a class="tb-ch-link exam-link" style="padding:7px 10px;border:1px dashed var(--warning);background:var(--card);" '
            f'data-home-exam="{ch["exam_id"]}" href="exams/{ch["exam_id"]}.html">'
            f'<span><strong>✎ 第 {ch["num"]} 章章节测试卷</strong>（满分 100 分 · 全章综合验收）</span>'
            f'<span class="home-status tb-badge tint-warning tb-warning">待开考</span></a>'
        )
        card = f"""
        <article class="tb-card" style="padding:18px 20px;">
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px;margin-bottom:6px;">
            <h3 style="margin:0;">{html.escape(ch["title"])}</h3>
            <span class="tb-xs tb-muted">{len(ch["sections"])} 讲 ＋ 1 套章节测</span>
          </div>
          <p class="tb-xs tb-muted" style="margin-bottom:12px;">{html.escape(ch["summary"])}</p>
          <div style="display:flex;flex-direction:column;gap:6px;">{"".join(sec_rows)}</div>
        </article>"""
        if ch["volume"] == "上卷":
            vol1_cards.append(card)
            vol1_lessons += len(ch["sections"])
        else:
            vol2_cards.append(card)
            vol2_lessons += len(ch["sections"])

    total_chapters = len(syllabus["chapters"])
    total_lessons = vol1_lessons + vol2_lessons
    total_exams = total_chapters + len(syllabus["major_exams"])

    body = f"""
    <section class="tb-card">
      <div class="tb-meta-row">
        <span class="tb-badge tint-primary tb-primary">中文母语者零基础双平台通关教材 · 100% 离线直开</span>
        <span class="tb-xs tb-muted">锚定 NVIDIA 开源驱动 + 华为开源 CANN Runtime + PyTorch/torch_npu + SGLang（{total_chapters} 章 {total_lessons} 节 + {total_exams} 套试卷 + 动态错题本）</span>
      </div>
      <h1>{html.escape(syllabus["book_title"])}</h1>
      <p class="tb-muted tb-small">{html.escape(syllabus["book_subtitle"])}</p>
      <div class="tb-grid-4" style="margin-top:14px;">
        <div class="tb-metric-box tint-primary">
          <div class="tb-xs tb-muted">全书章节与课时</div>
          <div class="tb-metric-val tb-primary">{total_chapters} 章 · {total_lessons} 节</div>
        </div>
        <div class="tb-metric-box tint-success">
          <div class="tb-xs tb-muted">全书精编总题量</div>
          <div class="tb-metric-val tb-success">{stats["total_questions"]} 题</div>
        </div>
        <div class="tb-metric-box tint-warning">
          <div class="tb-xs tb-muted">已通关课时进度</div>
          <div class="tb-metric-val tb-warning" id="home-done-lessons">0 / {total_lessons}</div>
        </div>
        <div class="tb-metric-box tint-muted">
          <div class="tb-xs tb-muted">已完成考试卷</div>
          <div class="tb-metric-val" id="home-done-exams">0 / {total_exams}</div>
        </div>
      </div>
      <div style="margin-top:14px;">
        <div class="tb-xs tb-muted" style="margin-bottom:5px;">全书综合学习进度（本地浏览器独立记忆，不与 SGLang / CUDA 算子教材冲突）</div>
        <div class="tb-progress-bar"><div class="tb-progress-fill" id="home-progress-fill" style="width:0%"></div></div>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;">
        <a class="tb-btn tb-btn-primary" href="chapters/ch00_01.html">🚀 从第 0 章 0.1 节零基础开讲</a>
        <a class="tb-btn" href="mistake_book.html">📝 打开我的运行时调度高三错题本</a>
      </div>
    </section>

    <section class="tb-card tint-muted">
      <h2 style="margin-bottom:8px;">高三/考研四步闭环学习法</h2>
      <div class="tb-grid-4 tb-xs">
        <div class="tb-kp-item"><strong>1. 纯中文脱码精讲：</strong>零基础先把门铃队列、GPFIFO、Stars SQ/CQ、FFTS+ 与图捕获机制彻底讲懂，不夹杂生硬代码。</div>
        <div class="tb-kp-item"><strong>2. 动态沙盘推演：</strong>用 4~6 步交互演变直观建立通道提交、假依赖规避、异步发射与图刷新状态机直觉。</div>
        <div class="tb-kp-item"><strong>3. 先释义后见码：</strong>学透原理再看五大真实开源仓库（NVIDIA 驱动、CANN Runtime、PyTorch、torch_npu、SGLang）逐行注释源码。</div>
        <div class="tb-kp-item"><strong>4. 每点考 3~5 遍：</strong>判断/单选/多选/填空/解答全题型覆盖，交卷解锁图文详解并自动记入错题本。</div>
      </div>
    </section>

    <h2 style="margin:6px 0 0;">上卷：异构控制面底座与 NVIDIA CUDA 运行时及调度体系（第 0~6 章 · {vol1_lessons} 节）</h2>
    <div style="display:flex;flex-direction:column;gap:14px;">{"".join(vol1_cards)}</div>

    <article class="tb-card tint-warning">
      <a style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;color:var(--foreground);" data-home-exam="exam_midterm" href="exams/exam_midterm.html">
        <div>
          <div style="font-size:17px;font-weight:800;" class="tb-warning">🚩 期中综合模拟考试（满分 150 分 · 建议 120 分钟）</div>
          <div class="tb-xs tb-muted">全面覆盖上卷第 0~6 章全部 {vol1_lessons} 节核心考点，检验异构底层、GSP/Green Context、GPFIFO/Runlist、Hyper-Q、VMM/UVM、CUDA Graph 与 MIG/MPS。</div>
        </div>
        <span class="home-status tb-badge tint-warning tb-warning">进入考场 →</span>
      </a>
    </article>

    <h2 style="margin:6px 0 0;">下卷：开源华为昇腾 CANN 运行时与调度体系及双平台对决（第 7~14 章 · {vol2_lessons} 节）</h2>
    <div style="display:flex;flex-direction:column;gap:14px;">{"".join(vol2_cards)}</div>

    <article class="tb-card tint-primary">
      <a style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;color:var(--foreground);" data-home-exam="exam_final" href="exams/exam_final.html">
        <div>
          <div style="font-size:17px;font-weight:800;" class="tb-primary">🏆 期末综合模拟大考（满分 150 分 · 含跨平台排障与架构压轴设计）</div>
          <div class="tb-xs tb-muted">全书第 0~14 章 {total_lessons} 节双平台综合统考，贯通 CUDA 与开源昇腾 CANN Runtime、Stars SQ/CQ、FFTS+、ACLGraph、NPUQueue、vNPU 与 msprof/Nsys。</div>
        </div>
        <span class="home-status tb-badge tint-primary tb-primary">进入考场 →</span>
      </a>
    </article>
    """
    return render_shell(
        title="全书总目录与学习进度",
        crumb="全书总目录",
        active_id="home",
        page_mode="home",
        prefix="",
        syllabus=syllabus,
        body_html=body,
    )


def render_mistake_book_page(syllabus: dict) -> str:
    body = """
    <section class="tb-card">
      <div class="tb-meta-row">
        <span class="tb-badge tint-error tb-error">高三提分闭环 · 动态错题本</span>
        <span class="tb-xs tb-muted">所有错题本地自动归档 · 连续重做正确 2 次自动销号</span>
      </div>
      <h1>我的 CUDA 与昇腾运行时调度高三错题本</h1>
      <p id="mb-stats" class="tb-small tb-muted">正在加载本地错题统计...</p>
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;margin-top:12px;">
        <div style="display:flex;gap:8px;">
          <button type="button" id="mb-f-active" class="tb-btn tb-btn-sm tb-btn-primary" onclick="tbSetMistakeFilter('active')">待重考错题</button>
          <button type="button" id="mb-f-mastered" class="tb-btn tb-btn-sm" onclick="tbSetMistakeFilter('mastered')">已销号掌握</button>
          <button type="button" id="mb-f-all" class="tb-btn tb-btn-sm" onclick="tbSetMistakeFilter('all')">全部记录</button>
        </div>
        <button type="button" class="tb-btn tb-btn-sm" onclick="tbClearMistakes()">清空错题本</button>
      </div>
    </section>
    <div id="mb-list" style="display:flex;flex-direction:column;gap:14px;"></div>
    """
    return render_shell(
        title="我的运行时调度高三错题本",
        crumb="高三错题本",
        active_id="mistake_book",
        page_mode="mistake_book",
        prefix="",
        syllabus=syllabus,
        body_html=body,
    )


def build_flat_nav(syllabus: dict) -> list:
    nav = []
    for ch in syllabus["chapters"]:
        for sec in ch["sections"]:
            nav.append({"id": sec["id"], "href": f'chapters/{sec["id"]}.html', "label": f'{sec["sec"]} {sec["title"]}'})
        nav.append({"id": ch["exam_id"], "href": f'exams/{ch["exam_id"]}.html', "label": f'第 {ch["num"]} 章测试卷'})
        for me in syllabus["major_exams"]:
            if me["after_chapter"] == ch["num"]:
                nav.append({"id": me["id"], "href": f'exams/{me["id"]}.html', "label": me["title"]})
    return nav


def cmd_validate(paths: list) -> int:
    had_err = False
    for p_str in paths:
        p = Path(p_str)
        if not p.exists():
            print(f"[ERROR] 文件不存在: {p}")
            had_err = True
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[ERROR] JSON 解析失败 ({p}): {e}")
            had_err = True
            continue
        is_exam = "exam_" in p.name or "total_points" in data
        errs = validate_exam_data(data) if is_exam else validate_section_data(data)
        if errs:
            had_err = True
            print(f"[FAIL] {p} ({len(errs)} 个问题):")
            for e in errs:
                print(f"  - {e}")
        else:
            q = data["quiz"]
            q_cnt = len(q["tf"]) + len(q["mc"]) + len(q["fill"]) + len(q["essay"])
            sol_svgs = sum(1 for s in data["solutions"] if s.get("svg"))
            print(f"[PASS] {p.name}: {q_cnt} 题, {sol_svgs} 解析图 ✓")
    return 1 if had_err else 0


def cmd_build(strict_all: bool) -> int:
    syllabus = load_syllabus()
    flat_nav = build_flat_nav(syllabus)
    CHAPTERS_OUT.mkdir(parents=True, exist_ok=True)
    EXAMS_OUT.mkdir(parents=True, exist_ok=True)

    expected_lessons = sum(len(ch["sections"]) for ch in syllabus["chapters"])
    expected_exams = len(syllabus["chapters"]) + len(syllabus["major_exams"])

    all_errors = []
    total_questions = 0
    total_svgs = 0
    built_lessons = 0
    built_exams = 0
    min_kp_hits = 999

    # Build Lessons
    for ch in syllabus["chapters"]:
        for sec in ch["sections"]:
            jp = SECTIONS_DIR / f'{sec["id"]}.json'
            if not jp.exists():
                if strict_all:
                    all_errors.append(f"缺少课时数据文件: {jp}")
                continue
            data = json.loads(jp.read_text(encoding="utf-8"))
            errs = validate_section_data(data)
            if errs:
                all_errors.extend(f"{jp.name}: {e}" for e in errs)
                continue
            out_html = render_lesson_page(data, syllabus, flat_nav)
            (CHAPTERS_OUT / f'{sec["id"]}.html').write_text(out_html, encoding="utf-8")
            built_lessons += 1
            q = data["quiz"]
            total_questions += len(q["tf"]) + len(q["mc"]) + len(q["fill"]) + len(q["essay"])
            total_svgs += (
                sum(1 for pb in data["principle_blocks"] if pb.get("svg"))
                + len(data["sandbox"]["steps"])
                + sum(1 for x in q["mc"] if x.get("svg"))
                + sum(1 for x in q["essay"] if x.get("svg"))
                + sum(1 for s in data["solutions"] if s.get("svg"))
            )
            # Track minimum KP hits
            kp_ids = {kp["id"] for kp in data["knowledge_points"]}
            hits = {k: set() for k in kp_ids}
            for x in q["tf"] + q["mc"] + q["fill"]:
                hits[x["k"]].add(x["id"])
            for x in q["essay"]:
                for k in set(x.get("ks", [])) | {r["k"] for r in x["rubric"]}:
                    if k in hits:
                        hits[k].add(x["id"])
            min_kp_hits = min(min_kp_hits, min(len(v) for v in hits.values()))

    # Build Chapter + Major Exams
    exam_ids = [ch["exam_id"] for ch in syllabus["chapters"]] + [m["id"] for m in syllabus["major_exams"]]
    for eid in exam_ids:
        jp = EXAMS_DIR / f"{eid}.json"
        if not jp.exists():
            if strict_all:
                all_errors.append(f"缺少试卷数据文件: {jp}")
            continue
        data = json.loads(jp.read_text(encoding="utf-8"))
        errs = validate_exam_data(data)
        if errs:
            all_errors.extend(f"{jp.name}: {e}" for e in errs)
            continue
        out_html = render_exam_page(data, syllabus, flat_nav)
        (EXAMS_OUT / f"{eid}.html").write_text(out_html, encoding="utf-8")
        built_exams += 1
        q = data["quiz"]
        total_questions += len(q["tf"]) + len(q["mc"]) + len(q["fill"]) + len(q["essay"])
        total_svgs += (
            sum(1 for x in q["mc"] if x.get("svg"))
            + sum(1 for x in q["essay"] if x.get("svg"))
            + sum(1 for s in data["solutions"] if s.get("svg"))
        )

    if all_errors:
        print(f"[BUILD FAILED] 发现 {len(all_errors)} 个错误:")
        for e in all_errors[:40]:
            print("  -", e)
        if len(all_errors) > 40:
            print(f"  ... 其余 {len(all_errors) - 40} 个错误省略")
        return 1

    stats = {"total_questions": total_questions, "total_svgs": total_svgs}
    (REPO_ROOT / "index.html").write_text(render_home_page(syllabus, stats), encoding="utf-8")
    (REPO_ROOT / "mistake_book.html").write_text(render_mistake_book_page(syllabus), encoding="utf-8")

    print("=" * 64)
    print(f"[BUILD OK] 成功生成全站 HTML！")
    print(f"  - 课时页面: {built_lessons} / {expected_lessons}")
    print(f"  - 考试试卷: {built_exams} / {expected_exams}")
    print(f"  - 门户/错题本: 2 (index.html, mistake_book.html)")
    print(f"  - 累计 HTML 页面总数: {built_lessons + built_exams + 2}")
    print(f"  - 累计精编习题总数: {total_questions} 题")
    print(f"  - 累计原生 SVG 图解总数: {total_svgs} 张")
    if built_lessons:
        print(f"  - 单节最低单考点考察频次: {min_kp_hits} 遍（要求 >= 3 遍）")
    print("=" * 64)
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", nargs="+", help="校验一个或多个 JSON 数据文件")
    parser.add_argument("--build", action="store_true", help="构建全部 HTML 页面")
    parser.add_argument("--strict-all", action="store_true", help="要求全部课时与试卷齐全且零错误")
    args = parser.parse_args()

    if args.validate:
        sys.exit(cmd_validate(args.validate))
    if args.build:
        sys.exit(cmd_build(args.strict_all))
    parser.print_help()


if __name__ == "__main__":
    main()
