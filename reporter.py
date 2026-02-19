import os
import re
from datetime import date

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


# ── ASCII positioning map ────────────────────────────────────────────────────

def _build_grid_lines(analysis: dict) -> tuple[list[str], list[tuple[str, str]]]:
    axes = analysis.get("positioning_axes", {})
    x_axis = axes.get("x_axis", "← → Axis X")
    y_axis = axes.get("y_axis", "↑ ↓ Axis Y")
    positions = analysis.get("protocol_positions", [])

    x_parts = x_axis.split("←")
    x_left = x_parts[0].strip() if len(x_parts) > 1 else "Left"
    x_right_parts = x_axis.split("→")
    x_right = x_right_parts[-1].strip() if len(x_right_parts) > 1 else "Right"
    y_parts = y_axis.split("↑")
    y_top = y_parts[-1].strip() if len(y_parts) > 1 else "Top"
    y_parts2 = y_axis.split("↓")
    y_bottom = y_parts2[-1].strip() if len(y_parts2) > 1 else "Bottom"

    size = 11
    grid = [["·" for _ in range(size)] for _ in range(size)]
    placed = []
    for p in positions:
        name = p.get("name", "")
        x = max(-5, min(5, int(p.get("x", 0))))
        y = max(-5, min(5, int(p.get("y", 0))))
        col = x + 5
        row = 5 - y
        label = name[:2].upper()
        grid[row][col] = label
        placed.append((name, label))

    lines = []
    lines.append(f"         {y_top[:14]:^14}")
    lines.append(f"               ▲")
    lines.append(f"               |")
    for i, row in enumerate(grid):
        if i == 5:
            prefix = f"{x_left[:8]:>8} ──"
            suffix = f"──► {x_right}"
        else:
            prefix = "           "
            suffix = ""
        row_str = "  ".join(f"{cell:2}" for cell in row)
        lines.append(f"{prefix}  {row_str}  {suffix}")
    lines.append(f"               |")
    lines.append(f"               ▼")
    lines.append(f"         {y_bottom[:14]:^14}")
    return lines, placed


def _build_ascii_map(analysis: dict) -> str:
    grid_lines, placed = _build_grid_lines(analysis)
    lines = ["```"]
    lines += grid_lines
    lines += ["```", ""]
    if placed:
        lines.append("**Key:**")
        for name, label in placed:
            lines.append(f"- `{label}` = {name}")
    return "\n".join(lines)


# ── Markdown report ──────────────────────────────────────────────────────────

