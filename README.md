# Python 数据分析小助手（Streamlit）

一个用 **pandas + Plotly + Streamlit** 实现的数据分析 Web 应用：上传 CSV / Excel，完成数据概览、缺失值清洗、去重、分组聚合、交互式可视化，并导出处理后的数据。

## 功能

- 上传 CSV / Excel，或使用内置示例数据（`sample_orders.csv`）
- **数据概览**：行列数、字段类型、缺失值、重复行、统计描述
- **数据清洗**：删除缺失行/列、数值列均值/中位数填充、类别列众数填充、去重、重置索引、文本去空格
- **分组聚合**：按任意维度分组求 sum / mean / count / max / min，自动出柱状图
- **可视化**：柱状图、折线图、饼图、散点图、直方图（Plotly 交互图）
- **导出**：下载处理后的 CSV / Excel

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 `http://localhost:8501`。

## 部署到 Streamlit Community Cloud

1. 把本文件夹（至少包含 `app.py`、`requirements.txt`、`sample_orders.csv`）推送到一个**公开的 GitHub 仓库**。
2. 打开 <https://share.streamlit.io> → 用 GitHub 登录 → 点击 **Create app**。
3. 选择仓库、分支（通常是 `main`）、入口文件 `app.py`。
4. 点击 **Deploy!**，等待 1~3 分钟，得到形如 `https://<app-name>.streamlit.app` 的域名。

> Streamlit Community Cloud 要求应用在公开仓库里，且部署账号必须登录 GitHub 与 Streamlit。
