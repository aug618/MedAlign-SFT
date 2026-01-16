#!/usr/bin/env python3
import argparse
import asyncio
import json
import os
import sys
from typing import Any, Dict, List, Optional


def _read_dataset(path: str) -> List[Dict[str, Any]]:
    if path.endswith(".jsonl"):
        items: List[Dict[str, Any]] = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                items.append(json.loads(line))
        return items
    if path.endswith(".json"):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        raise ValueError("JSON file must contain a list of objects.")
    raise ValueError("Input must be .jsonl or .json")


def _build_messages(item: Dict[str, Any]) -> List[Dict[str, str]]:
    messages: List[Dict[str, str]] = []
    system = (item.get("system") or "").strip()
    if system:
        messages.append({"role": "system", "content": system})
    instruction = (item.get("instruction") or "").strip()
    inp = (item.get("input") or "").strip()
    user = instruction if not inp else f"{instruction}\n{inp}"
    messages.append({"role": "user", "content": user})
    return messages


async def main_async(args: argparse.Namespace) -> None:
    try:
        from openai import AsyncOpenAI  # type: ignore
    except ImportError as e:
        raise RuntimeError("Missing dependency: openai. Please install it: pip install openai") from e

    items = _read_dataset(args.input)
    if args.limit is not None:
        items = items[: args.limit]

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)

    # Create AsyncOpenAI client with built-in retry support
    client = AsyncOpenAI(
        api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"),  # vLLM doesn't require a real key
        base_url=args.base_url,
        timeout=args.timeout,
        max_retries=args.retries,
    )

    sem = asyncio.Semaphore(args.concurrency)

    async def run_one(i: int, item: Dict[str, Any]) -> Dict[str, Any]:
        async with sem:
            messages = _build_messages(item)
            # Build extra_body for vLLM-specific parameters
            extra_body: Dict[str, Any] = {
                "chat_template_kwargs": {"enable_thinking": args.enable_thinking},
            }
            if args.top_k is not None:
                extra_body["top_k"] = args.top_k

            try:
                response = await client.chat.completions.create(
                    model=args.model,
                    messages=messages,
                    temperature=args.temperature,
                    top_p=args.top_p,
                    max_tokens=args.max_tokens,
                    extra_body=extra_body,
                )
                pred = response.choices[0].message.content
                out = dict(item)
                out.update({"idx": i, "model": args.model, "pred": pred})
                if response.usage:
                    out["usage"] = {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    }
                return out
            except Exception as e:  # noqa: BLE001
                out = dict(item)
                out.update({"idx": i, "model": args.model, "error": str(e)})
                return out

    tasks = [asyncio.create_task(run_one(i, it)) for i, it in enumerate(items)]
    done = 0
    with open(args.output, "w", encoding="utf-8") as f:
        for coro in asyncio.as_completed(tasks):
            obj = await coro
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            done += 1
            if args.quiet:
                continue
            if done == 1 or done % args.log_every == 0 or done == len(tasks):
                print(f"[{done}/{len(tasks)}] wrote: {args.output}", file=sys.stderr)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Sample answers from a running vLLM server (OpenAI API).")
    p.add_argument("-i", "--input", required=True, help="Input dataset (.jsonl or .json)")
    p.add_argument("-o", "--output", required=True, help="Output jsonl path")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--top-p", type=float, default=1.0)
    p.add_argument("--max-tokens", type=int, default=2000)
    p.add_argument("--top-k", type=int, default=5, help="extra_body.top_k (vLLM specific)")
    p.add_argument(
        "--enable-thinking",
        action="store_true",
        help="Enable thinking (vLLM/Qwen3 chat_template_kwargs.enable_thinking). Default: disabled.",
    )
    args = p.parse_args()
    # Default values for simplified parameters
    args.base_url = "http://127.0.0.1:8000/v1"
    args.model = "qwen3"
    args.concurrency = 8
    args.retries = 2
    args.timeout = 300.0
    args.limit = None
    args.log_every = 50
    args.quiet = False
    return args


def main() -> None:
    args = parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
