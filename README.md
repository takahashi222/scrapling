# Scrapling 三阶段学习项目

这个仓库是一个从零开始的小项目，目标是用 `scrapling` 学会三件事：

1. 用一个简单站点理解爬虫前置知识。
2. 抓取 Amazon 电竞椅公开信号，并用可解释规则做销量代理分析。
3. 把抓到的数据交给 OpenAI 兼容接口，让 ChatGPT / GLM 一类模型输出分析报告。

## 环境准备

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e .[dev]
```

`Scrapling` 的不同 fetcher 依赖浏览器组件：

```powershell
python -m playwright install chromium
python -m patchright install chromium
```

- `phase1` 主要使用 `Fetcher`，不强依赖浏览器二进制。
- `phase2` 默认优先尝试 `StealthyFetcher`，缺依赖或浏览器不可用时会自动降级，并提示当前后端。

## 三个阶段怎么跑

### 阶段一：练手站点

```powershell
python -m scrapling_lab phase1 --output outputs\phase1_quotes.csv
```

### 阶段二：Amazon 电竞椅公开信号

```powershell
python -m scrapling_lab phase2 --query "gaming chair" --pages 1 --detail-limit 5 --output outputs\phase2_amazon.csv
```

### 阶段三：交给 AI 输出报告

先把 `.env.example` 复制成 `.env`，再填入你的接口信息：

```powershell
python -m scrapling_lab phase3 --input outputs\phase2_amazon.csv --output outputs\phase3_report.md
```

## 目录说明

```text
docs/                  中文教程
src/scrapling_lab/     可运行代码
tests/                 单元测试和 fixture
```

## 教程入口

- [阶段一教程](docs/phase1.md)
- [阶段二教程](docs/phase2.md)
- [阶段三教程](docs/phase3.md)

## 测试

```powershell
pytest
```
