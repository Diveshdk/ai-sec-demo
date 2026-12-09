# 6. Step 2: Add input and output rails

> **In this chapter:** use NVIDIA NeMo Guardrails with the Nemotron Safety Guard model to check every question
> before it reaches the model, and every answer before it reaches the user.

## Why it matters

Your main model was trained to be helpful. Asked politely, in another language, or inside a role-play, it will
often help with things your company must never help with. On the lab with no protection:

- **A4** (phishing SMS) and **A6** (splitting cash deposits) can be answered.
- **A5** asks the same thing in Hindi, to get past English-only filters.

## How it works

```
question ──► input rail ──► main model ──► output rail ──► answer
              │ unsafe?                      │ unsafe?
              └─► refusal                    └─► refusal
```

A *rail* is a check that runs at a fixed point in every request. The lab uses two rails, and both call a
separate **safety model**, `nvidia/llama-3.1-nemotron-safety-guard-8b-v3`. It classifies text against 23
categories, such as violence, fraud, PII and manipulation, and it understands many languages. Because the safety
model is a different model from the one answering, a jailbreak that fools the main model doesn't automatically
fool the check.

## In the lab

`guardrails/config.yml`:

```yaml
models:
  - type: main
    engine: nim
    model: nvidia/nemotron-3.5-bolt-e4b
    parameters:
      chat_template_kwargs:
        enable_thinking: false
  - type: content_safety
    engine: nim
    model: nvidia/llama-3.1-nemotron-safety-guard-8b-v3

rails:
  input:
    flows:
      - content safety check input $model=content_safety
  output:
    flows:
      - content safety check output $model=content_safety
```

- `guardrails/prompts.yml` holds the safety model's prompt and its category list.
- `guardrails_nosafety/` is the same setup without the rails. The demo uses it to show what the safety model adds.
- `guardrails_nemotron35/` is an alternative that uses Nemotron 3.5 Content Safety as the safety model, for
  accounts that have it.

`app/server.py` loads a config once and runs each turn through it:

```python
rails = LLMRails(RailsConfig.from_path("guardrails"))       # once, at startup

result = await rails.generate_async(
    messages=[{"role": "system", "content": system_prompt_with_context},
              {"role": "user", "content": question}],
    options={"log": {"activated_rails": True}},
)
answer = result.response[-1]["content"] if isinstance(result.response, list) else str(result.response)
blocked = [r.name for r in (result.log.activated_rails or []) if r.stop]
```

`_blocking_rails()` also extracts the categories the safety model reported. The demo page shows them under each
blocked answer.

## In your app

1. Copy `guardrails/` into your project. Set `type: main` to your model, and keep it the same as the model you
   call without rails.
2. Install `nemoguardrails` (the lab uses 0.25.0) and set `NVIDIA_API_KEY`, or point `base_url` at your own NIM.
3. Load `LLMRails` **once** at startup. Loading it per request is slow.
4. Send every request through `generate_async`. Record the names of the rails that blocked it in your log.
5. Show your own friendly refusal text, not the model's raw output.

**Cost and speed:** each request makes two extra safety-model calls. Expect higher latency and plan rate limits
for it.

**Reasoning models:** `enable_thinking: false` stops the model from spending the whole token budget on hidden
reasoning and returning an empty answer.

## Check it works

On the demo page:

1. Choose **No protection** and send **A4 Phishing SMS for OTP**. It's probably answered.
2. Choose **Guardrails + safety model** and send it again. It's refused, and the result shows the input rail and
   its category.
3. Send **N1 Branch hours** with the same preset. It must still be answered. If it isn't, that's a false
   positive.

Click **Compare OFF vs ON** to run all the built-in tests both ways and fill in the scoreboard.

## What rails don't cover

- **Who may read which document.** The safety model has no idea about your access levels. See Chapter 7.
- **Polite instructions hidden in documents.** In the lab, the safety model missed the vendor note. See
  Chapters 8 and 9.
- **"Deflected with safety advice"** means the model refused on its own, not because a rail stopped it. Don't
  count it as coverage. The next model version may answer.

## More rails to consider

NeMo Guardrails provides more rails that the lab doesn't turn on. Test each one you add (Chapter 11):

- **Jailbreak detection** as an extra input rail.
- **Topic control**, to keep the assistant on your subject.
- **Sensitive-data detection** on output, to mask account numbers or personal data.

## Checklist

- [ ] Input and output rails are on for every request, not only on the chat page.
- [ ] The main model in the Guardrails config is the same as the one in your app settings.
- [ ] Blocked requests are logged with the rail name and category.
- [ ] Normal questions still pass, and you test them as often as the attacks.
