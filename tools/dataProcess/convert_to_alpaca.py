#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
将Huatuo26M-Lite医疗数据集转换为LlamaFactory的Alpaca格式

原始数据格式 (JSONL):
{
    "id": 22647835,
    "answer": "...",
    "score": 5,
    "label": "眼耳鼻喉科",
    "question": "...",
    "related_diseases": "鼻中隔偏曲"
}

目标Alpaca格式 (JSON):
{
    "instruction": "人类指令（必填）",
    "input": "人类输入（选填）",
    "output": "模型回答（必填）",
    "system": "系统提示词（选填）"
}
"""

import json
import argparse
import sys
from pathlib import Path

# 尝试导入tqdm，如果不可用则使用简单的进度显示
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    
    def simple_progress(iterable, total=None, desc=""):
        """简单的进度显示"""
        for i, item in enumerate(iterable, 1):
            if total and i % 10000 == 0:
                print(f"\r{desc}: {i}/{total} ({i*100//total}%)", end="", flush=True)
            yield item
        print()  # 换行


# 默认系统提示词
DEFAULT_SYSTEM_PROMPT = "你是一位专业的医疗健康助手，请根据用户的问题提供准确、专业的医疗建议。注意：以下建议仅供参考，具体诊疗请咨询专业医生。"


def convert_record(record: dict, include_system: bool = True, include_metadata: bool = False) -> dict:
    """
    将单条记录转换为Alpaca格式
    
    Args:
        record: 原始记录
        include_system: 是否包含系统提示词
        include_metadata: 是否在instruction中包含科室和疾病信息
    
    Returns:
        Alpaca格式的记录
    """
    # 构建instruction
    instruction = record.get("question", "")
    
    # 可选：在instruction中添加元数据信息
    if include_metadata:
        label = record.get("label", "")
        related_diseases = record.get("related_diseases", "")
        
        metadata_parts = []
        if label:
            metadata_parts.append(f"【科室分类】{label}")
        if related_diseases:
            metadata_parts.append(f"【相关疾病】{related_diseases}")
        
        if metadata_parts:
            instruction = "\n".join(metadata_parts) + "\n\n" + instruction
    
    result = {
        "instruction": instruction,
        "input": "",  # 医疗问答数据通常没有额外输入
        "output": record.get("answer", "")
    }
    
    if include_system:
        result["system"] = DEFAULT_SYSTEM_PROMPT
    
    return result


def convert_dataset(
    input_path: str,
    output_path: str,
    include_system: bool = True,
    include_metadata: bool = False,
    min_score: int = 0,
    max_records: int = None
):
    """
    转换整个数据集
    
    Args:
        input_path: 输入JSONL文件路径
        output_path: 输出JSON文件路径
        include_system: 是否包含系统提示词
        include_metadata: 是否包含元数据
        min_score: 最低分数过滤阈值
        max_records: 最大记录数（用于测试）
    """
    input_path = Path(input_path)
    output_path = Path(output_path)
    
    # 确保输出目录存在
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 统计信息
    total_count = 0
    filtered_count = 0
    converted_records = []
    
    print(f"正在读取数据: {input_path}")
    
    # 首先计算总行数用于进度条
    with open(input_path, 'r', encoding='utf-8') as f:
        total_lines = sum(1 for _ in f)
    
    print(f"总记录数: {total_lines}")
    
    # 转换数据
    with open(input_path, 'r', encoding='utf-8') as f:
        if HAS_TQDM:
            iterator = tqdm(f, total=total_lines, desc="转换中")
        else:
            iterator = simple_progress(f, total=total_lines, desc="转换中")
        
        for line in iterator:
            line = line.strip()
            if not line:
                continue
            
            total_count += 1
            
            try:
                record = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"JSON解析错误 (行 {total_count}): {e}")
                continue
            
            # 分数过滤
            score = record.get("score", 0)
            if score < min_score:
                filtered_count += 1
                continue
            
            # 转换记录
            alpaca_record = convert_record(
                record, 
                include_system=include_system,
                include_metadata=include_metadata
            )
            converted_records.append(alpaca_record)
            
            # 限制最大记录数
            if max_records and len(converted_records) >= max_records:
                print(f"已达到最大记录数限制: {max_records}")
                break
    
    # 保存结果
    print(f"\n正在保存到: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(converted_records, f, ensure_ascii=False, indent=2)
    
    # 打印统计信息
    print(f"\n=== 转换完成 ===")
    print(f"处理记录数: {total_count}")
    print(f"过滤记录数: {filtered_count}")
    print(f"输出记录数: {len(converted_records)}")
    print(f"输出文件: {output_path}")
    print(f"文件大小: {output_path.stat().st_size / 1024 / 1024:.2f} MB")
    
    return len(converted_records)


def generate_dataset_info(
    dataset_name: str,
    file_name: str,
    output_path: str = None
):
    """
    生成LlamaFactory的dataset_info.json配置
    
    Args:
        dataset_name: 数据集名称
        file_name: 数据文件名
        output_path: 输出路径（如果为None则打印到控制台）
    """
    config = {
        dataset_name: {
            "file_name": file_name,
            "columns": {
                "prompt": "instruction",
                "query": "input",
                "response": "output",
                "system": "system"
            }
        }
    }
    
    config_str = json.dumps(config, ensure_ascii=False, indent=2)
    
    if output_path:
        output_path = Path(output_path)
        
        # 如果文件已存在，尝试合并
        if output_path.exists():
            with open(output_path, 'r', encoding='utf-8') as f:
                existing_config = json.load(f)
            existing_config.update(config)
            config = existing_config
            config_str = json.dumps(config, ensure_ascii=False, indent=2)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(config_str)
        print(f"\n数据集配置已保存到: {output_path}")
    else:
        print("\n=== dataset_info.json 配置 ===")
        print(config_str)
    
    return config


def main():
    parser = argparse.ArgumentParser(
        description="将Huatuo26M-Lite医疗数据集转换为LlamaFactory的Alpaca格式"
    )
    
    parser.add_argument(
        "--input", "-i",
        type=str,
        default="data/format_data.jsonl",
        help="输入JSONL文件路径 (默认: data/format_data.jsonl)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="data/huatuo_alpaca.json",
        help="输出JSON文件路径 (默认: data/huatuo_alpaca.json)"
    )
    
    parser.add_argument(
        "--no-system",
        action="store_true",
        help="不包含系统提示词"
    )
    
    parser.add_argument(
        "--include-metadata",
        action="store_true",
        help="在instruction中包含科室和疾病元数据"
    )
    
    parser.add_argument(
        "--min-score",
        type=int,
        default=0,
        help="最低分数过滤阈值 (默认: 0, 即不过滤)"
    )
    
    parser.add_argument(
        "--max-records",
        type=int,
        default=None,
        help="最大转换记录数 (默认: 全部)"
    )
    
    parser.add_argument(
        "--dataset-name",
        type=str,
        default="huatuo_medical",
        help="数据集名称 (默认: huatuo_medical)"
    )
    
    parser.add_argument(
        "--dataset-info-output",
        type=str,
        default=None,
        help="dataset_info.json输出路径 (不指定则只打印)"
    )
    
    args = parser.parse_args()
    
    # 转换数据集
    convert_dataset(
        input_path=args.input,
        output_path=args.output,
        include_system=not args.no_system,
        include_metadata=args.include_metadata,
        min_score=args.min_score,
        max_records=args.max_records
    )
    
    # 生成数据集配置
    output_file_name = Path(args.output).name
    generate_dataset_info(
        dataset_name=args.dataset_name,
        file_name=output_file_name,
        output_path=args.dataset_info_output
    )


if __name__ == "__main__":
    main()
