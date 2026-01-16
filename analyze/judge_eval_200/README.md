Judge 评测展示（200 条随机抽样）

输入：
- （仓库样例）`data_examples/sample_200.sample.jsonl`
- （仓库样例）`data_examples/judged_results_200.sample.jsonl`
- （本地真实数据，不建议提交）`data/sample_200.jsonl`、`data/judged_results_200.jsonl`

输出（由 `tools/analyze_judged_results.py` 生成）：
- `stats.json`：总体与逐维度 winner 统计
- `per_dimension.csv`：逐维度统计表
- `report.html`：可视化报告（可直接用浏览器打开）

约定：
- A = `base_pred`
- B = `sft_pred`

