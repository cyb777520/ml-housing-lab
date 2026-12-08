"""数据加载、清洗、切分与交叉验证。

数据来自课程网站第 5 章 playground 的 data.json，共 30 条同一小区的
二手房成交记录。原数据刻意放入了两类“脏数据”：

* 一条面积为空的记录（需要填补或删除）；
* 一条价格 610 万元的录入错误（由 typo 字段标记，需要剔除）。

训练集 / 测试集沿用网站预先给出的 split，保证本实验与 playground
可以在同一把尺子上比较。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import numpy as np

from .linear_regression import LinearModel, fit_ols, metrics

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "houses.csv"


@dataclass
class House:
    id: int
    area: float | None
    price: float
    split: str
    typo: bool = False

    def as_dict(self, area_used: float | None = None, imputed: bool = False) -> dict:
        area = self.area if area_used is None else area_used
        return {
            "id": self.id,
            "area": area,
            "price": self.price,
            "split": self.split,
            "typo": self.typo,
            "imputed": imputed,
        }


@dataclass
class Prepared:
    train_rows: list[dict]
    test_rows: list[dict]
    x_train: np.ndarray
    y_train: np.ndarray
    x_test: np.ndarray
    y_test: np.ndarray
    median_area: float
    dropped: int = 0

    @property
    def n_train(self) -> int:
        return int(self.x_train.size)

    @property
    def n_test(self) -> int:
        return int(self.x_test.size)


def load_houses(path: str | Path | None = None) -> list[House]:
    path = Path(path or DATA_PATH)
    rows: list[House] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for raw in csv.DictReader(fh):
            area_text = (raw.get("area_sqm") or "").strip()
            rows.append(
                House(
                    id=int(raw["id"]),
                    area=float(area_text) if area_text else None,
                    price=float(raw["price_wan"]),
                    split=raw["split"].strip(),
                    typo=raw.get("typo", "0").strip() == "1",
                )
            )
    return rows


def _valid_rows(rows: Iterable[House], clean: bool) -> list[House]:
    return [row for row in rows if not (clean and row.typo)]


def _median_area(rows: Iterable[House]) -> float:
    known = [row.area for row in rows if row.area is not None]
    if not known:
        raise ValueError("没有可用于计算中位数的面积")
    return float(np.median(known))


def _arrays(
    rows: Iterable[House],
    impute: str,
    median: float,
) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """把 House 列表转成 x/y 数组，并记录每一行实际使用的面积。"""
    if impute not in {"median", "drop"}:
        raise ValueError("impute 只能是 'median' 或 'drop'")
    xs: list[float] = []
    ys: list[float] = []
    kept: list[dict] = []
    for row in rows:
        if row.area is None:
            if impute == "drop":
                continue
            area = median
            imputed = True
        else:
            area = row.area
            imputed = False
        xs.append(float(area))
        ys.append(float(row.price))
        kept.append(row.as_dict(area_used=area, imputed=imputed))
    return np.asarray(xs, dtype=float), np.asarray(ys, dtype=float), kept


def prepare_split(
    rows: Iterable[House],
    clean: bool = True,
    impute: str = "median",
) -> Prepared:
    """按网站给定的 train/test 切分，并用训练集面积中位数填补缺失值。"""
    all_rows = _valid_rows(rows, clean)
    train = [row for row in all_rows if row.split == "train"]
    test = [row for row in all_rows if row.split == "test"]
    # 中位数只能用训练集算，不然测试集的信息会漏进来
    median = _median_area(train)
    x_train, y_train, train_kept = _arrays(train, impute, median)
    x_test, y_test, test_kept = _arrays(test, impute, median)
    return Prepared(
        train_rows=train_kept,
        test_rows=test_kept,
        x_train=x_train,
        y_train=y_train,
        x_test=x_test,
        y_test=y_test,
        median_area=median,
        dropped=len(all_rows) - len(train_kept) - len(test_kept),
    )


def _fit_on_fold(
    rows: list[House],
    train_idx: np.ndarray,
    test_idx: np.ndarray,
    impute: str,
) -> tuple[np.ndarray, np.ndarray, LinearModel]:
    train_rows = [rows[i] for i in train_idx]
    test_rows = [rows[i] for i in test_idx]
    median = _median_area(train_rows)
    x_train, y_train, _ = _arrays(train_rows, impute, median)
    x_test, y_test, _ = _arrays(test_rows, impute, median)
    model = fit_ols(x_train, y_train)
    return y_test, model.predict(x_test), model


def cross_validate(
    rows: Iterable[House],
    clean: bool = True,
    impute: str = "median",
    folds: int = 5,
    seed: int = 42,
) -> dict:
    """K 折交叉验证；每一折的中位数只由该折训练部分计算。"""
    data = _valid_rows(rows, clean)
    if folds < 2 or folds > len(data):
        raise ValueError("folds 必须在 2 与样本数之间")
    indices = np.arange(len(data))
    np.random.default_rng(seed).shuffle(indices)
    chunks = np.array_split(indices, folds)
    actual: list[float] = []
    predicted: list[float] = []
    fold_rows: list[dict] = []
    for i, chunk in enumerate(chunks):
        train_idx = np.setdiff1d(indices, chunk, assume_unique=False)
        y_true, y_pred, _ = _fit_on_fold(data, train_idx, chunk, impute)
        actual.extend(y_true.tolist())
        predicted.extend(y_pred.tolist())
        fold_rows.append(
            {
                "fold": i + 1,
                "n_train": int(train_idx.size),
                "n_test": int(chunk.size),
                "rmse": metrics(y_true, y_pred)["rmse"],
            }
        )
    overall = metrics(actual, predicted)
    overall.update({"folds": folds, "seed": seed, "per_fold": fold_rows})
    return overall


def leave_one_out(rows: Iterable[House], clean: bool = True, impute: str = "median") -> dict:
    """留一交叉验证：每次只留一个样本，适合 30 条这样的小数据。"""
    data = _valid_rows(rows, clean)
    actual: list[float] = []
    predicted: list[float] = []
    for i in range(len(data)):
        test_idx = np.array([i], dtype=int)
        train_idx = np.setdiff1d(np.arange(len(data)), test_idx)
        y_true, y_pred, _ = _fit_on_fold(data, train_idx, test_idx, impute)
        actual.extend(y_true.tolist())
        predicted.extend(y_pred.tolist())
    return metrics(actual, predicted)
