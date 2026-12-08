"""从零实现的一元线性回归：梯度下降、正规方程、评估与预测区间。

这个模块只依赖 NumPy，不调用 scikit-learn。它对应课程网站
“线性回归 · 房价预测” playground 中的模型，但把参数、损失曲线、
异常值影响和不确定性都显式地算了出来。

约定
----
x : 房屋面积（平方米）
y : 成交总价（万元）
模型 : y_hat = slope * x + intercept

为了让梯度下降稳定，训练时对 x 做标准化，并把 y 除以 100。
损失使用 1/2 MSE，因此梯度里不会出现因子 2；这和课程网站的
教学实现一致。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import sqrt
from typing import Iterable, Sequence

import numpy as np


# 90% 与 95% 双侧 t 临界值（df = 1..30）。样本很小，不能直接拿 1.96 代替。
_T_CRIT = {
    0.90: {
        1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015,
        6: 1.943, 7: 1.895, 8: 1.860, 9: 1.833, 10: 1.812,
        11: 1.796, 12: 1.782, 13: 1.771, 14: 1.761, 15: 1.753,
        16: 1.746, 17: 1.740, 18: 1.734, 19: 1.729, 20: 1.725,
        21: 1.721, 22: 1.717, 23: 1.714, 24: 1.711, 25: 1.708,
        26: 1.706, 27: 1.703, 28: 1.701, 29: 1.699, 30: 1.697,
    },
    0.95: {
        1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
        6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
        16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
        21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
        26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
    },
}


@dataclass
class LinearModel:
    """一元线性模型，参数已经换算回“万元 / 平方米”的原始单位。"""

    slope: float
    intercept: float
    x_mean: float
    x_std: float
    loss_history: list[float] = field(default_factory=list)
    n_epochs: int = 0

    def predict(self, x: float | Sequence[float] | np.ndarray) -> float | np.ndarray:
        arr = np.asarray(x, dtype=float)
        pred = self.slope * arr + self.intercept
        return float(pred) if pred.ndim == 0 else pred

    @property
    def equation(self) -> str:
        sign = "+" if self.intercept >= 0 else "−"
        return f"price = {self.slope:.4f} × area {sign} {abs(self.intercept):.3f}"

    def as_dict(self) -> dict:
        return {
            "slope": self.slope,
            "intercept": self.intercept,
            "x_mean": self.x_mean,
            "x_std": self.x_std,
            "n_epochs": self.n_epochs,
            "equation": self.equation,
        }


def _as_arrays(x: Iterable[float], y: Iterable[float]) -> tuple[np.ndarray, np.ndarray]:
    x_arr = np.asarray(list(x), dtype=float)
    y_arr = np.asarray(list(y), dtype=float)
    if x_arr.shape != y_arr.shape:
        raise ValueError("x 与 y 的长度必须相同")
    if x_arr.size < 2:
        raise ValueError("至少需要 2 个样本")
    if not np.all(np.isfinite(x_arr)) or not np.all(np.isfinite(y_arr)):
        raise ValueError("x 与 y 不能包含 NaN 或无穷大")
    return x_arr, y_arr


def fit_gradient_descent(
    x: Iterable[float],
    y: Iterable[float],
    learning_rate: float = 0.10,
    epochs: int = 500,
) -> LinearModel:
    """用批量梯度下降拟合 y = slope*x + intercept。

    x 先标准化，y 除以 100；损失是 1/2 MSE。返回的 loss_history
    已换算成原始单位的 MSE（万元²），便于画图。
    """
    x_arr, y_arr = _as_arrays(x, y)
    if learning_rate <= 0:
        raise ValueError("learning_rate 必须为正数")
    if epochs < 0:
        raise ValueError("epochs 不能为负")

    x_mean = float(x_arr.mean())
    x_std = float(x_arr.std(ddof=0)) or 1.0
    z = (x_arr - x_mean) / x_std
    target = y_arr / 100.0

    w = 0.0  # 标准化空间中的斜率
    b = 0.0  # 标准化空间中的截距
    losses: list[float] = []

    for epoch in range(epochs + 1):
        error = w * z + b - target
        mse_scaled = float(np.mean(error * error))
        losses.append(mse_scaled * 10_000.0)  # 回到“万元²”
        if epoch == epochs:
            break
        # 1/2 MSE 的梯度，已经约掉平方项的 2
        dw = float(np.mean(error * z))
        db = float(np.mean(error))
        w -= learning_rate * dw
        b -= learning_rate * db
        if not np.isfinite(w) or not np.isfinite(b):
            losses.append(float("inf"))
            break

    slope = 100.0 * w / x_std
    intercept = 100.0 * (b - w * x_mean / x_std)
    return LinearModel(
        slope=float(slope),
        intercept=float(intercept),
        x_mean=x_mean,
        x_std=x_std,
        loss_history=losses,
        n_epochs=epochs,
    )


def fit_ols(x: Iterable[float], y: Iterable[float]) -> LinearModel:
    """最小二乘闭式解，作为梯度下降的数值参照。"""
    x_arr, y_arr = _as_arrays(x, y)
    design = np.column_stack([x_arr, np.ones_like(x_arr)])
    slope, intercept = np.linalg.lstsq(design, y_arr, rcond=None)[0]
    return LinearModel(
        slope=float(slope),
        intercept=float(intercept),
        x_mean=float(x_arr.mean()),
        x_std=float(x_arr.std(ddof=0)) or 1.0,
        loss_history=[],
        n_epochs=0,
    )


def metrics(y_true: Iterable[float], y_pred: Iterable[float]) -> dict:
    """回归指标：MSE、RMSE、MAE、R²。"""
    actual = np.asarray(list(y_true), dtype=float)
    pred = np.asarray(list(y_pred), dtype=float)
    if actual.shape != pred.shape:
        raise ValueError("y_true 与 y_pred 的长度必须相同")
    if actual.size == 0:
        raise ValueError("指标至少需要 1 个样本")
    residual = actual - pred
    sse = float(np.sum(residual ** 2))
    sst = float(np.sum((actual - actual.mean()) ** 2))
    return {
        "n": int(actual.size),
        "mse": sse / actual.size,
        "rmse": sqrt(sse / actual.size),
        "mae": float(np.mean(np.abs(residual))),
        "r2": None if sst == 0 else 1.0 - sse / sst,
    }


def t_critical(df: int, confidence: float = 0.90) -> float:
    """返回双侧 t 临界值；超出表范围时退化为正态近似。"""
    if confidence not in _T_CRIT:
        raise ValueError("目前只支持 0.90 与 0.95 两种置信水平")
    if df <= 0:
        return float("nan")
    return _T_CRIT[confidence].get(df, 1.645 if confidence == 0.90 else 1.96)


def prediction_interval(
    model: LinearModel,
    x_train: Iterable[float],
    y_train: Iterable[float],
    x_new: float,
    confidence: float = 0.90,
) -> dict:
    """新样本的预测区间（不是置信区间）。

    PI = y_hat ± t * s * sqrt(1 + 1/n + (x0-xbar)^2 / Sxx)
    其中 s 是训练残差的标准差，自由度为 n-2。
    """
    x_arr = np.asarray(list(x_train), dtype=float)
    y_arr = np.asarray(list(y_train), dtype=float)
    n = x_arr.size
    if n < 3:
        raise ValueError("预测区间至少需要 3 个训练样本")
    residual = y_arr - model.predict(x_arr)
    dof = n - 2
    s = sqrt(float(np.sum(residual ** 2)) / dof)
    sxx = float(np.sum((x_arr - x_arr.mean()) ** 2))
    if sxx == 0:
        raise ValueError("x 没有方差，无法计算预测区间")
    estimate = float(model.predict(x_new))
    se = s * sqrt(1.0 + 1.0 / n + (x_new - float(x_arr.mean())) ** 2 / sxx)
    t = t_critical(dof, confidence)
    return {
        "estimate": estimate,
        "lower": estimate - t * se,
        "upper": estimate + t * se,
        "standard_error": se,
        "residual_std": s,
        "df": dof,
        "t": t,
        "confidence": confidence,
    }
