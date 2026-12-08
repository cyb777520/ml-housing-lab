"""生成《实验四：基于一元线性回归的二手房价格预测》DOCX 报告。

用法：
    python scripts/build_report.py --repo https://github.com/<user>/<repo>
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SHOTS = ROOT / "screenshots"

INK = RGBColor(0x14, 0x21, 0x1D)
MUTED = RGBColor(0x6D, 0x76, 0x6E)
TEAL = RGBColor(0x1F, 0x7A, 0x6C)
CORAL = RGBColor(0xDF, 0x55, 0x31)
GOLD = RGBColor(0xE1, 0xAD, 0x3F)
BODY_FONT = "宋体"
HEAD_FONT = "微软雅黑"
MONO_FONT = "Consolas"


def set_run(run, size=10.5, bold=False, color=None, font=BODY_FONT, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)


def shade(element, fill):
    """给单元格或段落添加底纹。"""
    if hasattr(element, "_tc"):
        pr = element._tc.get_or_add_tcPr()
    else:
        pr = element._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pr.append(shd)


def para_border(paragraph, color="D9D2C4", size="6", sides=("bottom",)):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    for side in sides:
        border = OxmlElement(f"w:{side}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), size)
        border.set(qn("w:space"), "4")
        border.set(qn("w:color"), color)
        pbdr.append(border)
    ppr.append(pbdr)


def add_hyperlink(paragraph, url, text, size=10.5):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1F5C8B")
    rpr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    rpr.append(underline)
    size_el = OxmlElement("w:sz")
    size_el.set(qn("w:val"), str(int(size * 2)))
    rpr.append(size_el)
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:eastAsia"), BODY_FONT)
    rpr.append(fonts)
    run.append(rpr)
    text_el = OxmlElement("w:t")
    text_el.text = text
    run.append(text_el)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_body(doc, value, indent=True, size=10.5, space_after=5, color=None, bold=False):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = paragraph.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    # 支持 **粗体** 与 `行内代码`
    for token in re.split(r"(\*\*.+?\*\*|`.+?`)", value):
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run(run, size=size, bold=True, color=color or INK)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run(run, size=size - 1, font=MONO_FONT, color=RGBColor(0xA5, 0x3D, 0x22))
        else:
            run = paragraph.add_run(token)
            set_run(run, size=size, bold=bold, color=color or INK)
    return paragraph


def add_bullet(doc, value, size=10.2):
    paragraph = doc.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.line_spacing = 1.45
    paragraph.paragraph_format.space_after = Pt(3)
    for token in re.split(r"(\*\*.+?\*\*|`.+?`)", value):
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run(run, size=size, bold=True, color=INK)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run(run, size=size - 1, font=MONO_FONT, color=RGBColor(0xA5, 0x3D, 0x22))
        else:
            run = paragraph.add_run(token)
            set_run(run, size=size, color=INK)
    return paragraph


def add_heading(doc, text, level=1):
    paragraph = doc.add_heading(text, level=level)
    paragraph.paragraph_format.keep_with_next = True
    if level == 1:
        paragraph.paragraph_format.space_before = Pt(18)
        paragraph.paragraph_format.space_after = Pt(9)
        for run in paragraph.runs:
            set_run(run, size=16, bold=True, color=INK, font=HEAD_FONT)
        para_border(paragraph, color="DF5531", size="10", sides=("bottom",))
    else:
        paragraph.paragraph_format.space_before = Pt(12)
        paragraph.paragraph_format.space_after = Pt(5)
        for run in paragraph.runs:
            set_run(run, size=12.5, bold=True, color=TEAL, font=HEAD_FONT)
    return paragraph


def add_caption(doc, text, before=2, after=10):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    for run in paragraph.runs:
        set_run(run, size=9, color=MUTED)
    run = paragraph.add_run(text)
    set_run(run, size=9, color=MUTED)
    return paragraph


def add_figure(doc, filename, width_cm, caption):
    path = ROOT / filename
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    add_caption(doc, caption)


def add_code(doc, code, caption=None):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.0
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.left_indent = Cm(0.25)
    paragraph.paragraph_format.keep_together = True
    shade(paragraph, "F4F0E7")
    para_border(paragraph, color="1F7A6C", size="14", sides=("left",))
    lines = code.strip("\n").split("\n")
    for index, line in enumerate(lines):
        run = paragraph.add_run(line)
        set_run(run, size=8.3, font=MONO_FONT, color=RGBColor(0x26, 0x38, 0x32))
        if index != len(lines) - 1:
            run.add_break()
    if caption:
        add_caption(doc, caption, before=3, after=8)


def set_cell(cell, value, size=8.8, bold=False, color=None, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.line_spacing = 1.05
    run = paragraph.add_run(str(value))
    set_run(run, size=size, bold=bold, color=color or INK, font=BODY_FONT)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def add_table(doc, headers, rows, widths, caption=None, highlight=None, font_size=8.6):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    table.style = "Table Grid"
    for i, width in enumerate(widths):
        table.columns[i].width = Cm(width)
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)
    # 表头
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        set_cell(cell, header, size=font_size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(cell, "14211D")
    for cell in table.rows[0].cells:
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.keep_with_next = True
    # 表头重复
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)
    for row_index, row in enumerate(rows):
        new_row = table.add_row()
        tr_pr = new_row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
        cells = new_row.cells
        for i, value in enumerate(row):
            cell = cells[i]
            cell.width = Cm(widths[i])
            set_cell(
                cell, value, size=font_size, bold=(i == 0),
                align=WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER,
            )
            if highlight and row_index in highlight:
                shade(cell, "FBEEE9")
            elif row_index % 2 == 1:
                shade(cell, "F8F4EB")
        if row_index < len(rows) - 1:
            for cell in cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next = True
    if caption:
        add_caption(doc, caption, before=4, after=9)
    return table


def add_callout(doc, title, body, fill="FBF0EA", border="DF5531"):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.rows[0].cells[0]
    cell.width = Cm(15.6)
    shade(cell, fill)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single" if side == "left" else "nil")
        b.set(qn("w:sz"), "18")
        b.set(qn("w:color"), border)
        borders.append(b)
    tc_pr.append(borders)
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)
    cell.text = ""
    p1 = cell.paragraphs[0]
    p1.paragraph_format.space_before = Pt(5)
    p1.paragraph_format.space_after = Pt(2)
    r1 = p1.add_run(title)
    set_run(r1, size=10.5, bold=True, color=CORAL, font=HEAD_FONT)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(5)
    p2.paragraph_format.line_spacing = 1.35
    r2 = p2.add_run(body)
    set_run(r2, size=9.6, color=RGBColor(0x5E, 0x42, 0x36))
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text_el = OxmlElement("w:t")
    text_el.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text_el)
    run._r.append(fld_end)
    set_run(run, size=8.5, color=MUTED, font=MONO_FONT)


def setup_document(repo_url):
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.3)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.6)
    section.header_distance = Cm(1.2)
    section.footer_distance = Cm(1.2)
    section.different_first_page_header_footer = True

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(4)

    # 页眉
    header = section.header
    hp = header.paragraphs[0]
    hp.text = ""
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT)
    r = hp.add_run("人工智能导论 · 实验四")
    set_run(r, size=8.5, color=MUTED, font=HEAD_FONT)
    r = hp.add_run("\t线性回归 · 二手房估价")
    set_run(r, size=8.5, color=MUTED, font=HEAD_FONT)
    para_border(hp, color="D9D2C4", size="4", sides=("bottom",))

    # 页脚
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("— ")
    set_run(r, size=8.5, color=MUTED)
    add_page_number(fp)
    r = fp.add_run(" —")
    set_run(r, size=8.5, color=MUTED)

    doc.core_properties.title = "实验四：基于一元线性回归的二手房价格预测"
    doc.core_properties.author = "陈妍冰"
    doc.core_properties.subject = "人工智能导论 第 5 章 机器学习实验"
    doc.core_properties.keywords = "线性回归, 梯度下降, 交叉验证, 异常值, 预测区间"
    doc.core_properties.comments = f"项目仓库：{repo_url}"
    return doc


def cover(doc, repo_url):
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("ARTIFICIAL INTELLIGENCE  /  LAB 04")
    set_run(r, size=10, bold=True, color=TEAL, font=MONO_FONT)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("实验四")
    set_run(r, size=20, bold=True, color=CORAL, font=HEAD_FONT)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.12
    r = p.add_run("基于一元线性回归的\n二手房价格预测")
    set_run(r, size=34, bold=True, color=INK, font=HEAD_FONT)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("从课程 playground 到可复现的交互实验")
    set_run(r, size=13, color=MUTED, font=HEAD_FONT)

    line = doc.add_paragraph()
    line.paragraph_format.space_after = Pt(18)
    para_border(line, color="DF5531", size="12", sides=("bottom",))

    # 引语
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    cell = table.rows[0].cells[0]
    cell.width = Cm(15.7)
    shade(cell, "14211D")
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run("“先让模型跑起来，再看它为什么这样预测。”")
    set_run(r, size=14, color=RGBColor(0xF7, 0xF1, 0xE4), font=HEAD_FONT)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(12)
    r = p2.add_run("—— 课程第 5 章 · 机器学习实验室")
    set_run(r, size=9, color=RGBColor(0xB9, 0xC9, 0xB9))

    doc.add_paragraph()

    info = [
        ("课程名称", "人工智能导论"),
        ("实验主题", "机器学习 · 线性回归（不含神经网络）"),
        ("姓    名", "陈妍冰"),
        ("学    号", "________________"),
        ("实验日期", "2026 年 12 月"),
    ]
    table = doc.add_table(rows=len(info), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    table.columns[0].width = Cm(3.2)
    table.columns[1].width = Cm(12.2)
    for index, (label, value) in enumerate(info):
        cells = table.rows[index].cells
        cells[0].width = Cm(3.2)
        cells[1].width = Cm(12.2)
        set_cell(cells[0], label, size=9.5, bold=False, color=MUTED, align=WD_ALIGN_PARAGRAPH.LEFT)
        set_cell(cells[1], value, size=10.5, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.LEFT)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("项目仓库  ")
    set_run(r, size=9.5, color=MUTED)
    add_hyperlink(p, repo_url, repo_url, size=9.5)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(34)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026 · MACHINE LEARNING LAB  /  ML LAB 05")
    set_run(r, size=8.5, color=MUTED, font=MONO_FONT)

    doc.add_page_break()


def build(repo_url: str, out_path: Path):
    doc = setup_document(repo_url)
    cover(doc, repo_url)

    # 摘要
    add_heading(doc, "摘要", level=1)
    add_body(
        doc,
        "本实验围绕课程第 5 章 playground 的线性回归示例，针对“同一小区二手房估价”这一具体场景，"
        "从零实现一元线性回归。数据为 30 条成交记录，训练/测试切分沿用课程网站；用训练集面积中位数填补 1 条缺失记录，"
        "并默认剔除 1 条 610 万元的异常挂牌。模型采用批量梯度下降，学习率 0.10、迭代 500 步，"
        "同时与正规方程闭式解、不同步数/学习率、清洗策略、5 折交叉验证和留一交叉验证对照。",
    )
    add_body(
        doc,
        "主模型为 `price = 2.1594 × area + 22.826`：96 ㎡ 估价 230.1 万元，90% 预测区间 205.3 – 254.9 万元；"
        "测试集 RMSE 6.82 万元、MAE 5.43 万元、R² 0.993，留一 CV RMSE 12.90 万元。"
        "对照实验显示：保留 610 万元异常值时，同一套房的估价被抬高到 244.5 万元，留一 CV RMSE 升至 68.77 万元；"
        "删除缺失行后 LOOCV 反而降到 10.17 万元，说明“填补”并不总是优于“删除”。"
        "报告最后讨论小样本下 R² 的偶然性、异常值杠杆、缺失值处理与预测区间假设，并给出可复现的仓库、运行截图与测试结果。",
    )
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    r = p.add_run("关键词：")
    set_run(r, size=10.5, bold=True)
    r = p.add_run("线性回归；批量梯度下降；交叉验证；异常值；预测区间；二手房估价")
    set_run(r, size=10.5)

    # 一、实验目的
    add_heading(doc, "一、实验目的与任务", level=1)
    add_body(
        doc,
        "本次实验的任务不是“调包跑一个模型”，而是把课堂上的机器学习理论走一遍完整闭环："
        "先在课程 playground 里动手改变参数，观察算法行为；再选一个具体的非神经网络算法，"
        "完成数据清洗、模型实现、训练、评估、误差分析和工程化展示。具体要求拆成四点：",
    )
    for item in [
        "**玩一遍 playground**：对线性回归、KNN、SVM、决策树、朴素贝叶斯、感知机、K-means、DBSCAN 八个实验，记录默认参数、指标和可解释的现象。",
        "**选一个具体场景**：把“同一小区二手房估价”作为问题，输入面积、输出总价，明确这是一个回归任务。",
        "**从零实现并对照**：不用 scikit-learn，用 NumPy 写梯度下降和正规方程，补上交叉验证、残差和预测区间。",
        "**形成可复核的交付物**：GitHub 仓库、可运行页面、运行截图、测试和这份实验报告。",
    ]:
        add_bullet(doc, item)

    add_body(
        doc,
        "选择线性回归而不是神经网络，原因有三点：第一，样本只有 30 条，参数越少越不容易过拟合；"
        "第二，线性模型的斜率、截距和预测区间都可以直接解释，适合回答“为什么是这个价”；"
        "第三，下一节课才进入神经网络，本次实验刻意把“线性模型 + 梯度下降”打牢。",
    )

    # 二、Playground
    add_heading(doc, "二、Playground 巡览：八个算法的第一印象", level=1)
    add_body(
        doc,
        "课程页面把八个算法做成了可以拖参数、点样本、单步执行的实验。表 1 是 2026 年 12 月 8 日在页面上实测的默认状态；"
        "图 1 是线性回归实验的截图。默认值不是“最优值”，但很适合观察算法在极端参数下的反应。",
    )
    add_table(
        doc,
        ["算法", "任务", "默认设置", "实测观察"],
        [
            ["线性回归", "房价回归", "98 ㎡，η=0.18，25 步，剔除异常", "测试 MSE 58.9，R²=0.991；98 ㎡ → 232.8 万元"],
            ["K 近邻", "数字字形分类", "k=3，二维墨迹特征", "留出 10/10，100%；k 越小边界越碎"],
            ["支持向量机", "同心环分类", "RBF 核，C=2，γ=3", "留出 10/10，100%；SMO 扫描 13 轮；紫圈为支持向量"],
            ["决策树", "影评情感", "最大深度 3", "留出 10/10；一条影评只做 1 次判断，规则可读"],
            ["朴素贝叶斯", "影评情感", "拉普拉斯平滑 α=1", "留出 10/10；训练词表 27 个；词项独立假设"],
            ["感知机", "数字二分类", "η=0.18，已读 0 个样本", "留出 50%；一次都没更新，边界还是初始线"],
            ["K-means", "门店聚类", "k=3，迭代 0 轮", "3 个非空簇，簇内平方和 J=5.222"],
            ["DBSCAN", "门店聚类", "ε=0.22，MinPts=4", "3 簇，36 个核心点，4 个噪声点"],
        ],
        widths=[2.5, 3.2, 4.7, 5.2],
        caption="表 1  课程 playground 八个算法的默认状态与实测结果",
        font_size=8.2,
    )
    add_figure(
        doc,
        "screenshots/playground-regression.png",
        15.4,
        "图 1  课程 playground 的线性回归实验（默认 98 ㎡、25 步、η=0.18、剔除异常值）",
    )

    add_heading(doc, "2.1 线性回归：步数比想象中更重要", level=2)
    add_body(
        doc,
        "把默认的 25 步直接拉到 100 步，测试 RMSE 从 7.67 万元降到 6.82 万元，R² 从 0.991 升到 0.993；"
        "再看损失曲线，25 步时训练 RMSE 还有 22.4 万元，100 步后才稳定在 13.5 万元。"
        "这说明 playground 的默认 25 步只是“看起来已经拟合”，并没有完全收敛。"
        "如果报告只截默认参数的图，很容易把“没训练完”误当成“模型上限”。",
    )
    add_body(
        doc,
        "另一个直观现象是“排除异常价格”开关：打开后直线明显变陡、截距变小；关掉后 610 万元那个点像杠杆一样把整条线往上抬。"
        "这个开关后来成为我实验里的核心对照之一。",
    )

    add_heading(doc, "2.2 分类与聚类：边界、规则、中心", level=2)
    add_body(
        doc,
        "KNN 的 k 从 3 调到 1，边界会围着单个样本长出小岛；调到 9，边界又被多数类抹平——这比只看“准确率 100%”更能说明 K 的作用。"
        "SVM 的 γ 调大后 RBF 核只对很近的点相似，边界变得很曲折；γ 调小则接近线性。"
        "决策树把影评变成“是否出现某个词”的规则，深度 3 时还能读懂，深度一加大就开始记住训练集。"
        "朴素贝叶斯把词项当独立，预测很快，但遇到“反讽”或“否定”会吃亏。",
    )
    add_body(
        doc,
        "感知机默认 0 步时准确率只有 50%，因为一次都没更新；把“已读样本数”拖大，边界才会被错例推动。"
        "K-means 的初始中心是固定选的，0 轮时 J=5.222，单步几次后 J 下降；DBSCAN 在 ε=0.22 时得到 3 簇、4 个噪声点，"
        "把 ε 调小会拆散簇，调大会把两团合并。八个实验看下来，最深的感受是：**参数不是越大越好，指标也不是越高越可信**。",
    )

    add_heading(doc, "2.3 从 playground 到自己的实验", level=2)
    add_body(
        doc,
        "Playground 很适合建立直觉，但它有三个局限：数据是教学用的合成数据；默认只给单次留出指标；"
        "没有预测区间，也没有把“数据清洗”的代价量化。我的实验因此保留它的数据和切分，"
        "但补上三件事：固定 500 步直到收敛、用 5 折/留一 CV 看泛化、用预测区间和残差看不确定性。",
    )

    # 三、实验设计
    add_heading(doc, "三、实验设计：给一套 96 ㎡ 的房子估价", level=1)
    add_heading(doc, "3.1 场景与目标", level=2)
    add_body(
        doc,
        "假设家里有一套 96 ㎡ 的二手房准备挂牌，同一小区近期有 30 套成交记录，但记录里只有面积和总价。"
        "问题可以写成：给定面积 x，预测成交总价 y。y 是连续数值，所以是回归；"
        "样本只有 30 条、特征只有 1 个，所以先选一元线性回归作为可解释的基线。",
    )
    add_body(
        doc,
        "需要强调的是：这是“同一小区、同一时间段”的估价，不是全国房价预测；"
        "模型回答的是“在这 30 条记录的范围内，面积每多 1 ㎡，价格平均高多少”，不是因果效应。",
    )

    add_heading(doc, "3.2 数据与切分", level=2)
    add_table(
        doc,
        ["项目", "数值", "说明"],
        [
            ["总记录", "30", "课程 data.json 的 houses 字段"],
            ["原始训练 / 测试", "24 / 6", "沿用网站给定的 split"],
            ["清洗后训练 / 测试", "23 / 6", "剔除 1 条 typo 后"],
            ["缺失面积", "1", "训练集，面积为空"],
            ["异常价格", "1", "104.2 ㎡ / 610 万元，typo=true"],
            ["面积范围", "36.8 – 151.6 ㎡", "清洗后"],
            ["价格范围", "107.1 – 355.2 万元", "剔除 610 后"],
        ],
        widths=[4.2, 4.6, 6.8],
        caption="表 2  数据规模、切分与质量",
        font_size=8.8,
    )
    add_body(
        doc,
        "训练集只有 23 条、测试集只有 6 条，任何一条记录的变化都可能改变结论。"
        "因此我没有重新随机切分，而是固定网站的 split，保证和 playground 可比；"
        "另外用 5 折交叉验证和留一交叉验证补充评估，避免把单次 6 条测试的结果当成“真实泛化误差”。",
    )

    add_heading(doc, "3.3 预处理与防泄漏", level=2)
    for item in [
        "**缺失面积**：只用训练集已知面积的中位数 98.1 ㎡ 填补；测试集和交叉验证的每一折都只用该折训练部分计算中位数，避免把测试信息带进训练。",
        "**异常价格**：`typo=true` 的记录默认剔除；在对照实验中保留它，观察杠杆效应。异常值的判定来自课程标注，而不是模型自己“猜”的。",
        "**标准化**：x 用训练集均值和总体标准差（ddof=0）标准化；y 除以 100 后再训练。预测时再反变换回万元。",
        "**不泄漏**：测试集不参与中位数、均值、标准差、学习率或步数的选择；所有超参数在看测试结果之前固定。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "3.4 模型、损失与评估", level=2)
    add_body(
        doc,
        "模型是 `ŷ = w x + b`。损失用 1/2 MSE：`J(w,b) = 1/(2n) Σ (ŷ_i − y_i)^2`。"
        "选 1/2 是为了求导后把平方项的 2 约掉，和课程 playground 的实现保持一致。"
        "评估同时看四个量：RMSE（和价格同单位，最直观）、MAE（对异常值没那么敏感）、"
        "R²（相对均值的解释比例）、以及交叉验证 RMSE（更接近泛化误差）。",
    )
    add_body(
        doc,
        "另外计算 90% 预测区间。它不是“模型参数的不确定性”，而是“给一套新房，成交价可能落在哪个范围”，"
        "因此公式里要加 `1 +` 这一项，区间会比均值置信区间宽。",
    )

    doc.add_page_break()

    # 四、实现
    add_heading(doc, "四、从零实现：一条直线背后的计算", level=1)
    add_heading(doc, "4.1 梯度下降", level=2)
    add_body(
        doc,
        "把 x 标准化为 z，把 y 除以 100 得到 t，参数初始化为 0。每次迭代先算残差 `e = w z + b − t`，"
        "再对 w、b 求 1/2 MSE 的梯度，沿负梯度方向更新。因为 z 的均值是 0、标准差是 1，"
        "两个参数的梯度尺度接近，固定学习率就能稳定下降。",
    )
    add_body(
        doc,
        "核心代码只有十几行（完整版见 `src/linear_regression.py`）：",
    )
    add_code(
        doc,
        """def fit_gradient_descent(x, y, learning_rate=0.10, epochs=500):
    x_mean, x_std = x.mean(), x.std(ddof=0)
    z = (x - x_mean) / x_std
    target = y / 100.0
    w = b = 0.0
    for epoch in range(epochs + 1):
        error = w * z + b - target
        # 1/2 MSE 的梯度，平方项的 2 已经约掉
        dw = (error * z).mean()
        db = error.mean()
        w -= learning_rate * dw
        b -= learning_rate * db
    # 反变换回原始单位：万元 / 平方米
    slope = 100.0 * w / x_std
    intercept = 100.0 * (b - w * x_mean / x_std)
    return slope, intercept""",
        caption="代码 1  批量梯度下降的核心循环（节选）",
    )
    add_body(
        doc,
        "训练完成后，标准化空间的参数要反变换：`w = 100·w_z / s_x`，`b = 100·(b_z − w_z·x̄/s_x)`。"
        "这一步很容易漏掉；如果直接把标准化空间的 w、b 当成原始参数，预测会差一个数量级。",
    )

    add_heading(doc, "4.2 正规方程与预测区间", level=2)
    add_body(
        doc,
        "正规方程给出同一组数据的最小二乘闭式解：`w = Σ(x_i − x̄)(y_i − ȳ) / Σ(x_i − x̄)^2`，`b = ȳ − w x̄`。"
        "它不需要学习率，也不会“没训练完”，但要求矩阵可逆、对异常值同样敏感。"
        "我把它作为梯度下降的数值参照：如果两者差很多，说明梯度下降没收敛或实现有 bug。",
    )
    add_body(
        doc,
        "预测区间用训练残差的标准差 s、样本量 n 和新样本到均值的距离：",
    )
    add_code(
        doc,
        """residual = y_train - model.predict(x_train)
