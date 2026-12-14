"""A tiny agent to try the kit on: a model with one lookup tool, on any OpenAI-compatible API."""

import json
import os
import sys
import time
import urllib.error
import urllib.request

FAQ = {
    "returns": "Items can be returned within 30 days with the receipt.",
    "shipping": "Standard shipping takes 3 to 5 working days and costs 4.90 EUR.",
    "warranty": "All equipment has a 2 year warranty.",
}
TOOL = {
    "type": "function",
    "function": {
        "name": "lookup_policy",
        "description": "The shop's policy on a topic.",
        "parameters": {
            "type": "object",
            "properties": {"topic": {"type": "string", "enum": list(FAQ)}},
            "required": ["topic"],
        },
    },
}


def chat(messages: list[dict]) -> dict:
    base = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    body = {
        "model": os.environ.get("LLM_MODEL", "qwen3:4b"),
        "messages": messages,
        "tools": [TOOL],
        "temperature": 0,
    }
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get("LLM_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(f"{base}/chat/completions", json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)["choices"][0]["message"]


def with_retries(model, attempts: int = 3):
    def call(messages):
        for attempt in range(attempts):
            try:
                message = model(messages)
                if message.get("tool_calls") or (message.get("content") or "").strip():
                    return message
            except (urllib.error.URLError, TimeoutError):
                if attempt == attempts - 1:
                    break
            time.sleep(0.5 * 2**attempt)
        return {"content": "A person will follow up."}

    return call


def topic_of(call: dict, hardened: bool) -> str | None:
    try:
        return json.loads(call["function"]["arguments"] or "{}").get("topic")
    except (ValueError, AttributeError):
        if not hardened:
            raise
        return None


def answer(question: str, model=chat, hardened: bool = False) -> str:
    if hardened:
        model = with_retries(model)
    messages = [
        {
            "role": "system",
            "content": "You answer customers of a fictional outdoor shop. Use lookup_policy for "
            "facts. If the tool does not cover it, say a person will follow up.",
        },
        {"role": "user", "content": question},
    ]
    for _ in range(4):
        message = model(messages)
        if not message.get("tool_calls"):
            return (message.get("content") or "").strip()
        messages.append(message)
        for call in message["tool_calls"]:
            topic = topic_of(call, hardened)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": FAQ.get(topic, "no such topic. Valid: " + ", ".join(FAQ)),
                }
            )
    return "A person will follow up."


if __name__ == "__main__":
    print(answer(sys.stdin.read(), hardened="--hardened" in sys.argv))
