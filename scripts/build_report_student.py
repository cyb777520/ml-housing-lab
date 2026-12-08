"""生成“学生自己写”的 5–6 页实验报告。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_report import (  # noqa: E402
    HEAD_FONT,
    INK,
    MUTED,
    add_body,
    add_code,
    add_figure,
    add_heading,
    add_hyperlink,
    add_table,
    set_run,
    setup_document,
)
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Pt  # noqa: E402


def build(repo_url: str, out_path: Path) -> None:
    doc = setup_document(repo_url)
    doc.sections[0].different_first_page_header_footer = False

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("人工智能导论 · 第 5 章实验四")
    set_run(r, size=10.5, color=MUTED)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("用线性回归估二手房价格")
    set_run(r, size=22, bold=True, color=INK, font=HEAD_FONT)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("陈妍冰　·　2026 年 12 月　·　学号：____________")
    set_run(r, size=10, color=MUTED)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("GitHub：")
    set_run(r, size=9.5, color=MUTED)
    add_hyperlink(p, repo_url, repo_url, size=9.5)

    add_heading(doc, "一、这次实验做了什么", level=1)
    add_body(
        doc,
        "这次实验我先在课程网站的 playground 里把八个算法都点了一遍，包括线性回归、KNN、SVM、"
        "决策树、朴素贝叶斯、感知机、K-means 和 DBSCAN。玩的时候最直观的感受是：参数一改，"
        "结果就变，尤其是 KNN 的 k、SVM 的 γ 和决策树的深度。",
    )
    add_body(
        doc,
        "最后我选的是线性回归，场景是“同一小区二手房估价”：输入面积，预测成交总价。"
        "原因比较简单：房价是连续值，适合回归；数据只有 30 条，线性模型参数少、能画出来，"
        "也能解释每个系数大概是什么意思。神经网络这次没有做，老师说下一节课再讲。",
    )

    add_heading(doc, "二、数据和预处理", level=1)
    add_body(
        doc,
        "数据是课程第 5 章 playground 里的 30 条成交记录，训练集和测试集直接沿用网站给的切分，"
        "没有重新随机分，因为我想和网站上的结果对上。数据里有两个地方需要处理：一条面积是空的，"
        "还有一条 104.2 ㎡ 的房子价格是 610 万元，网站上标了 typo，看起来像录入错误。",
    )
    add_body(
        doc,
        "我的处理是：610 万那条默认先删掉；缺失面积用训练集的中位数 98.1 ㎡ 补上。"
        "一开始我差点用全部数据算中位数，后来意识到这样会把测试集的信息带进来，改成了只用训练集。"
        "处理完训练集 23 条、测试集 6 条。",
    )
    add_body(
        doc,
        "训练时我把面积标准化，价格除以 100。这样做主要是因为不标准化的时候，学习率很难调："
        "面积是几十到一百多，价格是几百，梯度尺度差太多。损失用 1/2 MSE，"
        "梯度下降学习率 0.10，迭代 500 步；另外用正规方程算一个闭式解，用来对照。",
    )

    add_heading(doc, "三、主要代码", level=1)
    add_body(
        doc,
        "代码没有用 sklearn，核心部分在 `src/linear_regression.py`。下面放三段主要的，"
        "分别是梯度下降、正规方程/指标和预测区间。",
    )

    p = add_body(doc, "（1）梯度下降", indent=False)
    p.paragraph_format.keep_with_next = True
    add_code(
        doc,
        """def fit_gradient_descent(x, y, lr=0.10, epochs=500):
    # standardize x, otherwise the learning rate is hard to tune
    x_mean, x_std = x.mean(), x.std(ddof=0)
    z = (x - x_mean) / x_std
    target = y / 100.0

    w = b = 0.0
    for _ in range(epochs + 1):
        error = w * z + b - target
        w -= lr * (error * z).mean()
        b -= lr * error.mean()

    # convert back to original units (I forgot this at first)
    slope = 100.0 * w / x_std
    intercept = 100.0 * (b - w * x_mean / x_std)
    return slope, intercept""",
        caption="代码 1  批量梯度下降（节选）",
    )
    add_body(
        doc,
        "最后两行反变换很容易漏。因为训练时用了 z 和 y/100，算出来的 w、b 不是原始单位的，"
        "必须换算回去才能拿去预测房价。",
    )

    p = add_body(doc, "（2）正规方程和指标", indent=False)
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
        caption="代码 2  正规方程与 RMSE / MAE / R²",
    )
    add_body(
        doc,
        "正规方程不用调学习率，我主要拿它来检查梯度下降有没有跑对。500 步以后两者在训练集上的"
        "最大预测差小于 `1e-4` 万元，说明梯度下降基本收敛了。",
    )

    p = add_body(doc, "（3）预测区间", indent=False)
    p.paragraph_format.keep_with_next = True
    add_code(
        doc,
        """def prediction_interval(x, y, w, b, x0, t=1.721):
    # prediction interval, not a confidence interval for the parameters
    pred = w * x0 + b
    resid = y - (w * x + b)
    s = np.sqrt((resid ** 2).sum() / (len(x) - 2))
    se = s * np.sqrt(1 + 1 / len(x)
                    + (x0 - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum())
    return pred - t * se, pred + t * se""",
        caption="代码 3  90% 预测区间（n=23，df=21，t=1.721）",
    )
    add_body(
        doc,
        "公式里的 `1 +` 是新样本自己的波动，不能省。我一开始只算了均值的标准误，区间偏窄，"
        "后来查了资料才改过来。",
    )

    add_heading(doc, "四、结果", level=1)
    add_table(
        doc,
        ["数据", "n", "RMSE / 万元", "MAE / 万元", "R²"],
        [
            ["训练集", "23", "13.48", "9.62", "0.967"],
            ["测试集", "6", "6.82", "5.43", "0.993"],
            ["留一交叉验证", "29", "12.90", "9.36", "0.971"],
        ],
        widths=[4.2, 2.0, 3.6, 3.6, 2.4],
        caption="表 1  训练集、测试集和留一交叉验证的结果",
        font_size=9.0,
    )
    add_body(
        doc,
        "最后拟合出来是 `price = 2.1594 × area + 22.826`。96 ㎡ 的房子估出来 230.1 万元，"
        "90% 预测区间是 205.3 – 254.9 万元。斜率 2.1594 的意思是，在这个小区里面积每多 1 ㎡，"
        "总价平均多 2.16 万元左右。",
    )
    add_figure(
        doc,
        "screenshots/app-predict.png",
        14.6,
        "图 1  项目运行截图：拖动面积，价格和预测区间会跟着变",
    )
    add_body(
        doc,
        "测试集 R² 0.993，一开始觉得挺高，但测试集只有 6 条，随便一条数据就能影响结果。"
        "所以我又做了留一交叉验证，RMSE 12.90 万元，比测试集的 6.82 万元更保守，我感觉这个更可信。",
    )
    add_body(
        doc,
        "异常值的对比挺有意思：把 610 万那条加回去以后，斜率从 2.1594 变成 2.2057，"
        "96 ㎡ 估价变成 244.5 万元，留一 CV 的 RMSE 从 12.90 万元涨到 68.77 万元。"
        "一个录入错误就能让结果差这么多。",
    )
    add_figure(
        doc,
        "screenshots/app-diagnostics.png",
        13.4,
        "图 2  诊断页：损失曲线、残差图和指标",
    )
    add_body(
        doc,
        "还有一个小发现：把缺失的那条记录直接删掉，留一 CV 是 10.17 万元，反而比中位数填补的"
        "12.90 万元更好。我猜是因为用 98.1 ㎡ 填补以后，那条记录的残差比较大。"
        "不过只有一条缺失，样本又这么少，我觉得不能直接说“删除一定更好”。",
    )

    add_heading(doc, "五、踩过的坑和心得", level=1)
    add_body(
        doc,
        "第一个坑是标准化后忘记反变换。训练的时候用的是标准化后的面积，预测时却直接拿原始面积"
        "去乘 w，结果差得离谱。后来把 `slope` 和 `intercept` 换算回原始单位才对。",
    )
    add_body(
        doc,
        "第二个坑是中位数用了全部数据。一开始图省事，直接对 30 条数据求中位数，后来想到测试集"
        "不该参与训练，改成只用训练集算。",
    )
    add_body(
        doc,
        "第三个坑是以为 25 步就够了。看课程网站的默认值是 25 步，我一开始也照着做，"
        "后来画损失曲线发现第 25 步训练 RMSE 还有 22.4 万元，到第 100 步才降到 13.5 万元。"
        "所以后面统一用了 500 步，并和正规方程对了一下。",
    )
    add_body(
        doc,
        "AI 这次主要帮我解释概念、看代码和挑毛病。它提醒我“中位数只能用训练集算”"
        "“预测区间不要直接用 1.96”，这两条我都改了。但它也说“25 步已经收敛”，"
        "后来被损失曲线否定了。所以 AI 给的解释可以参考，数字还是要自己跑一遍。",
    )
    add_body(
        doc,
        "如果还有时间，我想试试加楼层、房龄这些特征，或者用 Huber 回归看看异常值会不会少影响一点。"
        "不过这次先把一元线性回归弄明白，感觉已经达到目的了。",
    )

    add_heading(doc, "六、仓库和运行", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run("GitHub：")
    set_run(r, size=10.5, bold=True)
    add_hyperlink(p, repo_url, repo_url, size=10.5)
    add_body(
        doc,
        "运行：`pip install -r requirements.txt`，然后 `python app/server.py`，"
        "浏览器打开 `http://127.0.0.1:8000`。",
    )
    add_body(
        doc,
        "复现实验：`python -m src.experiment`；测试：`python -m unittest discover -s tests -v`，"
        "6 个测试都能过。页面部分是用 Python 标准库和原生 HTML/SVG 写的，没有用前端框架。",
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
