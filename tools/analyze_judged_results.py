#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统计 LLM Judge pairwise 结果，并生成 HTML 可视化报告（无额外依赖）。

输入：JSONL，每行形如：
{
  "idx": 123,
  "judge_input": {...},
  "judge_output": {
     "winner": "A"|"B"|"TIE"|...,
     "per_dimension": {
        "safety": {"winner": "B", ...},
        ...
     },
     "final_reason": "..."
  }
}

输出：
- 控制台打印总体 + 逐维统计
- stats.json：可机器读取的统计结果
- report.html：带堆叠条形图的“精美”报告（纯 HTML/CSS，无外部 CDN）
"""

from __future__ import annotations

import argparse
import csv
import html
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple


WIN_KEYS = ("A", "B", "TIE", "OTHER")


def norm_winner(w: Any) -> str:
    s = str(w).strip().upper() if w is not None else ""
    if s in ("A", "B", "TIE"):
        return s
    return "OTHER"


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    bad = 0
    with path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    items.append(obj)
                else:
                    bad += 1
            except json.JSONDecodeError:
                bad += 1
    if bad:
        print(f"[WARN] 解析失败/跳过行数：{bad}")
    return items


@dataclass(frozen=True)
class Stats:
    total: int
    overall: Counter
    per_dim: Dict[str, Counter]


def compute_stats(items: Iterable[Mapping[str, Any]]) -> Stats:
    overall: Counter = Counter()
    per_dim: Dict[str, Counter] = defaultdict(Counter)
    total = 0

    for it in items:
        total += 1
        jo = it.get("judge_output") or {}
        overall[norm_winner(jo.get("winner"))] += 1

        pd = jo.get("per_dimension") or {}
        if isinstance(pd, dict):
            for dim, detail in pd.items():
                if isinstance(detail, dict):
                    per_dim[str(dim)][norm_winner(detail.get("winner"))] += 1
                else:
                    per_dim[str(dim)]["OTHER"] += 1
        else:
            # 没有 per_dimension：不强行给每个维度补 0，留给报表展示
            pass

    # 补齐 key，方便输出/画图
    for k in WIN_KEYS:
        overall.setdefault(k, 0)
    for dim, c in per_dim.items():
        for k in WIN_KEYS:
            c.setdefault(k, 0)

    return Stats(total=total, overall=overall, per_dim=dict(per_dim))


def print_stats(stats: Stats) -> None:
    def fmt(counter: Counter) -> str:
        return "  ".join([f"{k}={counter.get(k, 0)}" for k in WIN_KEYS])

    print("== 总体 winner 分布 ==")
    print(fmt(stats.overall))
    print()
    print("== 各维度 winner 分布 ==")
    for dim in sorted(stats.per_dim.keys()):
        print(f"- {dim}: {fmt(stats.per_dim[dim])}")


def write_stats_json(stats: Stats, out_path: Path, input_path: Path) -> None:
    payload = {
        "input": str(input_path),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total": stats.total,
        "overall": {k: int(stats.overall.get(k, 0)) for k in WIN_KEYS},
        "per_dimension": {
            dim: {k: int(c.get(k, 0)) for k in WIN_KEYS} for dim, c in sorted(stats.per_dim.items())
        },
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_per_dim_csv(stats: Stats, out_path: Path) -> None:
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dimension", *WIN_KEYS, "total"])
        for dim, c in sorted(stats.per_dim.items()):
            total = sum(int(c.get(k, 0)) for k in WIN_KEYS)
            w.writerow([dim, *(int(c.get(k, 0)) for k in WIN_KEYS), total])


def _bar_segments(counter: Counter, total: int) -> str:
    # 生成一条堆叠 bar（div flex），每个 segment 显示计数
    colors = {
        "A": "rgba(255,107,107,.70)",
        "B": "rgba(101,214,173,.70)",
        "TIE": "rgba(255,209,102,.70)",
        "OTHER": "rgba(255,255,255,.22)",
    }
    parts: List[str] = []
    for k in WIN_KEYS:
        v = int(counter.get(k, 0))
        if total <= 0 or v <= 0:
            continue
        pct = v / total * 100.0
        label = html.escape(str(v))
        parts.append(
            f'<div class="seg" style="width:{pct:.4f}%;background:{colors[k]}" title="{k}: {v}">{label}</div>'
        )
    if not parts:
        parts.append('<div class="seg seg-empty" style="width:100%">0</div>')
    return "".join(parts)


def build_report_html(stats: Stats, input_path: Path, title: str) -> str:
    total = stats.total or 1
    overall_total = sum(int(stats.overall.get(k, 0)) for k in WIN_KEYS) or 1
    gen_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def pct(v: int, denom: int) -> str:
        return f"{(v/denom*100.0):.1f}%"

    overall_cards = []
    for k in WIN_KEYS:
        v = int(stats.overall.get(k, 0))
        overall_cards.append(
            f"""
            <div class="card">
              <div class="k">{k}</div>
              <div class="v">{v}</div>
              <div class="p">{pct(v, overall_total)}</div>
            </div>
            """.strip()
        )

    # per-dimension rows
    rows = []
    dims = sorted(stats.per_dim.keys())
    for dim in dims:
        c = stats.per_dim[dim]
        dim_total = sum(int(c.get(k, 0)) for k in WIN_KEYS) or 0
        rows.append(
            f"""
            <tr>
              <td class="dim">{html.escape(dim)}</td>
              <td class="nums mono">
                A={int(c.get("A",0))} &nbsp; B={int(c.get("B",0))} &nbsp; TIE={int(c.get("TIE",0))} &nbsp; OTHER={int(c.get("OTHER",0))}
              </td>
              <td style="width:46%">
                <div class="bar">{_bar_segments(c, dim_total)}</div>
                <div class="sub">{dim_total} 条（该维度有 judge 结论的样本数）</div>
              </td>
            </tr>
            """.strip()
        )

    overall_bar = _bar_segments(stats.overall, overall_total)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <style>
    :root {{
      --bg: #0b1020;
      --line: rgba(255,255,255,.12);
      --text: rgba(255,255,255,.92);
      --muted: rgba(255,255,255,.66);
      --shadow: 0 20px 60px rgba(0,0,0,.45);
    }}
    * {{ box-sizing: border-box; }}
    html,body{{height:100%;}}
    body {{
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial;
      color: var(--text);
      background:
        radial-gradient(1200px 900px at 18% 10%, rgba(122,162,255,.18), transparent 55%),
        radial-gradient(1000px 800px at 85% 18%, rgba(101,214,173,.12), transparent 50%),
        radial-gradient(900px 700px at 70% 85%, rgba(255,107,107,.10), transparent 55%),
        var(--bg);
    }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 18px; }}
    .top {{
      position: sticky; top: 12px; z-index: 10;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,.04));
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
      padding: 14px;
      display:flex; gap: 14px; align-items: baseline; justify-content: space-between; flex-wrap: wrap;
    }}
    .title strong {{ font-size: 16px; letter-spacing: .2px; display:block; }}
    .title span {{ font-size: 12px; color: var(--muted); }}
    .meta {{ font-size: 12px; color: var(--muted); text-align:right; }}
    .grid {{ margin-top: 14px; display:grid; gap: 14px; }}
    .panel {{
      border: 1px solid var(--line);
      border-radius: 14px;
      background: rgba(255,255,255,.05);
      box-shadow: var(--shadow);
      overflow: hidden;
    }}
    .panel .hd {{
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      background: rgba(255,255,255,.06);
      display:flex; align-items:center; justify-content: space-between; flex-wrap:wrap; gap: 10px;
    }}
    .panel .bd {{ padding: 12px; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; }}
    .cards {{ display:grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
    @media (max-width: 820px) {{ .cards {{ grid-template-columns: repeat(2, 1fr); }} }}
    .card {{
      border: 1px solid rgba(255,255,255,.12);
      border-radius: 12px;
      background: rgba(255,255,255,.05);
      padding: 12px;
    }}
    .card .k {{ font-size: 12px; color: var(--muted); }}
    .card .v {{ font-size: 28px; font-weight: 800; margin-top: 6px; }}
    .card .p {{ font-size: 12px; color: var(--muted); margin-top: 4px; }}
    .bar {{
      height: 20px;
      border-radius: 999px;
      overflow: hidden;
      display:flex;
      border: 1px solid rgba(255,255,255,.14);
      background: rgba(255,255,255,.06);
    }}
    .seg {{
      height: 100%;
      display:flex;
      align-items:center;
      justify-content:center;
      font-size: 11px;
      color: rgba(0,0,0,.75);
      font-weight: 800;
      min-width: 18px;
    }}
    .seg-empty {{
      color: var(--muted);
      font-weight: 700;
    }}
    .legend {{
      margin-top: 10px;
      display:flex;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--muted);
    }}
    .dot {{
      width: 10px; height: 10px; border-radius: 3px; display:inline-block; margin-right: 6px; border: 1px solid rgba(255,255,255,.18);
    }}
    .sub {{ margin-top: 6px; font-size: 12px; color: var(--muted); }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{
      border-bottom: 1px solid rgba(255,255,255,.08);
      padding: 10px 10px;
      vertical-align: top;
      font-size: 13px;
    }}
    th {{ text-align:left; color: var(--muted); font-weight: 800; }}
    td.dim {{ font-weight: 800; }}
    .note {{ font-size: 12px; color: var(--muted); line-height: 1.5; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div class="title">
        <strong>{html.escape(title)}</strong>
        <span>输入：<span class="mono">{html.escape(str(input_path))}</span></span>
      </div>
      <div class="meta">
        <div>样本数：<b>{stats.total}</b></div>
        <div>生成时间：<span class="mono">{html.escape(gen_at)}</span></div>
      </div>
    </div>

    <div class="grid">
      <div class="panel">
        <div class="hd">
          <div><b>1) 总体 winner 分布</b> <span class="note">（按 judge_output.winner 统计）</span></div>
        </div>
        <div class="bd">
          <div class="cards">
            {''.join(overall_cards)}
          </div>
          <div style="margin-top:12px" class="bar">{overall_bar}</div>
          <div class="legend">
            <span><i class="dot" style="background:rgba(255,107,107,.70)"></i>A</span>
            <span><i class="dot" style="background:rgba(101,214,173,.70)"></i>B</span>
            <span><i class="dot" style="background:rgba(255,209,102,.70)"></i>TIE</span>
            <span><i class="dot" style="background:rgba(255,255,255,.22)"></i>OTHER/缺失</span>
          </div>
          <div class="sub">总计 {overall_total} 条（忽略空行；OTHER 表示缺失/非 A/B/TIE）</div>
        </div>
      </div>

      <div class="panel">
        <div class="hd">
          <div><b>2) 各维度 winner 分布</b> <span class="note">（按 judge_output.per_dimension[dim].winner 统计）</span></div>
          <div class="note">维度数：<b>{len(stats.per_dim)}</b></div>
        </div>
        <div class="bd">
          <table>
            <thead>
              <tr>
                <th style="width:180px">维度</th>
                <th style="width:320px">计数</th>
                <th>堆叠图</th>
              </tr>
            </thead>
            <tbody>
              {''.join(rows) if rows else '<tr><td colspan="3" class="note">没有 per_dimension 数据</td></tr>'}
            </tbody>
          </table>
          <div class="note" style="margin-top:10px">
            说明：每个维度的条形图分母是“该维度存在 winner 的样本数”，因此不同维度的总数可能不同（例如某些样本缺少某些维度）。
          </div>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "-i",
        "--input",
        type=str,
        default="data/judged_results_200.jsonl",
        help="输入 JSONL 路径（默认：data/judged_results_200.jsonl）",
    )
    ap.add_argument(
        "--stats-json",
        type=str,
        default="analyze/judge_eval_200/stats.json",
        help="输出统计 JSON（默认：analyze/judge_eval_200/stats.json）",
    )
    ap.add_argument(
        "--per-dim-csv",
        type=str,
        default="analyze/judge_eval_200/per_dimension.csv",
        help="输出逐维统计 CSV（默认：analyze/judge_eval_200/per_dimension.csv）",
    )
    ap.add_argument(
        "-o",
        "--output-html",
        type=str,
        default="analyze/judge_eval_200/report.html",
        help="输出 HTML 报告（默认：analyze/judge_eval_200/report.html）",
    )
    ap.add_argument(
        "--title",
        type=str,
        default="Judge 结果分析报告（200 条）",
        help="报告标题",
    )
    args = ap.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        raise SystemExit(f"输入文件不存在：{in_path}")

    items = read_jsonl(in_path)
    stats = compute_stats(items)

    print_stats(stats)

    stats_json_path = Path(args.stats_json)
    stats_json_path.parent.mkdir(parents=True, exist_ok=True)
    write_stats_json(stats, stats_json_path, in_path)

    per_dim_csv_path = Path(args.per_dim_csv)
    per_dim_csv_path.parent.mkdir(parents=True, exist_ok=True)
    write_per_dim_csv(stats, per_dim_csv_path)

    out_html = Path(args.output_html)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(build_report_html(stats, in_path, args.title), encoding="utf-8")

    print()
    print("[OK] 已生成：")
    print(f"- {stats_json_path}")
    print(f"- {per_dim_csv_path}")
    print(f"- {out_html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

