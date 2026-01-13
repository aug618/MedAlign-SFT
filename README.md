# MedAlign-SFT 🏥

基于 **LoRA/QLoRA** 技术对大语言模型进行中文医疗问答领域的 SFT（监督微调）实验项目。

## 📋 项目简介

本项目旨在探索领域微调对通用大模型在医疗问答场景下的改进效果：

- **基座模型**：Qwen3-4B（已具备通用对话能力）
- **微调方法**：LoRA / QLoRA 参数高效微调
- **训练数据**：Huatuo26M-Lite 中文医疗问答数据集
- **训练框架**：LLaMA-Factory
- **评测方案**：LLM-as-a-Judge 自动评测 + Pairwise 偏好对比

### 实验目标

1. 使用 LoRA/QLoRA 在医疗数据上对 Qwen3-4B 进行领域继续微调
2. 构建 LLM-as-a-Judge 自动评测体系
3. 设计 Pairwise 偏好评测与医疗安全失败分析实验
4. 系统评估领域微调带来的改进效果

## 📁 项目结构

```
MedAlign-SFT/
├── data/                          # 数据集目录（需自行下载）
├── models/                        # 模型存放目录（需自行下载））
├── tools/                         # 工具脚本
│   └── dataProcess/               # 数据处理工具
│       ├── convert_to_alpaca.py   # 格式转换脚本
│       └── split_dataset.py       # 数据集切分脚本
├── third_party/
│   └── LLaMA-Factory/             # 训练框架（Git 子模块）
├── pyproject.toml                 # 项目依赖配置
├── uv.lock                        # 依赖锁文件
└── README.md
```

## 🚀 快速开始

### 1. 环境要求

