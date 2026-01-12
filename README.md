# MedAlign-SFT

本项目使用 **uv** 管理 Python 虚拟环境与依赖，并将 **LLaMA-Factory** 作为 git 子模块（位于 `third_party/LLaMA-Factory/`）。下面是推荐的“可复现”安装方式：**一条 `uv sync`** 安装所有依赖（包含子模块包 `llamafactory`）。

## 快速开始（推荐：可复现）

### 1) 获取代码（包含子模块）

```bash
git clone --recurse-submodules <your_repo_url>
cd MedAlign-SFT
```

如果你已经 clone 过但忘了带子模块：

```bash
git submodule update --init --recursive
```

### 2) 创建并激活虚拟环境

```bash
uv venv .venv
source .venv/bin/activate
```

### 3) 安装依赖（使用锁文件，保证可复现）

```bash
uv sync --frozen
```

> 说明：根 `pyproject.toml` 通过 `[tool.uv.sources]` 将 `llamafactory` 指向本仓库的子模块路径，因此 `uv sync` 会把 `third_party/LLaMA-Factory` 以可编辑方式安装到同一个 `.venv` 中。

## Torch / CUDA 说明（常见坑）

`llamafactory` 依赖 `torch/torchvision/torchaudio`。不同机器（CPU / 不同 CUDA 版本）下载的 wheel 可能不同。

- **CPU 环境**：可以删除/改写根 `pyproject.toml` 里的 PyTorch index 配置与版本固定，然后 `uv lock && uv sync --frozen`。
- **CUDA 环境（本项目默认）**：根 `pyproject.toml` 已配置 PyTorch 官方 **cu128** 索引（CUDA 12.8）并固定：
  - `torch==2.9.1`
  - `torchvision==0.24.1`
  - `torchaudio==2.9.1`

第一次安装会下载较大的 CUDA 依赖（数 GB），属于正常现象。

如果你想临时通过环境变量覆写额外索引（一般不需要）：

```bash
export UV_EXTRA_INDEX_URL="https://download.pytorch.org/whl/cu128"
uv sync --frozen
```

如果你在国内访问 PyTorch 官方源很慢，可以尝试使用阿里云的 `pytorch-wheels` 下载站作为 **find-links**（注意：它更像是“wheel 文件目录”，不等同于标准的 index）：

```bash
uv sync --frozen --find-links https://mirrors.aliyun.com/pytorch-wheels/cu128/
```

安装完成后验证：

```bash
python -c "import torch; print(torch.__version__); print('cuda:', torch.version.cuda); print('is_available:', torch.cuda.is_available())"
```

## 开发者提示

- Python 版本：见 `.python-version`（当前为 3.11）
- 入口示例：`python main.py`