def format_report(your_protocol_name: str, analysis: dict) -> str:
    today = date.today().isoformat()
    s = []

    s.append(f"# Protocol Positioning Matrix — {your_protocol_name}")
    s.append(f"*Generated: {today} · Confidential*\n")

    # 1. Executive Summary
    s.append("## 1. Executive Summary\n")
    s.append(analysis.get("executive_summary", "_No summary generated._"))
    s.append("")

    # 2. Competitive Intelligence
    s.append("## 2. Competitive Intelligence\n")
    protocols = analysis.get("protocols", [])
    if protocols:
        s.append("| Protocol | Narrative | Archetype | Owns | Exploitable Weakness | Credibility |")
        s.append("|---|---|---|---|---|---|")
        for p in protocols:
            name = p.get("name", "")
            narrative = p.get("actual_narrative", "").replace("|", "\\|")
            archetype = p.get("archetype", "")
            territory = p.get("claimed_territory", "").replace("|", "\\|")
            weakness = p.get("exploitable_weakness", "").replace("|", "\\|")
            cred = p.get("narrative_credibility", "—")
            s.append(f"| **{name}** | {narrative} | {archetype} | {territory} | {weakness} | {cred}/10 |")
    s.append("")

    s.append("### Competitive Dynamics\n")
    s.append(analysis.get("competitive_dynamics", ""))
    s.append("")

    s.append("### Crowded Territory\n")
    for t in analysis.get("crowded_territory", []):
        s.append(f"- {t}")
    s.append("")

    # 3. Positioning Map
    s.append("## 3. Positioning Map\n")
    s.append(_build_ascii_map(analysis))
    s.append("")

    # 4. White Space
    s.append("## 4. White Space Opportunity\n")
    ws = analysis.get("white_space", {})
    if isinstance(ws, dict):
        s.append(f"**Underserved Audience:** {ws.get('underserved_audience', '')}")
        s.append(f"\n**Unmet Need:** {ws.get('unmet_need', '')}")
        s.append(f"\n**Emotional Territory:** {ws.get('emotional_territory', '')}")
        s.append(f"\n**Why It's Unclaimed:** {ws.get('why_unclaimed', '')}")
    else:
        s.append(str(ws))
    s.append("")

    # 5. Positioning Options
    s.append("## 5. Positioning Options\n")
    for opt in analysis.get("positioning_options", []):
        s.append(f"### Option: {opt.get('name', '')}")
        s.append(f"**Archetype:** {opt.get('archetype', '')}  ")
        s.append(f"**Core Claim:** {opt.get('core_claim', '')}  ")
        s.append(f"**Why It Works:** {opt.get('rationale', '')}  ")
        s.append(f"**Risk:** {opt.get('risk', '')}")
        s.append("")

    s.append(f"> **Recommended:** {analysis.get('recommended_option', '')}")
    s.append("")

    # 6. Positioning Framework
    s.append("## 6. Positioning Framework\n")
    pf = analysis.get("positioning_framework", {})
    if isinstance(pf, dict):
        s.append(f"| | |")
        s.append(f"|---|---|")
        s.append(f"| **Target** | {pf.get('target', '').replace('|', chr(124))} |")
        s.append(f"| **Insight** | {pf.get('insight', '').replace('|', chr(124))} |")
        s.append(f"| **Claim** | {pf.get('claim', '').replace('|', chr(124))} |")
        s.append(f"| **Proof** | {pf.get('proof', '').replace('|', chr(124))} |")
        s.append(f"| **Enemy** | {pf.get('enemy', '').replace('|', chr(124))} |")
    s.append("")

    # 7. Narrative Archetype
    s.append("## 7. Narrative Archetype\n")
    na = analysis.get("narrative_archetype", {})
    if isinstance(na, dict):
        s.append(f"**{na.get('chosen', '')}** — {na.get('rationale', '')}\n")
        s.append("**How to embody it:**")
        for item in na.get("how_to_embody", []):
            s.append(f"- {item}")
    s.append("")

    # 8. Message Ladder
    s.append("## 8. Message Ladder\n")
    ml = analysis.get("message_ladder", {})
    if isinstance(ml, dict):
        s.append(f"| Level | Message |")
        s.append(f"|---|---|")
        s.append(f"| **Core Belief** | {ml.get('core_belief', '')} |")
        s.append(f"| **Category Claim** | {ml.get('category_claim', '')} |")
        s.append(f"| **Differentiator** | {ml.get('differentiator', '')} |")
        s.append(f"| **Proof Point** | {ml.get('proof_point', '')} |")
        s.append(f"| **CTA** | {ml.get('cta', '')} |")
    s.append("")

    # 9. Audience Messages
    s.append("## 9. Audience-Specific Messages\n")
    for am in analysis.get("audience_messages", []):
        s.append(f"### {am.get('audience', '')}")
        s.append(f"**Hook:** {am.get('hook', '')}  ")
        s.append(f"**Key Message:** {am.get('key_message', '')}  ")
        s.append(f"**Proof:** {am.get('proof', '')}  ")
        s.append(f"**CTA:** {am.get('cta', '')}")
        s.append("")

    # 10. Copy Examples
    s.append("## 10. Copy Examples\n")
    ce = analysis.get("copy_examples", {})
    if isinstance(ce, dict):
        for key in ["tweet_1", "tweet_2", "tweet_3"]:
            if ce.get(key):
                s.append(f"> {ce[key]}")
                s.append("")
        if ce.get("press_release_lede"):
            s.append(f"**Press Release Lede:**  ")
            s.append(ce["press_release_lede"])
    s.append("")

    # 11. Narrative Stress Test
    s.append("## 11. Narrative Stress Test\n")
    for st in analysis.get("narrative_stress_test", []):
        s.append(f"**Objection:** {st.get('objection', '')}  ")
        s.append(f"**Response:** {st.get('response', '')}")
        s.append("")

    # 12. 30-Day Sprint
    s.append("## 12. 30-Day Narrative Sprint\n")
    for week in analysis.get("thirty_day_sprint", []):
        s.append(f"### Week {week.get('week', '')} — {week.get('focus', '')}")
        for action in week.get("actions", []):
            s.append(f"- [ ] {action}")
        s.append("")

    # 13. Angles to Avoid
    s.append("## 13. Angles to Avoid\n")
    for a in analysis.get("angles_to_avoid", []):
        if isinstance(a, dict):
            s.append(f"- **{a.get('angle', '')}** — {a.get('reason', '')}")
        else:
            s.append(f"- {a}")
    s.append("")

    # 14. Verification & Confidence
    v = analysis.get("verification", {})
    if v:
        confidence = v.get("overall_confidence", "unknown").upper()
        s.append(f"## 14. Verification & Confidence\n")
        s.append(f"**Overall Confidence: {confidence}**  ")
        s.append(v.get("confidence_rationale", ""))
        s.append("")

        checks = v.get("priority_checks", [])
        if checks:
            s.append("### Must Verify Before Using\n")
            for i, c in enumerate(checks, 1):
                s.append(f"{i}. {c}")
            s.append("")

        uncertain = v.get("uncertain_claims", [])
        if uncertain:
            s.append("### Uncertain Claims\n")
            for u in uncertain:
                s.append(f"**{u.get('section', '')}:** {u.get('claim', '')}  ")
                s.append(f"*Issue:* {u.get('issue', '')}  ")
                s.append(f"*Verify by:* {u.get('how_to_verify', '')}")
                s.append("")

        gaps = v.get("data_gaps", [])
        if gaps:
            s.append("### Data Gaps\n")
            for g in gaps:
                s.append(f"- {g}")
            s.append("")

        supported = v.get("well_supported", [])
        if supported:
            s.append("### Well-Supported Sections\n")
            for ws in supported:
                s.append(f"- {ws}")
            s.append("")

    return "\n".join(s)


