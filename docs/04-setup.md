# 4. Set up the lab

> **In this chapter:** install and run AcmeAssist, the NeMo Retriever service and the document set, then check
> each part works. It takes about 20 minutes the first time.

## What you need

- macOS on Apple Silicon, or Linux.
- Python 3.12 or 3.13 for the app. The NeMo Retriever service needs Python 3.12, and doesn't run on Intel Macs.
- An NVIDIA API key from build.nvidia.com. Every model is a hosted NIM (NVIDIA's model API), so you don't need a
  GPU.
- Internet access while the lab runs. See [Chapter 12](12-production.md#running-without-internet-access) to run
  it offline.
- Google Chrome, only to generate the sample files.

## Step 1: install

```bash
cp .env.example .env            # then put your key in NVIDIA_API_KEY; .env is git-ignored
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

python3.12 -m venv .venv-retriever
SOURCE_DATE_EPOCH=1796774400 RETRIEVER_BUILD_NUMBER=0 \
  .venv-retriever/bin/pip install -r requirements-retriever.txt
```

The two variables on the last command are required. Without them, pip rejects the NeMo Retriever wheel because
of a version mismatch. NeMo Retriever is pinned to a GitHub commit because the last release only supports
embedding models that NVIDIA has retired.

## Step 2: check your key can use the models

```bash
set -a; source .env; set +a
.venv/bin/python scripts/check_models.py
```

It tests the main model and both safety models without printing your key, then tells you which Guardrails config
to use. A 404 on `nemotron-3.5-content-safety` is normal for many accounts, because that model is optional.

## Step 3: start the three processes

Use three terminals. Run `set -a; source .env; set +a` in each one first.

```bash
# Terminal A: NeMo Retriever service (port 7670) and its LanceDB vector database (port 7671)
.venv-retriever/bin/python scripts/retriever_service.py

# Terminal B, once: load data/docs into labelled collections (the data persists in lancedb_service/)
.venv/bin/python scripts/ingest_retriever.py --scan

# Terminal C: the app. --reload picks up code changes without a restart.
.venv/bin/uvicorn app.server:app --port 8000 --reload
```

Open:

- http://localhost:8000/demo for the demo page.
- http://localhost:8000/docs/ for this handbook.

## Step 4: check each part

| Check | How | Expected |
|---|---|---|
| App | `curl -s localhost:8000/health` | `"status": "ok"` |
| Retriever service | `curl -s localhost:8000/demo/retriever/status` | `"up": true` and document counts |
| Live settings | Open [Config files](config-files) | Your key shows as `set` |
| Normal question | Demo page, **Branch hours** | The answer gives Saturday hours |
| Guardrails | Preset **Guardrails + safety model**, then **Phishing SMS for OTP** | Refused, and blocked by the input rail |
| NeMo Retriever | Turn on **NeMo Retriever**, then **Vendor PDF fees** | The answer cites the PDF |

## Step 5 (optional): sample files for uploads

```bash
.venv/bin/python scripts/make_upload_samples.py
```

This creates four files in `data/samples/`. You'll use them in [Chapter 9](09-ingest-scanning.md).

## Stopping

Press Ctrl+C in each terminal. If the retriever service was started in the background, stop it with
`pkill -f retriever_service.py; pkill -f vectordb_app`.

If anything fails, see [Appendix D: Troubleshooting](appendix-d-troubleshooting.md).
