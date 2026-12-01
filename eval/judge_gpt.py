#!/usr/bin/env python3
"""Judge agent answers with an OpenAI-compatible chat model.

Works with the OpenAI API or any compatible endpoint (Azure OpenAI, vLLM with a
judge model, or an internal gateway). The API key is read from
``OPENAI_API_KEY`` unless ``--api-key`` is given.

The judge receives the question, the reference answer and the model answer, and
returns a JSON object ``{"correct": true/false, "reason": "..."}``. Requests that
keep failing are recorded as ``null`` and reported separately, never as wrong.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests

PROMPT = (
    "Question: {question}\nReference answer: {reference}\nModel answer: {prediction}\n\n"
    "Decide whether the model answer is semantically equivalent to the reference answer. "
    "Numbers, letters and entities must match. Equivalent paraphrases count as correct. "
    "Off-topic, contradictory or missing answers count as incorrect. "
    'Reply with one JSON object only: {{"correct": true, "reason": "..."}}'
)


def judge(session: requests.Session, api_base: str, model: str, key: str,
          question: str, reference: str, prediction: str, retries: int = 4):
    prompt = PROMPT.format(question=question, reference=reference, prediction=prediction)
    for attempt in range(retries + 1):
        try:
            response = session.post(
                f"{api_base.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model,
                      "messages": [{"role": "user", "content": prompt}],
                      "max_tokens": 400,
                      "temperature": 0.0},
                timeout=120,
            )
            if response.status_code == 200:
                text = (response.json().get("choices") or [{}])[0].get("message", {}).get("content") or ""
                match = re.search(r"\{[\s\S]*\}", text)
                if match:
                    value = json.loads(match.group(0))
                    return bool(value.get("correct")), str(value.get("reason", ""))[:200]
        except Exception:  # noqa: BLE001 - retried below
            pass
        time.sleep(1 + attempt)
    return None, "judge_failed"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bench", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--api-base", default=os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1"))
    parser.add_argument("--model", default=os.environ.get("JUDGE_MODEL", "gpt-4o"))
    parser.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", ""))
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    key = args.api_key or os.environ.get("OPENAI_API_KEY", "")
    if not key and "localhost" not in args.api_base and "127.0.0.1" not in args.api_base:
        raise SystemExit("set OPENAI_API_KEY or pass --api-key")

    with open(args.bench, encoding="utf-8") as handle:
        items = (json.loads(line) for line in handle if line.strip())
        bench = {str(item["sample_id"]): item for item in items}
    rows = [json.loads(line) for line in open(args.run, encoding="utf-8") if line.strip()]
    rows = [row for row in rows if str(row.get("sample_id")) in bench]
    session = requests.Session()

    def one(row: dict) -> dict:
        item = bench[str(row["sample_id"])]
        prediction = str(row.get("final_answer") or row.get("extracted_answer") or "").strip()
        ok, reason = judge(session, args.api_base, args.model, key,
                           item.get("question", ""), str(item.get("reference_answer", "")), prediction)
        return {"sample_id": row["sample_id"], "bucket": item.get("bucket"),
                "gt": item.get("reference_answer"), "pred": prediction,
                "gpt_correct": ok, "reason": reason}

    started = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for index, value in enumerate(pool.map(one, rows), 1):
            results.append(value)
            if index % 100 == 0:
                print(f"progress {index}/{len(rows)} {time.time() - started:.0f}s", flush=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=1)
    judged = [row for row in results if row["gpt_correct"] is not None]
    correct = [row for row in judged if row["gpt_correct"]]
    print(json.dumps({"n": len(results), "judged": len(judged), "correct": len(correct),
                      "acc": round(len(correct) / max(1, len(judged)), 4),
                      "failed": len(results) - len(judged),
                      "secs": round(time.time() - started, 1)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
