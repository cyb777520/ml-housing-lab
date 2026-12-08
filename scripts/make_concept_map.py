"""生成报告用的“线性回归知识表达系统”概念图（不依赖 matplotlib）。"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "concept-map.png"

W, H = 1600, 1000
BG = "#f3efe6"
INK = "#14211d"
MUTED = "#6d766e"
PAPER = "#fffdf8"
LINE = "#d9d2c4"
CORAL = "#df5531"
TEAL = "#1f7a6c"
GOLD = "#e1ad3f"
BLUE = "#35658f"

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = current + char
        if draw.textlength(candidate, font=fnt) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines


def box(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    number: str,
    title: str,
    body: str,
    color: str,
) -> None:
    draw.rounded_rectangle((x + 5, y + 7, x + w + 5, y + h + 7), radius=18, fill="#e6dfd1")
    draw.rounded_rectangle((x, y, x + w, y + h), radius=18, fill=PAPER, outline=LINE, width=2)
    draw.rounded_rectangle((x, y, x + 8, y + h), radius=4, fill=color)
    draw.ellipse((x + 26, y + 24, x + 58, y + 56), fill=color)
    draw.text((x + 34, y + 31), number, fill="#fffdf8", font=font(15, True), anchor="mm")
    draw.text((x + 72, y + 26), title, fill=INK, font=font(23, True))
    fnt = font(16)
    lines = wrap(draw, body, fnt, w - 48)
    ty = y + 70
    for line in lines[:4]:
        draw.text((x + 26, ty), line, fill=MUTED, font=fnt)
        ty += 25


def arrow(draw: ImageDraw.ImageDraw, start, end, color=INK, width=3, label=None) -> None:
    draw.line((start, end), fill=color, width=width)
    (x1, y1), (x2, y2) = start, end
    dx, dy = x2 - x1, y2 - y1
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    tip = (x2, y2)
    left = (x2 - ux * 14 + px * 6, y2 - uy * 14 + py * 6)
    right = (x2 - ux * 14 - px * 6, y2 - uy * 14 - py * 6)
    draw.polygon([tip, left, right], fill=color)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        tw = draw.textlength(label, font=font(13))
        draw.rounded_rectangle((mx - tw / 2 - 7, my - 13, mx + tw / 2 + 7, my + 8), radius=8, fill=BG)
        draw.text((mx, my - 2), label, fill=MUTED, font=font(13), anchor="mm")


def main() -> None:
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)

    # 背景网格
    for x in range(0, W, 48):
        draw.line((x, 0, x, H), fill="#ece6d9", width=1)
    for y in range(0, H, 48):
        draw.line((0, y, W, y), fill="#ece6d9", width=1)

    draw.text((70, 54), "线性回归 · 知识表达系统", fill=INK, font=font(46, True))
    draw.text(
        (72, 118),
        "把“帮家里估一套二手房”拆成一条可计算、可验证、可解释的链路",
        fill=MUTED,
        font=font(19),
    )
    draw.line((72, 160, 1528, 160), fill=LINE, width=2)

    # 上排
    box(draw, 70, 210, 330, 170, "01", "问题定义", "输入面积，输出总价；目标是一个连续数值，因此是回归而不是分类。", CORAL)
    box(draw, 455, 210, 330, 170, "02", "数据与切分", "30 条成交记录；沿用课程 23 / 6 切分；1 条缺失、1 条异常。", BLUE)
    box(draw, 840, 210, 330, 170, "03", "特征与标签", "特征 x = 面积；标签 y = 成交总价；单位统一为 ㎡ 与万元。", TEAL)
    box(draw, 1225, 210, 305, 170, "04", "模型假设", "y = wx + b + ε；假设关系近似线性，误差独立同分布。", GOLD)

    # 下排（从右往左）
    box(draw, 1225, 500, 305, 170, "05", "损失函数", "1/2 MSE：对大误差更敏感；训练时 y 除以 100 以稳定梯度。", CORAL)
    box(draw, 840, 500, 330, 170, "06", "优化", "批量梯度下降；对照正规方程闭式解；学习率 0.10，500 步。", TEAL)
    box(draw, 455, 500, 330, 170, "07", "评估", "RMSE / MAE / R²；单次测试 + 5 折 CV + 留一 CV。", BLUE)
    box(draw, 70, 500, 330, 170, "08", "误差分析", "异常值杠杆、缺失值填补、残差图、90% 预测区间。", GOLD)

    # 横向箭头
    arrow(draw, (404, 295), (447, 295), label="清洗")
    arrow(draw, (789, 295), (832, 295), label="定义")
    arrow(draw, (1174, 295), (1217, 295), label="建模")
    arrow(draw, (1377, 384), (1377, 492), label="求梯度")
    arrow(draw, (1217, 585), (1178, 585), label="更新")
    arrow(draw, (832, 585), (793, 585), label="样本外")
    arrow(draw, (447, 585), (408, 585), label="诊断")

    # 结论带
    draw.rounded_rectangle((70, 738, 1530, 840), radius=18, fill=INK)
    draw.text((100, 758), "结论", fill=GOLD, font=font(17, True))
    draw.text(
        (170, 754),
        "96 ㎡ ≈ 230.1 万元；90% 预测区间 205.3 – 254.9 万元；保留异常值会变成 244.5 万元。",
        fill="#fffdf8",
        font=font(22, True),
    )
    draw.text(
        (100, 802),
        "可复核：src/experiment.py 输出 results/summary.json；tests/ 中 6 个单元测试覆盖数据切分、闭式解、区间与异常值效应。",
        fill="#cfc7b8",
        font=font(14),
    )

    # 底部注脚
    draw.text((72, 884), "AI 辅助方式", fill=CORAL, font=font(15, True))
    draw.text(
        (72, 912),
        "用对话梳理“假设—损失—优化—评估”的概念图；让 AI 扮演审稿人，专门挑数据泄漏、异常值和区间解释的漏洞；",
        fill=MUTED,
        font=font(14),
    )
    draw.text(
        (72, 938),
        "所有数字回到代码与测试复核，AI 不替代实验。",
        fill=MUTED,
        font=font(14),
    )
    draw.text((1528, 912), "ML LAB / 05", fill=INK, font=font(13, True), anchor="ra")
    draw.text((1528, 938), "2026 · 人工智能导论", fill=MUTED, font=font(13), anchor="ra")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT, "PNG")
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
