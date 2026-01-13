# 数据处理工具

## convert_to_alpaca.py

转换原始数据为 Alpaca 格式。

```bash
python tools/dataProcess/convert_to_alpaca.py -i data/format_data.jsonl -o data/huatuo_alpaca.json --min-score 4 --num 10000
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-i` | 输入文件 | `data/format_data.jsonl` |
| `-o` | 输出文件 | `data/huatuo_alpaca.json` |
| `--min-score` | 最低分数过滤 | `0` |
| `--num` | 处理数据条数 | 全部 |

## split_dataset.py

切分数据集为训练集和测试集(默认先打乱再切分)。

```bash
python tools/dataProcess/split_dataset.py -i data/huatuo_alpaca.json -o data -r 0.9
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-i` | 输入文件 | `data/huatuo_alpaca.json` |
| `-o` | 输出目录 | `data` |
| `-r` | 训练集比例 | `0.9` |
