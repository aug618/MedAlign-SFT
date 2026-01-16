from __future__ import annotations

import argparse
import json
import os
import random
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from prompts.LLM_Judge import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from tools.call_LLM.llm import batch_call_llm_json


@dataclass(frozen=True)
class SampleItem:
    idx: int
    instruction: str
    reference_answer: str
    base_pred: str
    sft_pred: str


def _read_jsonl(path: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path: str, rows: List[Dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _to_sample_item(row: Dict[str, Any]) -> SampleItem:
    return SampleItem(
        idx=int(row["idx"]),
        instruction=str(row["instruction"]),
        reference_answer=str(row.get("answer") or row.get("output") or ""),
        base_pred=str(row["base_pred"]),
        sft_pred=str(row["sft_pred"]),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--input",
        default=os.path.abspath("data/merged_base_sft.json"),
        help="融合后的 jsonl 数据（每行一个样本，含 instruction/answer/base_pred/sft_pred）",
    )
    ap.add_argument("--n", type=int, default=200, help="随机抽样数量")
    ap.add_argument("--seed", type=int, default=42, help="随机种子（保证可复现）")
    ap.add_argument("--model", default=os.getenv("QWEN_MODEL", "qwen3-max"))
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max_tokens", type=int, default=3000)
    ap.add_argument("--max_concurrency", type=int, default=10)
    ap.add_argument(
        "--sample_out",
        default="",
        help="抽样输出路径（jsonl）；为空则自动命名到 data/ 下",
    )
    ap.add_argument(
        "--result_out",
        default="",
        help="评测结果输出路径（jsonl）；为空则自动命名到 data/ 下",
    )
    args = ap.parse_args()

    random.seed(args.seed)
    rows = _read_jsonl(args.input)
    if args.n > len(rows):
        raise ValueError(f"n={args.n} > dataset_size={len(rows)}")

    sampled_rows = random.sample(rows, k=args.n)
    sampled_items = [_to_sample_item(r) for r in sampled_rows]

    # 默认输出命名：可复现（同 n/seed 会覆盖同名文件，便于对比）
    sample_out = args.sample_out or os.path.abspath(f"data/sample_{args.n}_seed{args.seed}.jsonl")
    result_out = args.result_out or os.path.abspath(f"data/judged_results_{args.n}_seed{args.seed}.jsonl")

    # 1) 保存抽样数据（需求 #3）
    _write_jsonl(
        sample_out,
        [
            {
                "idx": it.idx,
                "instruction": it.instruction,
                "answer": it.reference_answer,
                "base_pred": it.base_pred,
                "sft_pred": it.sft_pred,
            }
            for it in sampled_items
        ],
    )

    # 2) 组装 judge prompts
    prompts = [
        (
            SYSTEM_PROMPT,
            USER_PROMPT_TEMPLATE.format(
                instruction=it.instruction,
                reference_answer=it.reference_answer,
                candidate_A=it.base_pred,
                candidate_B=it.sft_pred,
            ),
        )
        for it in sampled_items
    ]

    # 3) 并发调用 judge（需求 #1/#2）
    judge_jsons = batch_call_llm_json(
        prompts,
        model=args.model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        max_concurrency=args.max_concurrency,
        retries=5,
    )

    # 4) 落盘结果（jsonl）
    _write_jsonl(
        result_out,
        [
            {
                "idx": it.idx,
                "judge_input": {
                    "instruction": it.instruction,
                    "answer": it.reference_answer,
                    "candidate_A": it.base_pred,
                    "candidate_B": it.sft_pred,
                },
                "judge_output": out,
            }
            for it, out in zip(sampled_items, judge_jsons)
        ],
    )

    print(f"[ok] sampled: {sample_out}")
    print(f"[ok] results: {result_out}")


if __name__ == "__main__":
    main()

