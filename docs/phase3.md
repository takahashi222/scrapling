# 阶段三：把抓取结果交给 AI 分析

这一阶段的目标不是“让模型代替你理解数据”，而是让模型在你已经做过结构化清洗之后，负责生成更容易阅读的报告。

## 思路

1. 先读取阶段二导出的 CSV。
2. 在本地先做一轮摘要统计。
3. 把摘要而不是整份原始 HTML 发给模型。
4. 让模型输出固定结构的中文 Markdown 报告。

## 为什么用 OpenAI 兼容接口

这样同一套代码可以切多个服务：

- OpenAI
- GLM
- 其他兼容 Chat Completions 的服务

## 环境变量

在 `.env` 里至少配置：

```env
AI_API_KEY=your_api_key_here
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4.1-mini
```

如果你想切到 GLM，只需要把 `AI_BASE_URL` 和 `AI_MODEL` 改成对应值。

## 代码入口

核心代码在 [phase3_ai.py](../src/scrapling_lab/phase3_ai.py)。

运行命令：

```powershell
python -m scrapling_lab phase3 --input outputs\phase2_amazon.csv --output outputs\phase3_report.md
```

## 你应该重点看什么

1. `summarize_records`
2. `build_prompt`
3. `generate_report_from_client`

这三步分别对应：

- 本地先做结构化摘要
- 把需求写成明确 Prompt
- 调模型拿回最终 Markdown

## 练习题

1. 在摘要中加入“平均价格”和“平均评分”。
2. 让 AI 报告额外输出“低价高分”候选商品。
3. 保存一份 Prompt 副本到本地，便于后续复盘。
