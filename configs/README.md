## configs

### `configs/llamafactory-sft.sh`

- **作用**：LLaMA-Factory 的 SFT（LoRA）训练命令参考（Qwen3 模板、常用超参）。

```bash
export SWANLAB_API_KEY="YOUR_KEY"

bash configs/llamafactory-sft.sh
```

### `configs/vllm.yaml`

- **作用**：vLLM 采样推理配置参考（用于生成 base/sft 的批量推理输出）。

```bash
vllm serve --config configs/vllm.yaml
```

### `configs/merge_config.yaml`

- **作用**：lora适配器和原模型合并。

```bash
llamafactory-cli export configs/merge_config.yaml
```

