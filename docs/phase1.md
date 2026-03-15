# 阶段一：先用小网站学会爬虫基本功

这一阶段不追求“复杂”，追求的是把爬虫最核心的动作跑通。

## 你会学到什么

- HTTP 请求和响应是什么。
- HTML 结构怎么观察。
- `scrapling.Fetcher` 怎么发请求。
- `css()` / `xpath()` / `::text` 怎么选内容。
- 翻页、去重、延时、异常处理、CSV 导出怎么串起来。

## 为什么选 `quotes.toscrape.com`

这是一个经典教学站点：

- 结构稳定。
- 没有登录。
- 有分页。
- 字段简单，适合练选择器。

## 代码入口

核心代码在 [phase1_quotes.py](../src/scrapling_lab/phase1_quotes.py)。

运行命令：

```powershell
python -m scrapling_lab phase1 --output outputs\phase1_quotes.csv
```

## 你应该重点看什么

1. `crawl_quotes`
2. `parse_quotes_page`
3. `export_records`

建议阅读顺序：

1. 先看 `parse_quotes_page`，理解页面字段怎么被拆出来。
2. 再看 `crawl_quotes`，理解翻页和去重。
3. 最后看导出逻辑，理解“爬到的数据怎么落盘”。

## 练习题

1. 把输出格式改成 `.json`，观察导出结果有什么区别。
2. 增加一个字段，统计每条 quote 的 tag 数量。
3. 尝试把 `css()` 改写成 `xpath()`。
4. 把 `pages` 改成 5，观察最终是否有重复数据。
