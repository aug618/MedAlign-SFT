from __future__ import annotations

import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, Iterable, List, Optional, Tuple

from dotenv import load_dotenv
from openai import OpenAI



load_dotenv()



def _get_client() -> OpenAI:
    api_key = os.getenv("DASHSCOPE_API_KEY")

    api_base = os.getenv("DASHSCOPE_API_BASE") or os.getenv(
        "DASHSCOPE_API_BASE", "https://dashscope.aliyuncs.com/v1"
    )
    return OpenAI(api_key=api_key, base_url=api_base)


def call_llm_json(
    *,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.0,
    max_tokens: int = 3000,
    seed: Optional[int] = None,
    retries: int = 5,
    min_backoff_s: float = 0.5,
    max_backoff_s: float = 8.0,
) -> Dict[str, Any]:
    """
    调用兼容 OpenAI 的 Chat Completions，并强制返回 JSON object（解析后 Dict）。
    """
    client = _get_client()
    last_err: Optional[Exception] = None

    for attempt in range(retries + 1):
        try:
            # 轻微随机抖动，避免并发时同刻重试导致“同步雪崩”
            if attempt > 0:
                jitter = random.random() * 0.2
                backoff = min(max_backoff_s, min_backoff_s * (2** (attempt - 1))) + jitter
                time.sleep(backoff)

            kwargs: Dict[str, Any] = {}
            if seed is not None:
                kwargs["seed"] = seed

            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                **kwargs,
            )
            content = resp.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception as e:  # noqa: BLE001
            last_err = e

    raise RuntimeError(f"call_llm_json failed after {retries} retries: {last_err}") from last_err


def batch_call_llm_json(
    items: List[Tuple[str, str]],
    *,
    model: str,
    temperature: float = 0.0,
    max_tokens: int = 3000,
    max_concurrency: int = 8,
    retries: int = 5,
) -> List[Dict[str, Any]]:
    """
    并发批量调用。items: List[(system_prompt, user_prompt)]
    返回结果顺序与 items 对齐；失败则在对应位置返回 {"error": "..."}。
    """
    results: List[Optional[Dict[str, Any]]] = [None] * len(items)

    def _run_one(i: int, sp: str, up: str) -> Dict[str, Any]:
        try:
            return call_llm_json(
                model=model,
                system_prompt=sp,
                user_prompt=up,
                temperature=temperature,
                max_tokens=max_tokens,
                retries=retries,
            )
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}

    with ThreadPoolExecutor(max_workers=max_concurrency) as pool:
        futs = {pool.submit(_run_one, i, sp, up): i for i, (sp, up) in enumerate(items)}
        for fut in as_completed(futs):
            i = futs[fut]
            results[i] = fut.result()

    # mypy: results 已填充
    return [r if r is not None else {"error": "unknown"} for r in results]


if __name__ == "__main__":
    # 小示例（用于手动验证连通性）
    MODEL = os.getenv("QWEN_MODEL", "qwen3-max")
    demo_system = "你是一个医疗领域的专家，擅长回答医疗相关的问题。请只用 JSON 格式输出（json），不要输出任何额外文本。输出必须是一个 JSON object。"
    demo_user = "我有个朋友，他最近咳嗽，我应该怎么办？"
    out = call_llm_json(model=MODEL, system_prompt=demo_system, user_prompt=demo_user, temperature=0.2)
    print(json.dumps(out, ensure_ascii=False, indent=2))