# -*- coding: utf-8 -*-
"""
数据处理工具模块

主要功能：
- 将医疗数据集转换为LlamaFactory的Alpaca格式
"""

from .convert_to_alpaca import (
    convert_record,
    convert_dataset,
    generate_dataset_info,
    DEFAULT_SYSTEM_PROMPT
)

__all__ = [
    "convert_record",
    "convert_dataset", 
    "generate_dataset_info",
    "DEFAULT_SYSTEM_PROMPT"
]
