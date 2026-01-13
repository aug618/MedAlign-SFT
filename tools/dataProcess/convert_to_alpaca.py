#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""将原始医疗数据转换为LlamaFactory Alpaca格式"""

import json
import argparse
from pathlib import Path

SYSTEM_PROMPT = "你是一位专业的医疗健康助手，请根据用户的问题提供准确、专业的医疗建议。注意：以下建议仅供参考，具体诊疗请咨询专业医生。"


def convert_dataset(input_path: str, output_path: str, min_score: int = 0, num: int = None):
    """转换数据集"""
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    converted = []
    count = 0
    
    with open(input_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            
            record = json.loads(line)
            if record.get("score", 0) < min_score:
                continue
            
            converted.append({
                "instruction": record.get("question", ""),
                "input": "",
                "output": record.get("answer", ""),
                "system": SYSTEM_PROMPT
            })
            
            count += 1
            if count % 10000 == 0:
                print(f"已处理: {count}")
            
            if num and len(converted) >= num:
                break
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(converted, f, ensure_ascii=False, indent=2)
    
    print(f"转换完成: {len(converted)} 条, 输出: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="转换医疗数据为Alpaca格式")
    parser.add_argument("-i", "--input", default="data/format_data.jsonl", help="输入文件")
    parser.add_argument("-o", "--output", default="data/huatuo_alpaca.json", help="输出文件")
    parser.add_argument("--min-score", type=int, default=0, help="最低分数过滤")
    parser.add_argument("--num", type=int, default=None, help="处理数据条数")
    
    args = parser.parse_args()
    convert_dataset(args.input, args.output, args.min_score, args.num)


if __name__ == "__main__":
    main()
