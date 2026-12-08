"""把数据、模型、指标和图表所需的数据组织成一份可复用的分析结果。"""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable

import numpy as np

from .data import (
    House,
    cross_validate,
    leave_one_out,
    load_houses,
    prepare_split,
)
from .linear_regression import (
    fit_gradient_descent,
    fit_ols,
    metrics,
    prediction_interval,
)

DEFAULT_AREA = 96.0
DEFAULT_LR = 0.10
DEFAULT_EPOCHS = 500


def _r(value: float | None, digits: int = 6) -> float | None:
    if value is None:
        return None
    return round(float(value), digits)


def _metrics_dict(y_true, y_pred) -> dict:
    result = metrics(y_true, y_pred)
    return {
        "n": result["n"],
        "mse": _r(result["mse"]),
        "rmse": _r(result["rmse"]),
        "mae": _r(result["mae"]),
        "r2": _r(result["r2"]),
    }


def _model_summary(model) -> dict:
    return {
        "slope": _r(model.slope, 6),
        "intercept": _r(model.intercept, 6),
        "equation": model.equation,
        "n_epochs": model.n_epochs,
    }


@lru_cache(maxsize=16)
def _base_analysis(clean: bool, impute: str, epochs: int = DEFAULT_EPOCHS) -> dict:
    rows = load_houses()
    prep = prepare_split(rows, clean=clean, impute=impute)
    gd = fit_gradient_descent(
        prep.x_train, prep.y_train, learning_rate=DEFAULT_LR, epochs=epochs
    )
    ols = fit_ols(prep.x_train, prep.y_train)

    train_pred = gd.predict(prep.x_train)
    test_pred = gd.predict(prep.x_test)
    train_metrics = _metrics_dict(prep.y_train, train_pred)
    test_metrics = _metrics_dict(prep.y_test, test_pred)

    # 预测区间带：沿面积轴取 61 个点，展示“越靠近均值越窄”的喇叭口。
    band = []
    for area in np.linspace(35.0, 160.0, 61):
        pi = prediction_interval(gd, prep.x_train, prep.y_train, float(area))
        band.append(
            {
                "area": _r(area, 2),
                "estimate": _r(pi["estimate"], 3),
                "lower": _r(pi["lower"], 3),
                "upper": _r(pi["upper"], 3),
            }
        )

    points = prep.train_rows + prep.test_rows
    residuals = []
    for row in points:
        pred = float(gd.predict(row["area"]))
        residuals.append(
            {
                "area": row["area"],
                "price": row["price"],
                "predicted": _r(pred, 3),
                "residual": _r(row["price"] - pred, 3),
                "split": row["split"],
                "typo": row["typo"],
                "imputed": row["imputed"],
            }
        )

    # 损失曲线抽样到最多 101 个点，避免 JSON 太大。
    history = gd.loss_history
    if len(history) > 101:
        idx = np.linspace(0, len(history) - 1, 101).round().astype(int)
        loss = [{"epoch": int(i), "mse": _r(history[i]), "rmse": _r(np.sqrt(history[i]))} for i in idx]
    else:
        loss = [{"epoch": i, "mse": _r(v), "rmse": _r(np.sqrt(v))} for i, v in enumerate(history)]

    return {
        "config": {"clean": clean, "impute": impute, "learning_rate": DEFAULT_LR, "epochs": epochs},
        "data": {
            "n_total": len(rows),
            "n_train": prep.n_train,
            "n_test": prep.n_test,
            "median_area": _r(prep.median_area, 2),
            "missing_area": sum(1 for row in rows if row.area is None),
            "typo_count": sum(1 for row in rows if row.typo),
            "dropped": prep.dropped,
        },
        "model": _model_summary(gd),
        "ols": _model_summary(ols),
        "metrics": {"train": train_metrics, "test": test_metrics},
        "cv": {
            "five_fold": cross_validate(rows, clean=clean, impute=impute, folds=5),
            "loocv": leave_one_out(rows, clean=clean, impute=impute),
        },
        "points": points,
        "residuals": residuals,
        "line": [
            {"area": 35.0, "price": _r(gd.predict(35.0), 3)},
            {"area": 160.0, "price": _r(gd.predict(160.0), 3)},
        ],
        "band": band,
        "loss": loss,
        "max_gd_ols_diff": _r(float(np.max(np.abs(gd.predict(prep.x_train) - ols.predict(prep.x_train)))), 8),
    }


