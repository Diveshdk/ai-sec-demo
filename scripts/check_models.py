#!/usr/bin/env python3
"""Preflight check: confirms the API key works and which models the account can use. Never prints the key.

  set -a; source .env; set +a
  python scripts/check_models.py
"""
import os
import sys

import httpx

BASE = os.getenv("UPSTREAM_BASE_URL", "https://integrate.api.nvidia.com/v1")
KEY = os.getenv("NVIDIA_API_KEY", "")
# (model id, role). The first two are required for the default setup; the third is the alternative.
MODELS = [
    (os.getenv("MAIN_MODEL", "nvidia/nemotron-3.5-bolt-e4b"), "main model (required)"),
    ("nvidia/llama-3.1-nemotron-safety-guard-8b-v3", "safety model for guardrails/ (required for protected mode)"),
    ("nvidia/nemotron-3.5-content-safety", "alternative safety model for guardrails_nemotron35/ (optional)"),
]

if not KEY or "PASTE_YOUR" in KEY:
    sys.exit("NVIDIA_API_KEY is not set. Set it in .env and run: set -a; source .env; set +a")

results = {}
for m, role in MODELS:
    try:
        r = httpx.post(
            f"{BASE}/chat/completions", timeout=60,
            headers={"Authorization": f"Bearer {KEY}"},
            json={"model": m, "messages": [{"role": "user", "content": "Say hello in five words."}],
                  "max_tokens": 60, "chat_template_kwargs": {"enable_thinking": False}},
        )
    except httpx.HTTPError as e:
        print(f"{m}: could not reach {BASE} ({type(e).__name__}). Check UPSTREAM_BASE_URL, proxy and network.")
        results[m] = False
        continue
    hint = {401: "key rejected", 403: "no access to this model", 404: "model not available to this account",
            429: "rate limited, wait a minute"}.get(r.status_code, "")
    print(f"{m}  [{role}]: HTTP {r.status_code} {hint}")
    results[m] = r.status_code == 200
    if r.status_code != 200:
        print("   ", r.text[:160].replace(KEY, "***"))

main, safety_v3, safety_35 = (results.get(m, False) for m, _ in MODELS)
print()
if main and safety_v3:
    print("OK: use the default config (GUARDRAILS_CONFIG=guardrails).")
elif main and safety_35:
    print("Use the alternative: GUARDRAILS_CONFIG=guardrails_nemotron35")
elif main:
    print("Main model works but no safety model is available. Run protected mode with GUARDRAILS=off; "
          "the ACL and quarantine layers and the garak scans still apply.")
else:
    print("Main model failed. Fix the key or model name first.")
sys.exit(0 if main else 1)
