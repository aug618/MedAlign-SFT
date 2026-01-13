#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""将Alpaca格式数据集切分为训练集和测试集"""

import json
import argparse
import random
from pathlib import Path


def split_dataset(input_path: str, output_dir: str, train_ratio: float = 0.9):
    """切分数据集"""
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    random.seed(42)
    random.shuffle(data)
    
    split_idx = int(len(data) * train_ratio)
    train_data = data[:split_idx]
    test_data = data[split_idx:]
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "huatuo_train.json", 'w', encoding='utf-8') as f:
        json.dump(train_data, f, ensure_ascii=False, indent=2)
    
    with open(output_dir / "huatuo_test.json", 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)
    
    print(f"切分完成: 训练集 {len(train_data)} 条, 测试集 {len(test_data)} 条")


def main():
    parser = argparse.ArgumentParser(description="切分数据集")
    parser.add_argument("-i", "--input", default="data/huatuo_alpaca.json", help="输入文件")
    parser.add_argument("-o", "--output-dir", default="data", help="输出目录")
    parser.add_argument("-r", "--train-ratio", type=float, default=0.9, help="训练集比例")
    
    args = parser.parse_args()
    split_dataset(args.input, args.output_dir, args.train_ratio)


if __name__ == "__main__":
    main()