@lru_cache(maxsize=4)
def _sensitivity(clean: bool = True, impute: str = "median") -> dict:
    rows = load_houses()
    prep = prepare_split(rows, clean=clean, impute=impute)
    steps = []
    for n in [0, 1, 5, 10, 25, 50, 100, 500]:
        model = fit_gradient_descent(
            prep.x_train, prep.y_train, learning_rate=0.18, epochs=n
        )
        m = metrics(prep.y_test, model.predict(prep.x_test))
        steps.append(
            {
                "steps": n,
                "slope": _r(model.slope, 4),
                "intercept": _r(model.intercept, 3),
                "test_rmse": _r(m["rmse"], 3),
            }
        )
    rates = []
    for lr in [0.01, 0.05, 0.10, 0.18, 0.40, 0.80]:
        model = fit_gradient_descent(
            prep.x_train, prep.y_train, learning_rate=lr, epochs=500
        )
        m = metrics(prep.y_test, model.predict(prep.x_test))
        rates.append(
            {
                "lr": lr,
                "slope": _r(model.slope, 4),
                "test_rmse": _r(m["rmse"], 3),
                "converged": bool(np.isfinite(model.slope) and abs(model.slope) < 1000),
            }
        )
    return {"steps": steps, "rates": rates}


@lru_cache(maxsize=1)
def comparison() -> list[dict]:
    rows = load_houses()
    result = []
    for clean in [True, False]:
        for impute in ["median", "drop"]:
            prep = prepare_split(rows, clean=clean, impute=impute)
            model = fit_gradient_descent(
                prep.x_train, prep.y_train, learning_rate=DEFAULT_LR, epochs=500
            )
            train_m = metrics(prep.y_train, model.predict(prep.x_train))
            test_m = metrics(prep.y_test, model.predict(prep.x_test))
            cv5 = cross_validate(rows, clean=clean, impute=impute, folds=5)
            loo = leave_one_out(rows, clean=clean, impute=impute)
            result.append(
                {
                    "label": ("剔除异常值" if clean else "保留异常值")
                    + " + "
                    + ("中位数填补" if impute == "median" else "删除缺失行"),
                    "clean": clean,
                    "impute": impute,
                    "slope": _r(model.slope, 4),
                    "intercept": _r(model.intercept, 3),
                    "pred_96": _r(model.predict(96.0), 2),
                    "train_rmse": _r(train_m["rmse"], 2),
                    "test_rmse": _r(test_m["rmse"], 2),
                    "test_r2": _r(test_m["r2"], 4),
                    "cv5_rmse": _r(cv5["rmse"], 2),
                    "loocv_rmse": _r(loo["rmse"], 2),
                }
            )
    return result


def analyze(clean: bool = True, impute: str = "median", area: float = DEFAULT_AREA) -> dict:
    """返回前端 / 实验脚本共用的完整分析结果。"""
    if not 30.0 <= area <= 170.0:
        raise ValueError("面积需要在 30 到 170 平方米之间")
    base = dict(_base_analysis(clean, impute))
    prep = prepare_split(load_houses(), clean=clean, impute=impute)
    model = fit_gradient_descent(
        prep.x_train, prep.y_train, learning_rate=DEFAULT_LR, epochs=DEFAULT_EPOCHS
    )
    pi = prediction_interval(model, prep.x_train, prep.y_train, area)
    base["prediction"] = {
        "area": area,
        "estimate": _r(pi["estimate"], 2),
        "lower": _r(pi["lower"], 2),
        "upper": _r(pi["upper"], 2),
        "unit_price": _r(pi["estimate"] / area, 3),
        "standard_error": _r(pi["standard_error"], 3),
        "confidence": 0.90,
        "t": _r(pi["t"], 3),
        "df": pi["df"],
    }
    base["prediction_stats"] = {
        "x_mean": _r(prep.x_train.mean(), 4),
        "sxx": _r(float(np.sum((prep.x_train - prep.x_train.mean()) ** 2)), 4),
        "residual_std": _r(pi["residual_std"], 4),
        "df": pi["df"],
        "t": _r(pi["t"], 3),
        "n_train": prep.n_train,
    }
    base["sensitivity"] = _sensitivity(clean, impute)
    base["comparison"] = comparison()
    return base


def pretty_report() -> str:
    lines = []
    for row in comparison():
        lines.append(
            f"{row['label']:<22} slope={row['slope']:>7.4f} "
            f"pred96={row['pred_96']:>7.2f} testRMSE={row['test_rmse']:>6.2f} "
            f"LOOCV={row['loocv_rmse']:>6.2f} 5CV={row['cv5_rmse']:>6.2f}"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(pretty_report())