s = sqrt(sum(residual ** 2) / (n - 2))
se = s * sqrt(1 + 1 / n + (x_new - x_bar) ** 2 / Sxx)
lower, upper = y_hat - t * se, y_hat + t * se""",
        caption="代码 2  90% 预测区间的核心计算（节选）",
    )
    add_body(
        doc,
        "本次 n=23、自由度 21，90% 双侧 t 临界值取 1.721；如果直接拿 1.96 会低估区间宽度。"
        "`1 +` 这一项表示“新样本自身的随机波动”，不能省。",
    )

    add_heading(doc, "4.3 工程实现", level=2)
    add_body(
        doc,
        "项目只依赖 NumPy：`src/linear_regression.py` 负责模型、指标和区间，`src/data.py` 负责清洗、切分和交叉验证，"
        "`src/analysis.py` 把结果组织成前端需要的 JSON，`app/server.py` 用标准库 `http.server` 提供页面和 API。"
        "前端没有用 ECharts 或 React，所有图表都是原生 SVG，因此断网也能打开。",
    )
    add_body(
        doc,
        "仓库结构如下（完整 README 见项目根目录）：",
    )
    add_table(
        doc,
        ["路径", "作用"],
        [
            ["src/linear_regression.py", "梯度下降、OLS、RMSE/MAE/R²、预测区间"],
            ["src/data.py", "CSV 读取、缺失/异常处理、5 折与留一 CV"],
            ["src/analysis.py", "汇总主模型、对照实验、前端数据"],
            ["src/experiment.py", "命令行复现，输出 results/summary.json"],
            ["app/server.py + static/", "本地 Web 服务与 SVG 交互页面"],
            ["tests/test_model.py", "6 个单元测试"],
        ],
        widths=[6.2, 9.2],
        caption="表 3  项目结构",
        font_size=8.8,
    )

    # 五、结果
    add_heading(doc, "五、实验结果", level=1)
    add_heading(doc, "5.1 主模型", level=2)
    add_body(
        doc,
        "默认设置：剔除 610 万元异常值、缺失面积用训练集中位数填补、学习率 0.10、迭代 500 步。"
        "拟合方程为 `price = 2.1594 × area + 22.826`。斜率表示面积每增加 1 ㎡，总价平均增加约 2.16 万元；"
        "截距 22.826 万元是面积外推到 0 时的数学截距，在这个数据范围内没有实际意义。",
    )
    add_table(
        doc,
        ["数据", "n", "RMSE / 万元", "MAE / 万元", "R²"],
        [
            ["训练集", "23", "13.48", "9.62", "0.967"],
            ["测试集", "6", "6.82", "5.43", "0.993"],
            ["留一交叉验证", "29", "12.90", "9.36", "0.971"],
            ["5 折交叉验证", "29", "14.35", "9.72", "0.965"],
        ],
        widths=[4.0, 2.2, 3.4, 3.4, 2.6],
        caption="表 4  主模型的训练、测试与交叉验证指标",
        font_size=9.0,
    )
    add_figure(
        doc,
        "screenshots/app-predict.png",
        15.2,
        "图 2  项目主界面：拖动面积实时更新估价、预测区间和拟合线（96 ㎡ → 230.1 万元）",
    )
    add_body(
        doc,
        "测试集只有 6 条，R² 0.993 看起来非常漂亮，但它的置信度很低。留一 CV 的 RMSE 是 12.90 万元，"
        "5 折 CV 是 14.35 万元，都比单次测试的 6.82 万元更保守。"
        "我在报告里把三个数一起列出，而不是只挑最好看的那个。",
    )

    add_heading(doc, "5.2 梯度下降与闭式解", level=2)
    add_body(
        doc,
        "500 步后，梯度下降的斜率 2.159359、截距 22.825879 与正规方程一致；"
        "在 23 个训练点上的最大预测差小于 `1e-4` 万元。这个对照说明实现没有方向性错误，"
        "也说明在这组小数据上，闭式解更快、更准；梯度下降的价值主要在于它可以扩展到更大数据和非线性模型。",
    )

    add_heading(doc, "5.3 步数与学习率", level=2)
    add_body(
        doc,
        "固定学习率 0.18，改变迭代步数，测试 RMSE 的变化如表 5。0 步时模型还是 y=0，RMSE 231.58 万元；"
        "25 步时降到 7.68 万元，但训练损失仍有 22.4 万元；100 步后才到 6.82 万元。"
        "这正好解释了 playground 默认 25 步与“完全收敛”之间的差距。",
    )
    add_table(
        doc,
        ["步数", "0", "1", "5", "10", "25", "50", "100", "500"],
        [["测试 RMSE / 万元", "231.58", "190.48", "87.96", "34.99", "7.68", "6.83", "6.82", "6.82"]],
        widths=[3.8, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5],
        caption="表 5  迭代步数对测试误差的影响（η=0.18，剔除异常值）",
        font_size=8.6,
    )
    add_body(
        doc,
        "学习率在 0.01 – 0.80 范围内都稳定：0.01 时 500 步后测试 RMSE 7.62 万元，略慢；"
        "0.05 及以上都收敛到 6.82 万元。标准化让梯度的条件数变好，所以没有出现“学习率稍大就发散”的现象。"
        "但这不代表学习率可以无限大；这里只验证了 0.80 以内。",
    )

    add_heading(doc, "5.4 异常值与缺失值对照", level=2)
    add_body(
        doc,
        "保持切分不变，只改清洗方式，得到表 6。最直观的一行是“保留异常值 + 中位数填补”："
        "斜率从 2.1594 变成 2.2057，截距从 22.826 变成 32.762，96 ㎡ 估价从 230.12 万元变成 244.51 万元。"
        "一个 104.2 ㎡、610 万元的错误挂牌，让一套 96 ㎡ 的房子“贵”了 14.39 万元。",
    )
    add_table(
        doc,
        ["方案", "斜率", "截距", "96㎡ 估价", "训练 RMSE", "测试 RMSE", "LOOCV", "5 折 CV"],
        [
            ["剔除异常 + 中位数填补", "2.1594", "22.826", "230.12", "13.48", "6.82", "12.90", "14.35"],
            ["剔除异常 + 删除缺失", "2.1569", "25.019", "232.09", "10.11", "6.47", "10.17", "10.20"],
            ["保留异常 + 中位数填补", "2.2057", "32.762", "244.51", "74.00", "13.18", "68.77", "69.07"],
            ["保留异常 + 删除缺失", "2.2165", "34.736", "247.52", "74.10", "15.84", "68.93", "68.80"],
        ],
        widths=[3.6, 1.6, 1.6, 1.8, 1.8, 1.8, 1.7, 1.7],
        caption="表 6  清洗策略对照（斜率单位：万元/㎡；其余单位：万元）",
        highlight={2, 3},
        font_size=8.0,
    )
    add_figure(
        doc,
        "screenshots/app-compare.png",
        15.0,
        "图 3  清洗策略对照页：保留异常值时，LOOCV 与 5 折 CV 的误差接近 69 万元",
    )
    add_body(
        doc,
        "异常值的影响在训练集和交叉验证上非常明显：训练 RMSE 从 13.48 涨到 74.00，LOOCV 从 12.90 涨到 68.77；"
        "但单次测试 RMSE 只从 6.82 涨到 13.18，因为 6 条测试里没有那条异常记录。"
        "如果只看测试集，会严重低估数据质量问题——这是本实验最重要的发现之一。",
    )
    add_body(
        doc,
        "缺失值处理也有反直觉的结果：删除缺失行后，LOOCV 从 12.90 降到 10.17，5 折 CV 从 14.35 降到 10.20。"
        "原因是被填补的那条记录真实面积未知，用 98.1 ㎡ 代替后，它的残差达到 −42.96 万元，反而拖累了模型。"
        "但不能因此得出“删除永远更好”：如果缺失不是随机的，删除会引入选择偏差；小数据上更稳妥的做法是两种都报告。",
    )

    add_heading(doc, "5.5 残差与预测区间", level=2)
    add_body(
        doc,
        "主模型的 90% 预测区间为 205.32 – 254.93 万元，标准误 14.41 万元，t=1.721，自由度 21。"
        "区间宽度约 ±24.8 万元，相当于估价的 ±10.8%。对挂牌来说，这个宽度是有用的："
        "它提醒我们“230 万”只是一个点估计，实际成交可能落在 205 – 255 万之间。",
    )
    add_figure(
        doc,
        "screenshots/app-diagnostics.png",
        14.8,
        "图 4  诊断页：损失曲线、残差图与训练/测试/LOOCV 指标",
    )
    add_body(
        doc,
        "残差图上，测试点大致在 0 两侧，最大正残差 +13.62 万元、最大负残差 −6.82 万元；"
        "训练集最大的负残差来自被填补的那条记录（−42.96 万元）。"
        "残差没有明显的弯曲，但 23 个训练点不足以证明线性假设；如果真实关系是弯的，直线会在两端系统性高估或低估。",
    )
    add_callout(
        doc,
        "一句话结论",
        "在 30 条教学数据上，线性回归给出的 96 ㎡ 估价是 230.1 万元（90% PI 205.3 – 254.9 万元）。"
        "模型本身很简单，真正决定结论可信度的是数据清洗、交叉验证和对不确定性的表达。",
    )

    # 六、系统
    add_heading(doc, "六、交互系统与运行截图", level=1)
    add_figure(
        doc,
        "screenshots/app-hero.png",
        15.0,
        "图 5  项目首页：数据概览、面积滑杆与实时估价入口",
    )
    add_heading(doc, "6.1 页面结构", level=2)
    add_body(
        doc,
        "页面分成三段：**估价工作台**（面积滑杆、异常值开关、缺失值策略、实时价格与预测区间、散点/拟合线/区间带）、"
        "**模型诊断**（损失曲线、残差图、指标清单）、**对照实验**（四种清洗策略的表格与误差柱状图）。"
        "拖动滑杆时，价格、单价、区间和图中查询点同步更新；切换清洗策略会重新训练并刷新所有视图。",
    )
    add_body(
        doc,
        "交互细节上，预测区间不是写死的：前端用后端返回的 `residual_std`、`sxx`、`t` 和 `n` 在本地计算，"
        "所以拖动面积时不需要每移动 1 像素就请求一次服务器。"
        "图 2、图 4、图 3 分别是工作台、诊断页和对照页的实际运行截图。",
    )

    add_heading(doc, "6.2 运行方式", level=2)
    add_body(doc, "项目只依赖 Python 3.10+ 和 NumPy。启动本地服务：", indent=False)
    add_code(
        doc,
        """pip install -r requirements.txt
