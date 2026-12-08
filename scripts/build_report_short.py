"""生成精简版课程作业报告（约 4–5 页）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_report import (  # noqa: E402
    BODY_FONT,
    CORAL,
    HEAD_FONT,
    INK,
    MUTED,
    TEAL,
    add_body,
    add_code,
    add_figure,
    add_heading,
    add_hyperlink,
    add_table,
    para_border,
    set_run,
    setup_document,
)
from docx.shared import Pt  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402


def build(repo_url: str, out_path: Path) -> None:
    doc = setup_document(repo_url)
    doc.sections[0].different_first_page_header_footer = False

    # 标题区
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("人工智能导论 · 第 5 章实验四")
    set_run(r, size=10, bold=True, color=TEAL, font=HEAD_FONT)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("基于线性回归的二手房价格预测")
    set_run(r, size=24, bold=True, color=INK, font=HEAD_FONT)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("陈妍冰　·　2026 年 12 月　·　学号：____________")
    set_run(r, size=9.5, color=MUTED)
    r = p.add_run("　　GitHub：")
    set_run(r, size=9.5, color=MUTED)
    add_hyperlink(p, repo_url, repo_url, size=9.5)
    para_border(p, color="DF5531", size="8", sides=("bottom",))

    add_heading(doc, "一、实验任务", level=1)
    add_body(
        doc,
        "在课程 playground 中操作线性回归、KNN、SVM、决策树、朴素贝叶斯、感知机、K-means 和 DBSCAN，"
        "观察参数对结果的影响；然后针对“同一小区二手房估价”这一具体场景，用一元线性回归完成一次完整实验。"
        "本次不涉及神经网络。",
    )
    add_body(
        doc,
        "选择线性回归的原因：房价是连续值，适合回归；样本只有 30 条，线性模型参数少、可解释；"
        "还能顺便练习梯度下降、交叉验证和预测区间。",
    )

    add_heading(doc, "二、数据与方法", level=1)
    add_body(
        doc,
        "数据来自课程第 5 章 playground 的 30 条成交记录，训练/测试切分沿用网站。"
        "其中 1 条面积缺失，1 条价格为 610 万元（课程标记的录入错误）。默认剔除异常值，"
        "缺失面积用训练集中位数 98.1 ㎡ 填补，清洗后训练/测试为 23/6 条。"
        "所有均值、标准差、中位数都只用训练集计算，避免测试集信息泄漏。",
    )
    add_body(
        doc,
        "模型为 `price = w × area + b`，损失用 1/2 MSE。训练时对面积做标准化、价格除以 100，"
        "用批量梯度下降（学习率 0.10，500 步）；同时用正规方程闭式解做数值对照。"
        "评估看 RMSE、MAE、R²，并补充留一交叉验证，避免 6 条测试集的偶然性。",
    )
    add_heading(doc, "三、核心代码", level=1)
    add_body(
        doc,
        "完整实现见仓库 `src/linear_regression.py`，这里保留主模型最关键的三个部分。"
        "训练时先对面积标准化、对价格除以 100，否则固定学习率很难同时让斜率和截距稳定。",
    )
    p = add_body(doc, "（1）批量梯度下降", indent=False)
    p.paragraph_format.keep_with_next = True
    add_code(
        doc,
        """def fit_gradient_descent(x, y, lr=0.10, epochs=500):
    x_mean, x_std = x.mean(), x.std(ddof=0)
    z = (x - x_mean) / x_std
    target = y / 100.0
    w = b = 0.0
    for _ in range(epochs + 1):
        error = w * z + b - target          # residual
        w -= lr * (error * z).mean()        # gradient of 1/2 MSE
        b -= lr * error.mean()
    # convert back to original units
    slope = 100.0 * w / x_std
    intercept = 100.0 * (b - w * x_mean / x_std)
    return slope, intercept""",
        caption="代码 1  梯度下降与参数反变换",
    )
    add_body(
        doc,
        "反变换这一步很容易漏：如果直接把标准化空间的 w、b 当成原始参数，预测值会差一个数量级。",
    )

    p = add_body(doc, "（2）正规方程与指标", indent=False)
    p.paragraph_format.keep_with_next = True
    add_code(
        doc,
        """def fit_ols(x, y):
    A = np.c_[x, np.ones_like(x)]
    slope, intercept = np.linalg.lstsq(A, y, rcond=None)[0]
    return slope, intercept

