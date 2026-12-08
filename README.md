# 机器学习实验四：二手房价格预测

这是“人工智能导论”第 5 章的实验。用课程 playground 里的 30 条房价数据，自己写了一个一元线性回归，
没有用 sklearn，也没有做神经网络。

项目里有一个能交互的小页面，拖一下面积就能看到估价和 90% 预测区间。

![页面截图](screenshots/app-predict.png)

## 怎么跑

```bash
pip install -r requirements.txt
python app/server.py
# 浏览器打开 http://127.0.0.1:8000
```

复现实验数字：

```bash
python -m src.experiment
```

跑测试：

```bash
python -m unittest discover -s tests -v
```

## 结果

主模型把 610 万的异常值删掉，缺失面积用训练集中位数补：

- 拟合方程：`price = 2.1594 × area + 22.826`
- 96 ㎡ 估价：230.1 万元
- 90% 预测区间：205.3 – 254.9 万元
- 测试集 RMSE：6.82 万元，R² 0.993
- 留一交叉验证 RMSE：12.90 万元

保留异常值时，96 ㎡ 会被估成 244.5 万元，留一 CV 的 RMSE 变成 68.77 万元。
一个录入错误影响挺大的。

## 文件

```text
app/            网页和本地服务器
src/            线性回归、数据处理、实验脚本
data/           房价数据
tests/          6 个测试
screenshots/    运行截图
docs/           实验报告
```

核心代码在 `src/linear_regression.py`，包括梯度下降、正规方程、指标和预测区间。

## 数据说明

数据来自课程网站第 5 章 playground，是教学用的数据，不是真实市场成交价。
其中有一条缺失面积和一条 610 万的异常价格，是课程故意放的。

## 报告

- [实验报告 DOCX](docs/实验报告_学生版.docx)
- [实验报告 PDF](docs/实验报告_学生版.pdf)

仓库：<https://github.com/cyb777520/ml-housing-lab>