python app/server.py
# open http://127.0.0.1:8000""",
        caption="代码 3  本地运行",
    )
    add_body(doc, "复现全部数字与测试：", indent=False)
    add_code(
        doc,
        """python -m src.experiment
python -m unittest discover -s tests -v""",
        caption="代码 4  复现实验与运行测试",
    )
    add_body(
        doc,
        "测试共 6 个，覆盖数据切分、缺失值、梯度下降与闭式解一致性、指标、预测区间和异常值效应；"
        "实际输出为 `Ran 6 tests in 0.087s / OK`。",
    )

    add_heading(doc, "6.3 仓库与复现", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run("项目仓库：")
    set_run(r, size=10.5, bold=True)
    add_hyperlink(p, repo_url, repo_url, size=10.5)
    add_body(
        doc,
        "仓库包含 `src/`、`app/`、`data/`、`tests/`、`screenshots/`、`docs/` 和 `results/summary.json`。"
        "`results/summary.json` 是一次完整运行的输出，报告中的数字都可以从它和 `src/experiment.py` 复核。",
    )
    add_table(
        doc,
        ["交付物", "位置"],
        [
            ["源代码", "src/linear_regression.py, src/data.py, src/analysis.py"],
            ["交互页面", "app/server.py, app/static/"],
            ["运行截图", "screenshots/app-*.png, screenshots/playground-regression.png"],
            ["报告", "docs/实验报告_终稿.docx / .pdf"],
            ["测试", "tests/test_model.py（6 个用例）"],
            ["复现结果", "results/summary.json"],
        ],
        widths=[4.0, 11.6],
        caption="表 7  仓库交付物",
        font_size=8.8,
    )

    # 七、讨论
    add_heading(doc, "七、讨论：小数据上的六个判断", level=1)
    add_body(
        doc,
        "**第一，异常值的杠杆来自“平方 + 远离均值”。** 610 万元那条记录的面积 104.2 ㎡ 并不极端，但价格远离均值，"
        "在最小二乘里会被平方放大，把直线往上拉。它不是“噪声点”这么简单，而是同时改变了斜率和截距。"
        "处理方式不能只靠模型，必须先回到业务：610 万是录入错误，还是特殊房源？本实验按课程标注剔除，并在报告里保留对照。",
    )
    add_body(
        doc,
        "**第二，测试集越小，R² 越像运气。** 6 条测试里恰好没有异常值，所以 R² 0.993；一旦把异常值放回训练集，"
        "测试 RMSE 也只从 6.82 涨到 13.18，看起来“还能接受”，但训练 RMSE 已经 74.00。"
        "单次留出法对训练集里的脏数据不敏感，交叉验证才把它暴露出来。",
    )
    add_body(
        doc,
        "**第三，缺失值填补是“用假设换样本量”。** 中位数填补保留了 23 条训练记录，但给一条真实面积未知的记录硬塞了一个 98.1；"
        "删除缺失行样本更少，却少了这个错误假设。哪个更好取决于缺失机制，不能只看一个指标。",
    )
    add_body(
        doc,
        "**第四，标准化不是“可选项”。** 面积在 36 – 152 之间，如果不标准化，梯度尺度差异大，固定学习率很难同时让 w、b 稳定。"
        "标准化后，0.01 – 0.80 的学习率都能在 500 步内收敛；这也让“调学习率”从玄学变成了条件数问题。",
    )
    add_body(
        doc,
        "**第五，线性模型的可解释性有边界。** 斜率 2.16 万元/㎡ 是这 30 条记录内部的平均边际，不是“多买 1 ㎡ 一定多花 2.16 万”。"
        "真实房价还受楼层、朝向、装修、学区、时间影响；这些变量没进模型，斜率里混入了遗漏变量偏差。"
        "因此报告只做“同小区、同时间段”的估价，不做因果结论。",
    )
    add_body(
        doc,
        "**第六，预测区间不是装饰。** 230.1 万元的 90% 区间是 205.3 – 254.9 万元，宽度约 ±10.8%。"
        "如果挂牌时只写“230 万”，会把模型的不确定性藏起来；区间让买家/卖家知道“这个数有多不准”。"
        "当然，区间假设残差独立、同方差、近似正态，23 个点无法严格验证，真实使用时还要更保守。",
    )

    # 八、总结
    add_heading(doc, "八、总结与心得", level=1)
    add_heading(doc, "8.1 我学到的", level=2)
    for item in [
        "**线性回归不是“画一条线”**：它包含模型假设、损失选择、优化、评估和不确定性表达；少任何一环，结论都容易过度自信。",
        "**梯度下降和正规方程是同一目标的两条路**：小数据上闭式解更快，大数据/复杂模型上梯度下降更通用；两者互相校验很有效。",
        "**数据质量比模型复杂度更值得先花时间**：一个 610 万元的录入错误，能让 96 ㎡ 的估价差 14.4 万元、LOOCV 差 56 万元。",
        "**工程化会反过来加深理解**：为了把预测区间画到页面上，我必须把标准误、自由度、t 临界值都算清楚，不能只背公式。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "8.2 AI 与知识表达：把对话变成一张可检查的图", level=2)
    add_body(
        doc,
        "这次实验我大量使用了 AI 助手，但不是让它“代写结论”。更有效的用法是把它当成三个角色：",
    )
    for item in [
        "**概念教练**：先让它用“问题—数据—模型—损失—优化—评估—误差”的框架解释线性回归，再让它画出概念图；我根据课程内容和代码逐项删改，最终形成图 6。",
        "**代码审稿人**：让它专门挑数据泄漏、标准化反变换、预测区间自由度和异常值处理的漏洞。它指出“中位数要用训练集算”“预测区间别用 1.96”，这两条都改进了实现。",
        "**反方审稿人**：让它质疑“测试 R² 0.993 是否可信”“25 步是否收敛”“删除缺失行是否更好”。有些质疑成立，比如 25 步确实没完全收敛；有些被数据否定，比如“删除一定更好”只在这组数据上成立。",
    ]:
        add_bullet(doc, item)

    add_body(
        doc,
        "我也记录了 AI 的一次错误：它一开始把“25 步”说成“已经收敛”，但损失曲线显示第 25 步训练 RMSE 还有 22.4 万元，"
        "第 100 步才到 13.5 万元。这个错误让我意识到：AI 可以把概念讲得很顺，但**数字必须回到代码和图表**。"
        "所以我把所有关键数字都写进单元测试或 `results/summary.json`，报告里的每个小数都能查到出处。",
    )
    add_figure(
        doc,
        "docs/concept-map.png",
        15.4,
        "图 6  本实验的知识表达系统：从问题定义到误差分析的可复核链路（AI 辅助梳理，作者逐项核对）",
    )
    add_body(
        doc,
        "这张图是我这次最想保留的“知识表达”：它不是思维导图的装饰，而是一条可以执行的链路。"
        "每个方框都能在仓库里找到对应文件，每条箭头都对应一个可以出错的环节。"
        "比如“数据与切分”对应 `src/data.py`，“损失/优化”对应 `src/linear_regression.py`，"
        "“评估/误差分析”对应 `src/analysis.py` 与 `tests/`。把知识落到文件和测试上，比把公式抄一遍更有用。",
    )

    add_heading(doc, "8.3 如果再做一次", level=2)
    add_body(
        doc,
        "如果时间允许，我会做三件事：第一，加入楼层、朝向、房龄等特征，做多元线性回归，并比较标准化前后的系数；"
        "第二，用 Huber 回归或 RANSAC 做稳健回归，观察异常值被压低后的斜率；"
        "第三，用 bootstrap 重采样估计预测区间，减少对正态残差假设的依赖。"
        "这些仍然是“非神经网络”的方法，可以作为下一节课之前的延伸。",
    )

    # 附录
    doc.add_page_break()
    add_heading(doc, "附录", level=1)
    add_heading(doc, "A. 仓库与运行", level=2)
    p = doc.add_paragraph()
    r = p.add_run("GitHub：")
    set_run(r, size=10.5, bold=True)
    add_hyperlink(p, repo_url, repo_url, size=10.5)
    add_body(
        doc,
        "本地运行：`pip install -r requirements.txt`，然后 `python app/server.py`，访问 `http://127.0.0.1:8000`。"
        "复现：`python -m src.experiment`；测试：`python -m unittest discover -s tests -v`。",
    )

    add_heading(doc, "B. 复现命令与测试输出", level=2)
    add_code(
        doc,
        """$ python -m unittest discover -s tests -v
test_data_shapes_and_split ... ok
test_drop_missing_row ... ok
test_gd_matches_closed_form ... ok
test_metrics_on_perfect_prediction ... ok
test_outlier_lifts_the_line ... ok
test_prediction_interval_contains_estimate ... ok

Ran 6 tests in 0.087s
OK""",
        caption="代码 5  6 个单元测试全部通过",
    )

    add_heading(doc, "C. 数据与许可", level=2)
    add_body(
        doc,
        "数据来自课程网站第 5 章 playground（<https://relumeow.top/AIIntroduceCourse/ch5-ml/index.html>），"
        "为课程生成的教学数据；异常值与缺失值为刻意加入。数据版权归课程/原作者，本项目仅用于课程学习。"
        "代码以 MIT License 开源；报告与截图中的价格均为教学数据，不构成真实挂牌建议。",
    )

    add_heading(doc, "D. AI 使用声明", level=2)
    add_body(
        doc,
        "AI 助手参与了概念梳理、代码审查、边界情况讨论、图表/页面文案建议和报告文字润色；"
        "实验设计、数据切分、模型实现、数字复核和最终结论由作者完成。"
        "所有关键数字均由 `src/experiment.py` 输出并由 `tests/test_model.py` 覆盖；"
        "AI 提出的建议中有被采纳的，也有被数据否定的，报告 8.2 节给出了具体例子。",
    )

    doc.save(out_path)
    print(f"saved {out_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="https://github.com/")
    parser.add_argument("--out", default=str(DOCS / "实验报告.docx"))
    args = parser.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    build(args.repo, out)


if __name__ == "__main__":
    main()