def metrics(y, pred):
    err = y - pred
    return {
        "RMSE": np.sqrt((err ** 2).mean()),
        "MAE": np.abs(err).mean(),
        "R2": 1 - (err ** 2).sum() / ((y - y.mean()) ** 2).sum(),
    }""",
        caption="代码 2  正规方程闭式解与 RMSE / MAE / R²",
    )
    add_body(
        doc,
        "正规方程不需要学习率，用来检验梯度下降是否收敛：500 步后两者在训练集上的最大预测差小于 `1e-4` 万元。",
    )

    p = add_body(doc, "（3）90% 预测区间", indent=False)
    p.paragraph_format.keep_with_next = True
    add_code(
        doc,
        """def prediction_interval(x, y, w, b, x0, t=1.721):
    pred = w * x0 + b
    resid = y - (w * x + b)
    s = np.sqrt((resid ** 2).sum() / (len(x) - 2))
    se = s * np.sqrt(1 + 1 / len(x)
                    + (x0 - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum())
    return pred - t * se, pred + t * se""",
        caption="代码 3  新样本的预测区间（n=23，df=21，90% 双侧 t=1.721）",
    )
    add_body(
        doc,
        "公式里 `1 +` 这一项表示新样本自身的随机波动，不能省。它让 96 ㎡ 的区间达到约 ±24.8 万元，"
        "比只报一个点估计更诚实。",
    )

    add_heading(doc, "四、实验结果", level=1)
    add_table(
        doc,
        ["数据", "n", "RMSE / 万元", "MAE / 万元", "R²"],
        [
            ["训练集", "23", "13.48", "9.62", "0.967"],
            ["测试集", "6", "6.82", "5.43", "0.993"],
            ["留一交叉验证", "29", "12.90", "9.36", "0.971"],
        ],
        widths=[4.2, 2.0, 3.6, 3.6, 2.4],
        caption="表 1  主模型指标",
        font_size=9.0,
    )
    add_body(
        doc,
        "拟合方程为 `price = 2.1594 × area + 22.826`。96 ㎡ 的估价为 230.1 万元，"
        "90% 预测区间 205.3 – 254.9 万元。测试集 R² 0.993 看起来很高，但只有 6 条测试数据；"
        "留一 CV 的 RMSE 12.90 万元更保守，也更可信。",
    )
    add_figure(
        doc,
        "screenshots/app-predict.png",
        14.8,
        "图 1  项目运行截图：拖动面积实时给出估价、预测区间和拟合线",
    )
    add_body(
        doc,
        "对照实验最能说明数据质量的影响：保留 610 万元异常值时，斜率从 2.1594 变为 2.2057，"
        "96 ㎡ 估价变成 244.5 万元，留一 CV RMSE 从 12.90 万元涨到 68.77 万元。"
        "删除缺失行后 LOOCV 为 10.17 万元，反而比中位数填补更好；这说明在小数据上，"
        "“填补”不一定优于“删除”，两种处理都应报告。",
    )
    add_figure(
        doc,
        "screenshots/app-diagnostics.png",
        13.6,
        "图 2  诊断页：损失曲线、残差图与训练/测试/LOOCV 指标",
    )

    add_heading(doc, "五、总结与心得", level=1)
    add_body(
        doc,
        "这次实验最大的收获不是记住公式，而是把“数据清洗—模型—训练—评估—误差分析”串了起来。"
        "梯度下降 500 步后与正规方程的结果一致，说明实现没有方向性错误；"
        "但真正影响结论的是数据：一个 610 万元的错误挂牌，就能让同一套房子的估价差 14.4 万元。"
        "另外，单次测试 R² 很高并不代表模型可靠，小样本必须结合交叉验证和预测区间一起看。",
    )
    add_body(
        doc,
        "AI 在这次作业里主要用来解释概念、检查代码和质疑结论。例如它提醒我“中位数只能用训练集算”"
        "“预测区间不要直接用 1.96”；但它也一度说“25 步已经收敛”，后来被损失曲线否定——"
        "第 25 步训练 RMSE 还有 22.4 万元，第 100 步才到 13.5 万元。"
        "所以 AI 适合当陪练，数字还是要回到代码和图表复核。",
    )

    add_heading(doc, "六、仓库与运行", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run("GitHub：")
    set_run(r, size=10.5, bold=True)
    add_hyperlink(p, repo_url, repo_url, size=10.5)
    add_body(
        doc,
        "运行：`pip install -r requirements.txt`，然后 `python app/server.py`，浏览器打开 "
        "`http://127.0.0.1:8000`。复现实验：`python -m src.experiment`；"
        "测试：`python -m unittest discover -s tests -v`。",
    )
    add_body(
        doc,
        "项目结构：`app/` 是交互页面与服务，`src/` 是模型、数据与实验代码，`tests/` 有 6 个单元测试，"
        "`screenshots/` 是运行截图，`results/summary.json` 是完整运行的输出。",
    )
    add_body(
        doc,
        "测试结果：`Ran 6 tests in 0.087s — OK`。测试覆盖数据切分、缺失值、梯度下降与闭式解一致性、"
        "指标、预测区间和异常值效应。",
    )

    doc.save(out_path)
    print(f"saved {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="https://github.com/cyb777520/ml-housing-lab")
    parser.add_argument("--out", default=str(ROOT / "docs" / "实验报告_精简版.docx"))
    args = parser.parse_args()
    build(args.repo, Path(args.out))


if __name__ == "__main__":
    main()
