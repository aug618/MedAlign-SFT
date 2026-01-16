# tools 使用说明

本目录包含数据处理、采样推理、LLM Judge 评测与结果分析脚本。

---

## 1. tools/dataProcess/convert_to_alpaca.py

作用：把原始医疗数据转换为 LLaMA-Factory 可用的 Alpaca 格式。

```bash
python tools/dataProcess/convert_to_alpaca.py -i data/format_data.jsonl -o data/huatuo_alpaca.json --min-score 4 --num 10000
```

参数：
- 必填参数：
  - `-i`：输入文件
  - `-o`：输出文件
- 可选参数：
  - `--min-score`：最低质量分过滤（默认 0）
  - `--num`：处理数据条数上限（默认全部）

---

## 2. tools/dataProcess/split_dataset.py

作用：打乱并切分数据集为训练集/测试集。

```bash
python tools/dataProcess/split_dataset.py -i data/huatuo_alpaca.json -o data -r 0.9
```

参数：
- 必填参数：
  - `-i`：输入文件
  - `-o`：输出目录
- 可选参数：
  - `-r`：训练集比例（默认 0.9）

---

## 3. tools/sample/sample_vllm.py

作用：使用 vLLM 对测试集做批量采样推理（用于生成 base/sft 的 `preds_*.json`）。

```bash
python tools/sample/sample_vllm.py --help
```

参数：
- 必填参数：以 `--help` 输出为准
- 可选参数：以 `--help` 输出为准

---

## 4. tools/dataProcess/merge_preds.py

作用：融合 base 与 SFT 的预测结果，生成同题对比数据（含 `instruction/answer/base_pred/sft_pred`）。

```bash
python tools/dataProcess/merge_preds.py --help
```

参数：
- 必填参数：以 `--help` 输出为准
- 可选参数：以 `--help` 输出为准

---

## 5. tools/call_LLM/run_judge_eval.py

作用：从融合后的对比数据随机抽样 N 条，并发调用 Judge（使用 `prompts/LLM_Judge.py`），输出抽样与评测结果 JSONL。

```bash
python tools/call_LLM/run_judge_eval.py \
  --input data_examples/merged_base_sft.sample.jsonl \
  --n 200 \
  --seed 42 \
  --max_concurrency 10 \
  --sample_out data_examples/sample_200.sample.jsonl \
  --result_out data_examples/judged_results_200.sample.jsonl
```

参数：
- 必填参数：
  - `--input`：融合后的对比数据 JSONL（每行需含 `idx/instruction/answer/base_pred/sft_pred`）
- 可选参数：
  - `--n`：抽样数量（默认 200）
  - `--seed`：随机种子（默认 42，用于可复现抽样）
  - `--model`：Judge 模型名（默认取环境变量 `QWEN_MODEL`）
  - `--temperature`：采样温度（默认 0）
  - `--max_tokens`：最大输出 token（默认 3000）
  - `--max_concurrency`：并发数（默认 10）
  - `--sample_out`：抽样输出 JSONL 路径
  - `--result_out`：评测输出 JSONL 路径

---

## 6. tools/analyze_judged_results.py

作用：统计 `judged_results_*.jsonl` 的总体/逐维度 winner 分布，并生成 HTML 报告与 CSV。

```bash
python tools/analyze_judged_results.py -i data_examples/judged_results_200.sample.jsonl
```

参数：
- 必填参数：
  - `-i/--input`：输入评测结果 JSONL（每行含 `judge_output.winner/per_dimension`）
- 可选参数：
  - `--stats-json`：输出统计 JSON（默认写到 `analyze/judge_eval_200/stats.json`）
  - `--per-dim-csv`：输出逐维统计 CSV（默认写到 `analyze/judge_eval_200/per_dimension.csv`）
  - `-o/--output-html`：输出 HTML 报告（默认写到 `analyze/judge_eval_200/report.html`）
  - `--title`：报告标题

---

## 7. tools/call_LLM/llm.py

作用：封装（可并发）LLM 调用的通用工具函数（支持重试与 JSON 输出）。

```bash
python tools/call_LLM/llm.py
```

参数：
- 必填参数：无（该文件直接运行时仅做连通性示例）
- 可选参数（通过环境变量）：
  - `DASHSCOPE_API_KEY`：API Key
  - `DASHSCOPE_API_BASE`：Base URL（兼容 OpenAI 的接口地址）
  - `QWEN_MODEL`：模型名（默认 `qwen3-max`）
