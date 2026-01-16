#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
将 base 与 sft 的预测结果按 idx 合并为单条记录。

输入文件均为 JSONL（每行一个 JSON 对象），示例字段：
- idx: int
- instruction: str
- output: str（参考答案）
- pred: str（模型预测）

输出为 JSONL，每行格式：
{idx, instruction, answer, base_pred, sft_pred}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, Tuple


def iter_jsonl(path: Path) -> Iterable[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{path} 第 {line_no} 行不是合法 JSON") from e
            if not isinstance(obj, dict):
                raise ValueError(f"{path} 第 {line_no} 行不是 JSON object")
            yield obj


def build_idx_map(path: Path) -> Dict[int, Dict[str, Any]]:
    idx_map: Dict[int, Dict[str, Any]] = {}
    for obj in iter_jsonl(path):
        if "idx" not in obj:
            raise ValueError(f"{path} 中存在缺少 idx 的记录：{obj}")
        idx = obj["idx"]
        if not isinstance(idx, int):
            raise ValueError(f"{path} 中 idx 不是 int：idx={idx!r}")
        # 如存在重复 idx，保留最后一条（更符合“覆盖更新”的直觉）
        idx_map[idx] = obj
    return idx_map


def pick_answer_instruction(
    base_obj: Dict[str, Any] | None, sft_obj: Dict[str, Any] | None, idx: int
) -> Tuple[str, str]:
    src = sft_obj or base_obj
    if src is None:
        raise ValueError(f"idx={idx} 在 base/sft 中都不存在，无法合并")
    instruction = src.get("instruction", "")
    answer = src.get("output", "")
    if not isinstance(instruction, str):
        raise ValueError(f"idx={idx} instruction 不是字符串：{instruction!r}")
    if not isinstance(answer, str):
        raise ValueError(f"idx={idx} output(answer) 不是字符串：{answer!r}")
    return instruction, answer


def merge_predictions(base_path: Path, sft_path: Path, output_path: Path) -> None:
    base_map = build_idx_map(base_path)
    sft_map = build_idx_map(sft_path)

    all_indices = sorted(set(base_map.keys()) | set(sft_map.keys()))
    output_path.parent.mkdir(parents=True, exist_ok=True)

    missing_base = 0
    missing_sft = 0

    with output_path.open("w", encoding="utf-8") as f:
        for idx in all_indices:
            base_obj = base_map.get(idx)
            sft_obj = sft_map.get(idx)

            if base_obj is None:
                missing_base += 1
            if sft_obj is None:
                missing_sft += 1

            instruction, answer = pick_answer_instruction(base_obj, sft_obj, idx)

            base_pred = (base_obj or {}).get("pred", "")
            sft_pred = (sft_obj or {}).get("pred", "")
            if not isinstance(base_pred, str):
                raise ValueError(f"idx={idx} base pred 不是字符串：{base_pred!r}")
            if not isinstance(sft_pred, str):
                raise ValueError(f"idx={idx} sft pred 不是字符串：{sft_pred!r}")

            merged = {
                "idx": idx,
                "instruction": instruction,
                "answer": answer,
                "base_pred": base_pred,
                "sft_pred": sft_pred,
            }
            f.write(json.dumps(merged, ensure_ascii=False))
            f.write("\n")

    print(f"合并完成: {len(all_indices)} 条 -> {output_path}")
    if missing_base or missing_sft:
        print(f"警告: base 缺失 {missing_base} 条, sft 缺失 {missing_sft} 条（已用空字符串填充 pred）")


def main() -> None:
    parser = argparse.ArgumentParser(description="按 idx 合并 base/sft 预测结果（JSONL）")
    parser.add_argument(
        "--sft",
        default="data/finetuned_results.json",
        help="SFT 结果文件（JSONL）",
    )
    parser.add_argument(
        "--base",
        default="data/preds_base_1500.json",
        help="Base 结果文件（JSONL）",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="data/merged_base_sft_1500.json",
        help="输出文件（JSONL）",
    )
    args = parser.parse_args()

    merge_predictions(Path(args.base), Path(args.sft), Path(args.output))


if __name__ == "__main__":
    main()