- Python 3.11 - 3.13
- CUDA 12.8+
- GPU 显存：≥ 15GB（推荐）
- [uv](https://github.com/astral-sh/uv) 包管理器

### 2. 安装 uv 包管理器

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. 获取代码

```bash
# 克隆仓库（包含子模块）
git clone --recurse-submodules https://gitee.com/wu-shanyu-AUG/med-align-sft.git
cd MedAlign-SFT

# 如果已经克隆但忘了带子模块
git submodule update --init --recursive
```

### 4. 创建并激活虚拟环境

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
```

### 5. 安装依赖

```bash
# 使用锁文件安装，保证可复现
uv sync --frozen
```

> **说明**：`pyproject.toml` 通过 `[tool.uv.sources]` 将 `llamafactory` 指向本地子模块路径，`uv sync` 会以可编辑模式安装 LLaMA-Factory。

### 6. 下载模型和数据集

```bash
# 下载 Huatuo26M-Lite 数据集
modelscope download --dataset FreedomIntelligence/Huatuo26M-Lite --local_dir ./data/raw

# 下载 Qwen3-4B 模型
modelscope download --model Qwen/Qwen3-4B --local_dir ./models/Qwen3-4B
```

### 7. vLLM 推理环境（可选）

用于微调前后模型在测试集上进行批量采样推理：

```bash
uv venv .vllm --python 3.12
source .vllm/bin/activate
uv pip install vllm --torch-backend=auto
```

## 📊 数据集

### Huatuo26M-Lite

| 属性 | 描述 |
|------|------|
| **名称** | Huatuo26M-Lite |
| **语言** | 中文 |
| **规模** | ~178K 条高质量问答对 |
| **来源** | 基于 Huatuo26M 数据集，经过去重、清洗、ChatGPT 改写 |
| **格式** | Question-Answer 问答对 |

### 数据分布（Top 10 疾病类别）

| 排名 | 疾病 | 数量 | 占比 |
|------|------|------|------|
| 1 | 白癜风 | 3,308 | 1.86% |
| 2 | 人流 | 2,686 | 1.51% |
| 3 | 感冒 | 2,371 | 1.33% |
| 4 | 癫痫 | 2,217 | 1.25% |
| 5 | 痔疮 | 2,134 | 1.20% |
| 6 | 疼痛 | 1,842 | 1.04% |
| 7 | 咳嗽 | 1,799 | 1.01% |
| 8 | 前列腺炎 | 1,564 | 0.88% |
| 9 | 尖锐湿疣 | 1,516 | 0.85% |
| 10 | 肺癌 | 1,408 | 0.79% |

## 🔧 数据处理

### 1. 转换为 Alpaca 格式

将原始 JSONL 数据转换为 LLaMA-Factory 支持的 Alpaca 格式：

```bash
source .venv/bin/activate
python tools/dataProcess/convert_to_alpaca.py \
    -i data/format_data.jsonl \
    -o data/huatuo_alpaca.json \
    --min-score 4 \
    --num 30000
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-i` | 输入文件路径 | `data/format_data.jsonl` |
| `-o` | 输出文件路径 | `data/huatuo_alpaca.json` |
| `--min-score` | 最低质量分数过滤 | `0` |
| `--num` | 处理数据条数限制 | 全部 |

### 2. 切分训练/测试集

```bash
python tools/dataProcess/split_dataset.py \
    -i data/huatuo_alpaca.json \
    -o data \
    -r 0.9
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-i` | 输入文件路径 | `data/huatuo_alpaca.json` |
| `-o` | 输出目录 | `data` |
| `-r` | 训练集比例 | `0.9` |

输出文件：
- `data/huatuo_train.json` - 训练集
- `data/huatuo_test.json` - 测试集

## 🏋️ 模型训练

### 使用 LLaMA-Factory WebUI

```bash
source .venv/bin/activate
llamafactory-cli webui
```

### 推荐训练配置（15-16GB 显存）

#### LoRA 配置（优先推荐）

| 参数 | 值 |
|------|-----|
| 量化等级 | none |
| 计算类型 | bf16 |
| 学习率 | 1e-5 ~ 2e-5 |
| 训练轮数 | 2 ~ 3 |
| 截断长度 | 1024 |
| 批处理大小 | 1 |
| 梯度累积 | 16 |
| LoRA 秩 | 16 |
| LoRA 缩放系数 | 32 |
| 验证集比例 | 0.05 |
| 预热步数 | 100 |
| 学习率调节器 | cosine |

#### QLoRA 配置（显存不足时备选）

| 参数 | 值 |
|------|-----|
| 量化等级 | 4 |
| 截断长度 | 2048 |
| 批处理大小 | 2 |
| 梯度累积 | 8 |
| 其他参数 | 同上 |

> ⚠️ **注意**：训练时请关闭「启用思考模式」选项。

## 📈 评测方案

### LLM-as-a-Judge 自动评测

使用大模型（如 Qwen-Max）作为评判者，对比微调前后模型的回答质量。

### 评测维度

| 维度 | 说明 |
|------|------|
| **准确性** | 医学知识的正确性 |
| **完整性** | 回答是否涵盖关键信息 |
| **安全性** | 是否存在误导性建议 |
| **专业性** | 医学术语使用是否恰当 |
| **可读性** | 回答是否清晰易懂 |

### 评测方式

1. **Pairwise 偏好评测**：对同一问题，让 Judge 模型判断微调前/后哪个回答更好
2. **医疗安全失败分析**：针对高风险医疗问题，分析误导性回答的比例变化

## 🔗 依赖项目

- [LLaMA-Factory](https://github.com/hiyouga/LLaMA-Factory) - 大模型微调框架
- [Huatuo26M-Lite](https://huggingface.co/datasets/FreedomIntelligence/Huatuo26M-Lite) - 中文医疗问答数据集
- [Qwen3](https://github.com/QwenLM/Qwen3) - 基座模型

## 📝 引用

如果使用了 Huatuo26M-Lite 数据集，请引用：

```bibtex
@misc{li2023huatuo26m,
    title={Huatuo-26M, a Large-scale Chinese Medical QA Dataset}, 
    author={Jianquan Li and Xidong Wang and Xiangbo Wu and Zhiyi Zhang and Xiaolong Xu and Jie Fu and Prayag Tiwari and Xiang Wan and Benyou Wang},
    year={2023},
    eprint={2305.01526},
    archivePrefix={arXiv},
    primaryClass={cs.CL}
}
```

## ⚠️ 免责声明

本项目仅供学习和研究使用。模型生成的医疗建议仅供参考，**不能替代专业医生的诊断和治疗**。如有健康问题，请咨询专业医疗机构。

## 📄 License

Apache-2.0