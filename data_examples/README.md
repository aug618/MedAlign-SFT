本目录用于提供**可提交到 GitHub 的最小样例数据**（每个文件仅 5 条），用于展示“某一步的数据长啥样”。

你可以用这些文件直接跑通脚本的 I/O 流程，然后把自己的完整数据放在本地（例如 `data/` 目录），无需提交到仓库。

文件说明：
- `merged_base_sft.sample.jsonl`：融合后的对比数据样例（输入：Judge 评测脚本）
- `sample_200.sample.jsonl`：从融合数据抽样后的子集样例（格式同上，仅 5 条）
- `judged_results_200.sample.jsonl`：Judge 评测输出样例（输入：统计/可视化脚本）

