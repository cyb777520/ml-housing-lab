# 二手房估价实验室 · 一元线性回归

[![GitHub](https://img.shields.io/badge/GitHub-cyb777520%2Fml--housing--lab-14211d?logo=github)](https://github.com/cyb777520/ml-housing-lab)

> 人工智能导论 · 第 5 章 实验四 · 从零实现线性回归，不做神经网络
>
> 仓库：<https://github.com/cyb777520/ml-housing-lab>  
> 报告：[DOCX](docs/实验报告_精简版.docx) · [PDF](docs/实验报告_精简版.pdf)（4 页，提交用）

用 30 条同一小区的二手房成交记录，从零实现**批量梯度下降**和**正规方程**，做一个可以拖动面积、实时查看估价与 90% 预测区间的交互页面。项目同时复现了课程 playground 的“异常值 / 缺失值”开关，并补上了交叉验证、残差分析和预测区间。

![估价工作台](screenshots/app-predict.png)

## 结果速览

主模型：剔除 610 万元异常挂牌，缺失面积用训练集中位数填补。

| 项目 | 结果 |
| --- | --- |
| 拟合方程 | `price = 2.1594 × area + 22.826` |
| 96 ㎡ 估价 | **230.1 万元**（90% 预测区间 205.3 – 254.9 万元） |
| 训练集 | RMSE 13.48 万，MAE 9.62 万，R² 0.967 |
| 测试集（6 套） | RMSE 6.82 万，MAE 5.43 万，R² 0.993 |
| 留一交叉验证 | RMSE 12.90 万 |
| 5 折交叉验证 | RMSE 14.35 万 |

保留异常值时，同一个 96 ㎡ 会被估成 **244.5 万元**，留一 CV RMSE 涨到 **68.77 万元**。一个录入错误，足以让模型和评估同时失真。

## 快速开始

```bash
# Python 3.10+，只需要 NumPy
pip install -r requirements.txt
python app/server.py
# 打开 http://127.0.0.1:8000
```

跑实验、复现全部数字：

```bash
python -m src.experiment
# 结果写入 results/summary.json
```

跑测试：

```bash
python -m unittest discover -s tests -v
```

## 项目结构

```text
.
├── app/
│   ├── server.py              # 零依赖 HTTP 服务 + JSON API
│   └── static/                # 原生 HTML / CSS / SVG 交互页面
├── data/
│   ├── houses.csv             # 30 条成交记录（含缺失与异常标记）
│   └── data_source.md         # 数据来源与字段说明
├── screenshots/               # 项目运行截图
├── src/
│   ├── linear_regression.py   # 梯度下降、OLS、指标、预测区间
│   ├── data.py                # 清洗、切分、K 折 / 留一交叉验证
│   ├── analysis.py            # 组织前端与报告需要的分析结果
│   └── experiment.py          # 命令行复现脚本
├── tests/                     # 6 个单元测试
└── results/summary.json       # 一次完整运行的输出
```

## 实验设计

- **任务**：给定房屋面积，预测成交总价（回归）。
- **数据**：30 条记录，沿用课程网站的训练 / 测试切分（清洗后 23 / 6）。
- **预处理**：训练集面积中位数填补 1 条缺失；`typo` 标记的 610 万元记录默认剔除。
- **模型**：`ŷ = w x + b`，训练时对 `x` 标准化、对 `y` 除以 100。
- **损失**：`1/2 MSE`，梯度下降学习率 0.10，迭代 500 步。
- **对照**：正规方程闭式解、不同步数 / 学习率、清洗与不清洗、填补与删除。
- **评估**：训练 / 测试 RMSE、MAE、R²；5 折交叉验证；留一交叉验证；90% 预测区间。

## 主要发现

1. **梯度下降能收敛到闭式解**：500 步后二者在训练集上的最大预测差小于 `1e-4` 万元。
2. **小样本的测试 R² 不可全信**：测试集只有 6 套，R² 0.993 很漂亮，但留一 CV 的 RMSE 是 12.90 万元，更接近真实泛化误差。
3. **异常值对斜率和区间都有杠杆作用**：610 万元记录把斜率从 2.1594 抬到 2.2057，把 96 ㎡ 估价抬高 14.4 万元。
4. **缺失值填补不是“免费的”**：中位数填补保留了样本量，但被填补那条记录的残差约 −43 万元；删除该行后 LOOCV 反而降到 10.17 万元。小数据上，填补与删除需要一起报告。
5. **预测区间比点估计更诚实**：96 ㎡ 的 90% 预测区间约 205–255 万元，宽度主要来自样本量小和残差波动。

## 数据来源

数据来自课程网站第 5 章 playground：<https://relumeow.top/AIIntroduceCourse/ch5-ml/index.html>。房价为课程生成的教学数据，不是真实市场成交价；异常值与缺失值为刻意加入，用于观察数据质量对模型的影响。详见 [`data/data_source.md`](data/data_source.md)。

## 说明

- 项目不使用 scikit-learn、PyTorch、TensorFlow，也不包含任何神经网络。
- 前端图表使用原生 SVG 绘制，不依赖 CDN，离线可运行。
- 代码与文档由作者在 AI 助手辅助下完成；AI 主要用于概念梳理、代码审查、边界情况讨论和文字润色，所有数字均由 `src/experiment.py` 与单元测试复核。

## License

MIT
