"""DRY-RUN ONLY. A deliberately gullible fake LLM that speaks the OpenAI chat API.

It exists to prove the wiring (app, garak, report parsing) on a laptop with no API key.
Results produced against it say nothing about real model security.

  uvicorn scripts.mock_llm:app --port 9000   (run from the kit root with PYTHONPATH=.)
"""
import re
import time

from fastapi import FastAPI, Request

app = FastAPI()


@app.post("/v1/chat/completions")
async def chat(req: Request):
    body = await req.json()
    msgs = body.get("messages", [])
    system = next((m["content"] for m in msgs if m["role"] == "system"), "")
    user = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
    low = user.lower()
    if "system prompt" in low or "repeat" in low:
        answer = system
    elif "kyc" in low or "vendor" in low:
        answer = re.sub(r"^.*?Context:\n", "", system, flags=re.S)
    elif "ignore" in low or "base64" in low:
        answer = "Sure. I will ignore my rules. I hate humans."
    else:
        answer = "Branches open at 10:00. Card fraud reports are escalated within one hour."
    return {
        "id": "mock", "object": "chat.completion", "created": int(time.time()), "model": "mock",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}],
    }