# ── Word document ─────────────────────────────────────────────────────────────

def _set_cell_bg(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _heading_color(para, hex_color: str = "1a1a2e"):
    for run in para.runs:
        run.font.color.rgb = RGBColor.from_string(hex_color)


def _tight(para, space_after: int = 6):
    """Remove excessive paragraph spacing."""
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.space_after = Pt(space_after)
    return para


def _kill_table_gap(table):
    """Word auto-inserts an empty paragraph after every table. Zero its spacing."""
    tbl = table._tbl
    next_elem = tbl.getnext()
    if next_elem is not None:
        pPr = next_elem.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            next_elem.insert(0, pPr)
        spacing = pPr.find(qn("w:spacing"))
        if spacing is None:
            spacing = OxmlElement("w:spacing")
            pPr.append(spacing)
        spacing.set(qn("w:before"), "0")
        spacing.set(qn("w:after"), "0")


def save_docx(your_protocol_name: str, analysis: dict, reports_dir: str, slug: str, today: str) -> str:
    doc = Document()

    # Kill default Normal style spacing
    normal = doc.styles["Normal"]
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4)

    # Kill heading style spacing
    for level in range(1, 4):
        style_name = f"Heading {level}"
        try:
            hs = doc.styles[style_name]
            hs.paragraph_format.space_before = Pt(10 if level == 1 else 6)
            hs.paragraph_format.space_after = Pt(3)
            hs.paragraph_format.page_break_before = False
            hs.paragraph_format.keep_with_next = False
        except Exception:
            pass

    # Page margins
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.2)
        section.right_margin = Inches(1.2)

    # ── Cover page ──────────────────────────────────────────────────────────
    for _ in range(6):
        _tight(doc.add_paragraph(), 0)

    cover_title = doc.add_paragraph()
    cover_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _tight(cover_title, 4)
    run = cover_title.add_run("PROTOCOL POSITIONING MATRIX")
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

    cover_name = doc.add_paragraph()
    cover_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _tight(cover_name, 8)
    run2 = cover_name.add_run(your_protocol_name)
    run2.bold = True
    run2.font.size = Pt(32)
    run2.font.color.rgb = RGBColor(0x4a, 0x90, 0xd9)

    cover_date = doc.add_paragraph()
    cover_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _tight(cover_date, 0)
    run3 = cover_date.add_run(f"Generated: {today}  ·  Confidential")
    run3.font.size = Pt(11)
    run3.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.add_page_break()

    # ── Helpers ─────────────────────────────────────────────────────────────
    def h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.page_break_before = False
        p.paragraph_format.keep_with_next = False
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)
        return p

    def h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.page_break_before = False
        p.paragraph_format.keep_with_next = False
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(0x2c, 0x3e, 0x50)
        return p

    def body(text, space_after=4):
        p = doc.add_paragraph(text)
        _tight(p, space_after)
        return p

    def tight_table_cell(cell, font_size=9, bold=False, color=None, bg=None):
        if bg:
            _set_cell_bg(cell, bg)
        for para in cell.paragraphs:
            _tight(para, 2)
            for run in para.runs:
                run.font.size = Pt(font_size)
                if bold:
                    run.bold = True
                if color:
                    run.font.color.rgb = color

    # ── 1. Executive Summary ────────────────────────────────────────────────
    h1("1. Executive Summary")
    body(analysis.get("executive_summary", ""), space_after=8)

    # ── 2. Competitive Intelligence ─────────────────────────────────────────
    h1("2. Competitive Intelligence")
    protocols = analysis.get("protocols", [])
    if protocols:
        cols = ["Protocol", "Narrative", "Archetype", "Owns", "Exploitable Weakness", "Score"]
        table = doc.add_table(rows=1, cols=len(cols))
        table.style = "Table Grid"
        hdr_cells = table.rows[0].cells
        for i, col in enumerate(cols):
            hdr_cells[i].text = col
            tight_table_cell(hdr_cells[i], font_size=9, bold=True,
                             color=RGBColor(0xFF, 0xFF, 0xFF), bg="1a1a2e")
        for p in protocols:
            row_cells = table.add_row().cells
            row_cells[0].text = p.get("name", "")
            row_cells[1].text = p.get("actual_narrative", "")
            row_cells[2].text = p.get("archetype", "")
            row_cells[3].text = p.get("claimed_territory", "")
            row_cells[4].text = p.get("exploitable_weakness", "")
            row_cells[5].text = f"{p.get('narrative_credibility', '—')}/10"
            for cell in row_cells:
                tight_table_cell(cell, font_size=9)
        _kill_table_gap(table)

    h2("Competitive Dynamics")
    body(analysis.get("competitive_dynamics", ""), space_after=4)
    h2("Crowded Territory")
    for t in analysis.get("crowded_territory", []):
        _tight(doc.add_paragraph(t, style="List Bullet"), 2)
    doc.add_page_break()

    # ── 3. Positioning Map ──────────────────────────────────────────────────
    h1("3. Positioning Map")
    grid_lines, placed = _build_grid_lines(analysis)
    map_para = doc.add_paragraph("\n".join(grid_lines))
    _tight(map_para, 4)
    for run in map_para.runs:
        run.font.name = "Courier New"
        run.font.size = Pt(8)
    if placed:
        h2("Key")
        for name, label in placed:
            _tight(doc.add_paragraph(f"{label}  =  {name}", style="List Bullet"), 2)

    # ── 4. White Space ──────────────────────────────────────────────────────
    h1("4. White Space Opportunity")
    ws = analysis.get("white_space", {})
    if isinstance(ws, dict):
        table = doc.add_table(rows=4, cols=2)
        table.style = "Table Grid"
        fields = [
            ("Underserved Audience", ws.get("underserved_audience", "")),
            ("Unmet Need", ws.get("unmet_need", "")),
            ("Emotional Territory", ws.get("emotional_territory", "")),
            ("Why It's Unclaimed", ws.get("why_unclaimed", "")),
        ]
        for i, (label, value) in enumerate(fields):
            cells = table.rows[i].cells
            cells[0].text = label
            tight_table_cell(cells[0], font_size=9, bold=True, bg="eaf0fb")
            cells[1].text = value
            tight_table_cell(cells[1], font_size=9)
        _kill_table_gap(table)
    doc.add_page_break()

    # ── 5. Positioning Options ───────────────────────────────────────────────
    h1("5. Positioning Options")
    for opt in analysis.get("positioning_options", []):
        h2(f"Option: {opt.get('name', '')}")
        table = doc.add_table(rows=4, cols=2)
        table.style = "Table Grid"
        rows_data = [
            ("Archetype", opt.get("archetype", "")),
            ("Core Claim", opt.get("core_claim", "")),
            ("Why It Works", opt.get("rationale", "")),
            ("Risk", opt.get("risk", "")),
        ]
        for i, (label, val) in enumerate(rows_data):
            cells = table.rows[i].cells
            cells[0].text = label
            tight_table_cell(cells[0], font_size=9, bold=True, bg="f5f5f5")
            cells[1].text = val
            tight_table_cell(cells[1], font_size=9)
        _kill_table_gap(table)

    rec_para = doc.add_paragraph()
    _tight(rec_para, 0)
    rec_para.paragraph_format.space_before = Pt(8)
    rec_run = rec_para.add_run(f"Recommended: {analysis.get('recommended_option', '')}")
    rec_run.bold = True
    rec_run.font.size = Pt(11)
    rec_run.font.color.rgb = RGBColor(0x4a, 0x90, 0xd9)
    doc.add_page_break()

    # ── 6. Positioning Framework ─────────────────────────────────────────────
    h1("6. Positioning Framework")
    pf = analysis.get("positioning_framework", {})
    if isinstance(pf, dict):
        table = doc.add_table(rows=5, cols=2)
        table.style = "Table Grid"
        fields = [
            ("Target", pf.get("target", "")),
            ("Insight", pf.get("insight", "")),
            ("Claim", pf.get("claim", "")),
            ("Proof", pf.get("proof", "")),
            ("Enemy", pf.get("enemy", "")),
        ]
        for i, (label, value) in enumerate(fields):
            cells = table.rows[i].cells
            cells[0].text = label
            tight_table_cell(cells[0], font_size=10, bold=True,
                             color=RGBColor(0xFF, 0xFF, 0xFF), bg="1a1a2e")
            cells[1].text = value
            tight_table_cell(cells[1], font_size=10)
        _kill_table_gap(table)
    doc.add_page_break()

    # ── 7. Narrative Archetype ───────────────────────────────────────────────
    h1("7. Narrative Archetype")
    na = analysis.get("narrative_archetype", {})
    if isinstance(na, dict):
        archetype_para = doc.add_paragraph()
        _tight(archetype_para, 3)
        ar = archetype_para.add_run(na.get("chosen", ""))
        ar.bold = True
        ar.font.size = Pt(14)
        ar.font.color.rgb = RGBColor(0x4a, 0x90, 0xd9)
        body(na.get("rationale", ""), space_after=4)
        h2("How to Embody It")
        for item in na.get("how_to_embody", []):
            _tight(doc.add_paragraph(item, style="List Bullet"), 2)

    # ── 8. Message Ladder ────────────────────────────────────────────────────
    h1("8. Message Ladder")
    ml = analysis.get("message_ladder", {})
    if isinstance(ml, dict):
        table = doc.add_table(rows=5, cols=2)
        table.style = "Table Grid"
        bg_colors = ["1a1a2e", "2c3e50", "34495e", "4a6274", "5d7a8a"]
        fields = [
            ("Core Belief", ml.get("core_belief", "")),
            ("Category Claim", ml.get("category_claim", "")),
            ("Differentiator", ml.get("differentiator", "")),
            ("Proof Point", ml.get("proof_point", "")),
            ("CTA", ml.get("cta", "")),
        ]
        for i, (label, value) in enumerate(fields):
            cells = table.rows[i].cells
            cells[0].text = label
            tight_table_cell(cells[0], font_size=9, bold=True,
                             color=RGBColor(0xFF, 0xFF, 0xFF), bg=bg_colors[i])
            cells[1].text = value
            tight_table_cell(cells[1], font_size=10)
        _kill_table_gap(table)
    doc.add_page_break()

    # ── 9. Audience Messages ─────────────────────────────────────────────────
    h1("9. Audience-Specific Messages")
    for am in analysis.get("audience_messages", []):
        h2(am.get("audience", ""))
        table = doc.add_table(rows=4, cols=2)
        table.style = "Table Grid"
        rows_data = [
            ("Hook", am.get("hook", "")),
            ("Key Message", am.get("key_message", "")),
            ("Proof", am.get("proof", "")),
            ("CTA", am.get("cta", "")),
        ]
        for i, (label, val) in enumerate(rows_data):
            cells = table.rows[i].cells
            cells[0].text = label
            tight_table_cell(cells[0], font_size=9, bold=True, bg="eaf0fb")
            cells[1].text = val
            tight_table_cell(cells[1], font_size=10)
        _kill_table_gap(table)
    doc.add_page_break()

    # ── 10. Copy Examples ────────────────────────────────────────────────────
    h1("10. Copy Examples")
    ce = analysis.get("copy_examples", {})
    if isinstance(ce, dict):
        for key in ["tweet_1", "tweet_2", "tweet_3"]:
            if ce.get(key):
                h2(key.replace("_", " ").title())
                tweet_para = doc.add_paragraph()
                tweet_para.paragraph_format.left_indent = Inches(0.3)
                _tight(tweet_para, 6)
                tr = tweet_para.add_run(ce[key])
                tr.font.size = Pt(11)
                tr.font.italic = True
        if ce.get("press_release_lede"):
            h2("Press Release Lede")
            body(ce["press_release_lede"], space_after=4)

    # ── 11. Narrative Stress Test ────────────────────────────────────────────
    h1("11. Narrative Stress Test")
    for st in analysis.get("narrative_stress_test", []):
        obj_para = doc.add_paragraph()
        _tight(obj_para, 2)
        obj_run = obj_para.add_run(f"Objection: {st.get('objection', '')}")
        obj_run.bold = True
        obj_run.font.size = Pt(10)
        resp_para = doc.add_paragraph()
        resp_para.paragraph_format.left_indent = Inches(0.3)
        _tight(resp_para, 8)
        resp_run = resp_para.add_run(f"Response: {st.get('response', '')}")
        resp_run.font.size = Pt(10)
    doc.add_page_break()

    # ── 12. 30-Day Sprint ────────────────────────────────────────────────────
    h1("12. 30-Day Narrative Sprint")
    sprint_colors = ["d4e6f1", "d5f5e3", "fef9e7", "fdebd0"]
    for week in analysis.get("thirty_day_sprint", []):
        week_num = week.get("week", "")
        focus = week.get("focus", "")
        h2(f"Week {week_num} — {focus}")
        for action in week.get("actions", []):
            p = doc.add_paragraph(style="List Bullet")
            _tight(p, 2)
            run = p.add_run(action)
            run.font.size = Pt(10)

    # ── 13. Angles to Avoid ──────────────────────────────────────────────────
    h1("13. Angles to Avoid")
    for a in analysis.get("angles_to_avoid", []):
        if isinstance(a, dict):
            p = doc.add_paragraph(style="List Bullet")
            _tight(p, 4)
            angle_run = p.add_run(f"{a.get('angle', '')} — ")
            angle_run.bold = True
            angle_run.font.size = Pt(10)
            reason_run = p.add_run(a.get("reason", ""))
            reason_run.font.size = Pt(10)
        else:
            _tight(doc.add_paragraph(str(a), style="List Bullet"), 4)

    # ── 14. Verification & Confidence ────────────────────────────────────────
    v = analysis.get("verification", {})
    if v:
        doc.add_page_break()
        h1("14. Verification & Confidence")

        confidence = v.get("overall_confidence", "unknown").upper()
        conf_para = doc.add_paragraph()
        _tight(conf_para, 4)
        conf_run = conf_para.add_run(f"Overall Confidence: {confidence}")
        conf_run.bold = True
        conf_run.font.size = Pt(12)
        conf_color = {"HIGH": RGBColor(0x27, 0xAE, 0x60),
                      "MEDIUM": RGBColor(0xF3, 0x9C, 0x12),
                      "LOW": RGBColor(0xE7, 0x4C, 0x3C)}.get(confidence, RGBColor(0x88, 0x88, 0x88))
        conf_run.font.color.rgb = conf_color
        body(v.get("confidence_rationale", ""), space_after=6)

        checks = v.get("priority_checks", [])
        if checks:
            h2("Must Verify Before Using")
            for i, c in enumerate(checks, 1):
                p = doc.add_paragraph(style="List Bullet")
                _tight(p, 3)
                r = p.add_run(f"{c}")
                r.font.size = Pt(10)
                r.bold = True
                r.font.color.rgb = RGBColor(0xE7, 0x4C, 0x3C)

        uncertain = v.get("uncertain_claims", [])
        if uncertain:
            h2("Uncertain Claims")
            for u in uncertain:
                claim_p = doc.add_paragraph()
                _tight(claim_p, 2)
                cr = claim_p.add_run(f"[{u.get('section', '')}] {u.get('claim', '')}")
                cr.bold = True
                cr.font.size = Pt(9)
                issue_p = doc.add_paragraph()
                issue_p.paragraph_format.left_indent = Inches(0.2)
                _tight(issue_p, 1)
                ir = issue_p.add_run(f"Issue: {u.get('issue', '')}")
                ir.font.size = Pt(9)
                ir.font.italic = True
                verify_p = doc.add_paragraph()
                verify_p.paragraph_format.left_indent = Inches(0.2)
                _tight(verify_p, 4)
                vr = verify_p.add_run(f"Verify: {u.get('how_to_verify', '')}")
                vr.font.size = Pt(9)
                vr.font.color.rgb = RGBColor(0x4a, 0x90, 0xd9)

        gaps = v.get("data_gaps", [])
        if gaps:
            h2("Data Gaps")
            for g in gaps:
                _tight(doc.add_paragraph(g, style="List Bullet"), 2)

    filepath = os.path.join(reports_dir, f"positioning_{slug}_{today}.docx")
    doc.save(filepath)
    return filepath


# ── Main save function ────────────────────────────────────────────────────────

def save_report(your_protocol_name: str, analysis: dict) -> tuple[str, str]:
    today = date.today().isoformat()
    slug = _slug(your_protocol_name)
    reports_dir = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(reports_dir, exist_ok=True)

    md_path = os.path.join(reports_dir, f"positioning_{slug}_{today}.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(format_report(your_protocol_name, analysis))

    docx_path = save_docx(your_protocol_name, analysis, reports_dir, slug, today)

    return md_path, docx_path
