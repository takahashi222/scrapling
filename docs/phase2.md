# 阶段二：抓 Amazon 电竞椅公开信号

这一阶段的重点不是“绕过风控”，而是学会如何在真实电商页面中提取公开信号，并用可解释规则做近似分析。

## 先把边界说清楚

- 这里不抓登录态数据。
- 不绕验证码。
- 不做高频请求。
- 不宣称拿到“真实销量”。

这个项目里的“销量”定义是：

> 基于公开字段做出来的销量代理分，而不是 Amazon 后台真实订单量。

## 我们抓哪些字段

固定字段如下：

- `asin`
- `title`
- `price`
- `rating`
- `review_count`
- `bought_past_month_text`
- `best_seller_rank_text`
- `product_url`
- `fetched_at`
- `sales_proxy_score`
- `sales_proxy_note`

## 抓取流程

1. 搜索页抓第一批商品卡片。
2. 过滤空 ASIN 和 Sponsored 结果。
3. 进入详情页补 `Best Sellers Rank` 等字段。
4. 用规则分生成 `sales_proxy_score`。
5. 导出 CSV/JSON。

## 为什么优先 `StealthyFetcher`

Amazon 页面结构复杂，普通请求虽然常常能拿到 HTML，但字段不一定稳定。这个项目默认优先尝试：

1. `StealthyFetcher`
2. `DynamicFetcher`
3. `Fetcher`

降级不是“偷懒”，而是让你在不同环境下都能先跑起来。

## 代码入口

核心代码在 [phase2_amazon.py](../src/scrapling_lab/phase2_amazon.py)。

运行命令：

```powershell
python -m scrapling_lab phase2 --query "gaming chair" --pages 1 --detail-limit 5 --output outputs\phase2_amazon.csv
```

`--detail-limit` 用来控制补抓多少个详情页，默认值是 8。教学阶段建议先用 3 到 5，跑得更快，也更容易观察输出。

## 你应该重点看什么

1. `parse_search_results`
2. `parse_detail_signals`
3. `apply_sales_proxy`
4. `fetch_page`

其中最重要的是 `apply_sales_proxy`。它不是黑盒模型，而是规则分：

- 最近一个月购买量信号越强，分越高。
- 评论量越多，分越高。
- 评分越高，分越高。
- BSR 越靠前，分越高。

## 练习题

1. 给规则分加一个“价格惩罚项”，高价商品降一点分。
2. 把 Sponsored 商品保留下来，并新增 `is_sponsored` 字段。
3. 针对另一个关键词，比如 `ergonomic office chair`，观察选择器是否还稳定。
4. 把 `sales_proxy_note` 改成更结构化的 JSON 字符串。
