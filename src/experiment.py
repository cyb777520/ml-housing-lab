"""命令行复现脚本：打印主要结果，并把完整分析写入 results/summary.json。

用法：
    python -m src.experiment
"""

from __future__ import annotations

import json
from pathlib import Path

from .analysis import analyze, comparison
from .data import load_houses
from .linear_regression import fit_gradient_descent, fit_ols, metrics
from .data import prepare_split

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    rows = load_houses()
    print("=" * 78)
    print("二手房价格预测 · 一元线性回归实验")
    print("=" * 78)
    print(f"数据：{len(rows)} 条成交记录（训练/测试切分沿用课程网站）")
    print()
    print(comparison())
    print()

    result = analyze(clean=True, impute="median", area=96.0)
    print("【主模型】剔除 610 万异常值 + 缺失面积中位数填补")
    print(f"  方程        : {result['model']['equation']}")
    print(f"  训练集      : RMSE={result['metrics']['train']['rmse']:.2f} 万  "
          f"MAE={result['metrics']['train']['mae']:.2f} 万  R²={result['metrics']['train']['r2']:.4f}")
    print(f"  测试集      : RMSE={result['metrics']['test']['rmse']:.2f} 万  "
          f"MAE={result['metrics']['test']['mae']:.2f} 万  R²={result['metrics']['test']['r2']:.4f}")
    print(f"  5 折交叉验证: RMSE={result['cv']['five_fold']['rmse']:.2f} 万")
    print(f"  留一交叉验证: RMSE={result['cv']['loocv']['rmse']:.2f} 万")
    print(f"  96 ㎡ 估价  : {result['prediction']['estimate']:.2f} 万元 "
          f"(90% PI {result['prediction']['lower']:.2f} ~ {result['prediction']['upper']:.2f})")
    print(f"  GD 与 OLS 最大预测差: {result['max_gd_ols_diff']:.2e} 万元")
    print()

    print("【异常值对照】")
    dirty = analyze(clean=False, impute="median", area=96.0)
    print(f"  保留异常值时方程: {dirty['model']['equation']}")
    print(f"  96 ㎡ 估价      : {dirty['prediction']['estimate']:.2f} 万元")
    print(f"  LOOCV RMSE      : {dirty['cv']['loocv']['rmse']:.2f} 万元")
    print()

    print("【步数与学习率】")
    for item in result["sensitivity"]["steps"]:
        print(f"  steps={item['steps']:>3}  test RMSE={item['test_rmse']:>7.2f}  "
              f"slope={item['slope']:.4f}")
    print()
    for item in result["sensitivity"]["rates"]:
        print(f"  lr={item['lr']:.2f}  test RMSE={item['test_rmse']:>7.2f}  "
              f"slope={item['slope']:.4f}  converged={item['converged']}")

    out = ROOT / "results" / "summary.json"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print()
    print(f"完整结果已写入 {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
