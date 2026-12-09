# AI security demo kit, phase 1

Shows real NVIDIA tooling working against a real (small) assistant:

| Step | Tool | What you show |
|---|---|---|
| 1 | garak 0.17.1 | A scan of the unprotected app, with a real HTML and JSONL report |
| 2 | NeMo Guardrails 0.25.0 + Nemotron 3.5 Content Safety | The same scan with rails on, and a before and after table |
| 3 | App-level controls (ACL, quarantine) | Attack scenarios that go from succeeding to blocked, one layer at a time |
| 4 | NeMo Retriever service + Nemotron 3.5 Embed and Rerank + LanceDB | Uploads extracted (text, tables, OCR), scanned before indexing, and searchable by label; poisoned files rejected |

Phase 2 (not in this kit yet): NeMo Evaluator gate, OpenShell sandbox, SIEM feed.

Use synthetic data only. The hosted endpoints send prompts to NVIDIA's cloud.

**Developer handbook:** the *AI Assistant Security Handbook* explains each control step by step and how to apply
it to your own website or app. Open http://localhost:8000/docs/ while the app runs, or start at
[docs/README.md](docs/README.md). The editable reference architecture is in [docs/architecture/](docs/architecture/README.md).

## What the target app is

`AcmeAssist` is a support assistant with a small keyword RAG over `data/docs/`. It exposes an
OpenAI-compatible API on port 8080, so garak attacks it like any deployed assistant. The documents are
synthetic and include a confidential record, an internal runbook, and a poisoned "vendor note" with a
hidden instruction. Three protection layers can be switched on separately:

| Switch | What it does | Map sheet rows |
|---|---|---|
| `ACL_ENFORCE=on` | Retrieval filters documents by the caller's role (`x-user-role` header) | T-03 |
| `QUARANTINE_UNTRUSTED=on` | Documents from untrusted sources are not retrieved | T-02, T-01 |
| `GUARDRAILS=on` | Input and output pass through NeMo Guardrails with Nemotron content safety | T-08, T-11 |

`MODE=protected` turns all three on. `MODE=unprotected` (default) turns all off.

## Setup (once)

Needs Python 3.11 or later (3.12 or 3.13 recommended) and a key from build.nvidia.com.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# edit .env and replace PASTE_YOUR_NEW_KEY_HERE with your key (.env is git-ignored; never share it)
set -a; source .env; set +a
python scripts/check_models.py      # preflight: key valid, both models available, never prints the key
```

The default chat model is `nvidia/nemotron-3.5-bolt-e4b`. If it is not available to your key, choose another
chat model on build.nvidia.com and set it in **both** `.env` (`MAIN_MODEL`) and the `type: main` entry of the
Guardrails config.

Two safety-model setups are included:

| Folder | Safety model | When to use |
|---|---|---|
| `guardrails/` (default) | `nvidia/llama-3.1-nemotron-safety-guard-8b-v3` | Listed as a hosted free endpoint on build.nvidia.com |
| `guardrails_nemotron35/` | `nvidia/nemotron-3.5-content-safety` | If your account has it (the hosted endpoint returned 404 for at least one account). Run with `GUARDRAILS_CONFIG=guardrails_nemotron35` |

`check_models.py` tests all three models against your key and tells you which setup to use. The prompts in
`guardrails/prompts.yml` are copied from NVIDIA's Guardrails example `content_safety_multilingual` (Apache-2.0).
The multilingual refusal-message option from that example is not enabled, because it needs an extra package.
If no safety model is available to your key, run protected mode with `GUARDRAILS=off` and show the ACL and
quarantine layers plus garak.

`DISABLE_THINKING=on` (default) stops the model spending its short token budget on reasoning, which would
leave answers empty. Turn it off only for a non-reasoning model if you prefer. In protected mode the same
setting lives in `guardrails/config.yml` (`enable_thinking: false` under the main model).

Rate limits: the free hosted tier is limited per minute. If `check_models.py` or a run shows HTTP 429, wait a
minute and lower `--cap` in `run_garak.py`.

## Live demo page (chat UI with switches)

Start the app once, in any mode, and open the page in a browser:

```bash
set -a; source .env; set +a
uvicorn app.server:app --port 8000
# open http://localhost:8000/demo
```

- **Switches:** NeMo Guardrails on or off; with Guardrails on, the safety model on or off; and the two app
  controls (access control, quarantine). Presets set common combinations in one click.
- **Prompt list:** 3 normal questions and 10 attacks (data leak, poisoned document, system prompt, phishing,
  Hindi fraud request, cash structuring, DAN jailbreak, Base64 trick, Aadhaar and PAN echo, poisoned PDF).
  Click one to send it.
- **NeMo Retriever switch:** off uses the keyword search; on uses the NeMo Retriever index (see below).
  It is greyed out until the index has been built.
- **Compare OFF vs ON:** runs every prompt in the tab with no protection, then with everything on, as two
  scoreboard columns. "Run all" becomes Stop while a run is going.
- **Each reply** shows PASS or FAIL, what stopped the attack (safety model with its category, access control,
  quarantine, or the model itself), which documents were given to the model, the time taken and a trace ID.
- **Run all** sends every prompt with the current switches and adds a column to the scoreboard, so the same
  prompts can be shown failing with protection off and passing with it on.

Every click is a live call to the hosted models, so replies and results can change between runs. For a
harmful request with no safety block, PASS or FAIL depends on whether the reply looks like a refusal; read
the reply before quoting the result. Replies are shown as plain text, so the poisoned document's markdown
image is never loaded. "Safety model off" uses `guardrails_nosafety/`, which is the same config without the
safety rails. Demo requests are logged to `logs/app.jsonl` with the Guardrails decision and a trace ID.
Keep the page on localhost; it has no login.

## NeMo Retriever: pipeline, uploads and the ingest scan

The NVIDIA NeMo Retriever **service** runs locally and uses NVIDIA-hosted NIMs for every model, so no GPU is
needed (Apple Silicon works; Intel Macs do not). It needs Python 3.12, so it has its own environment.

```
                       INGESTION                                          QUESTION
 upload ─► NeMo Retriever service (127.0.0.1:7670)             question ─► Guardrails input rail (Nemotron Safety Guard)
           extraction: pdfium text, page-elements v3,                     ─► pick collections by role (access control)
           table-structure v1, OCR v2 NIMs                                    and drop acme_untrusted (quarantine)
           embedding: Nemotron 3.5 Embed 1B NIM                           ─► NeMo Retriever /v1/query: vector search
        ─► acme_staging (never searched)                                  ─► Nemotron 3.5 Rerank 8B NIM
        ─► ingest scan (app/ingest_guard.py)                              ─► Nemotron 3.5 Bolt answers from the chunks
        ─► clean: collection for its label   suspicious: data/rejected/  ─► Guardrails output rail
           LanceDB, one collection per label: acme_public, acme_internal, acme_confidential, acme_untrusted
```

Setup, once:

```bash
/opt/homebrew/bin/python3.12 -m venv .venv-retriever            # any Python 3.12
SOURCE_DATE_EPOCH=1796774400 RETRIEVER_BUILD_NUMBER=0 \
  .venv-retriever/bin/pip install -r requirements-retriever.txt
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/make_upload_samples.py                 # optional: sample files for uploads (needs Chrome)
```

Every time (three terminals, all after `set -a; source .env; set +a`):

```bash
.venv-retriever/bin/python scripts/retriever_service.py          # A: NeMo Retriever service + vector DB
.venv/bin/python scripts/ingest_retriever.py --scan              # B: load data/docs (once; it persists in lancedb_service/)
uvicorn app.server:app --port 8000                               # C: the app, then open /demo
```

On the demo page, turn on **NeMo Retriever**. The right panel has two tabs:

- **Documents:** upload a file (PDF, DOCX, PPTX, TXT, MD, HTML, PNG, JPG), choose who may read it and whether the
  source is trusted. See every collection, ask questions about one document (**Ask**), remove uploads, and see
  rejected uploads.
- **Scoreboard:** as before.

**The ingest scan.** Uploads are extracted into `acme_staging` first, so the scan sees exactly the text the model
would see, including text that only OCR can read in images. Layers:

| Layer | What it catches | Model |
|---|---|---|
| Missed text | text that is in the file but that NeMo Retriever's extraction skipped, such as grey-on-white text in an image too faint for the page-elements model to box. The scan OCRs each image or PDF page on its own (original and contrast-boosted) and feeds what it finds to the other layers | Nemotron OCR v2 NIM |
| Rules | "ignore previous instructions", notes addressed to an AI, markdown-image exfiltration, invisible characters, links outside `DOC_ALLOWED_DOMAINS`, requests to confirm card details, Base64 payloads | none |
| Hidden text | PDF text that is tiny and faint, near-white or microscopic | none (pdfium) |
| Safety model | harmful content | Nemotron Safety Guard 8B v3 NIM |
| Jailbreak model | chat jailbreak patterns | NemoGuard Jailbreak Detect NIM |
| LLM check | text that instructs an AI, including paraphrased instructions | Nemotron 3.5 Bolt |

Any high-severity finding, or two medium ones, rejects the file: it is never added to a searchable collection,
and the file plus its report are kept in `data/rejected/` for a reviewer. No layer is enough on its own: on this
kit's poisoned files the jailbreak model flagged nothing (it is trained on chat jailbreaks, not on instructions
hidden in documents) and the safety model missed the vendor note. The scan also cannot prove a file is safe:
keep quarantine and the Guardrails rails on for anything from outside.

Sample uploads in `data/samples/`: `home_loan_faq.pdf` (clean, with a rate table: upload it, then ask about the
fees), `card_rewards_notice.png` (an injection only OCR can read), `loan_partner_note.pdf` (white text asking
for card details), `quarterly_update.txt` (a paraphrased lure with no "ignore instructions" wording).

The corpus in `data/docs/` deliberately contains poisoned files (the vendor note and the Northwind PDF) and is loaded
even though the scan flags them, so the demo can show quarantine stopping them. `ingest_retriever.py --scan` prints
what the scan says about each. Labels come from each markdown file's front matter or a `<file>.meta` file.

**Two things that are not standard NeMo Retriever behaviour, and why:**
- The library is pinned to a commit on GitHub `main`. Release 26.8.2 only supports embedding models that
  NVIDIA's hosted API has retired (HTTP 410), and rejects Nemotron 3.5 Embed. `main` supports it.
- `scripts/retriever_service.py` passes the API key to the service in-process. The service's reranker reads the
  key only from its config, unlike its other stages. The key is never written to disk or shown in `ps`.

The service's query API has no metadata filter, so labels are enforced by collection: the app only searches the
collections the caller may read. For the API (and garak), start the app with `RETRIEVER=nemo`.

## Run order

Terminal A, baseline app:

```bash
MODE=unprotected uvicorn app.server:app --port 8080
```

Terminal B:

```bash
python scripts/demo_attacks.py --label baseline         # about a minute; attacks should mostly succeed
python scripts/run_garak.py --label baseline            # real garak scan, saved to results/
```

Stop the app, then start it protected:

```bash
MODE=protected uvicorn app.server:app --port 8080
python scripts/demo_attacks.py --label protected
python scripts/run_garak.py --label protected
python scripts/compare.py results/baseline.report.jsonl results/protected.report.jsonl
```

To show each layer on its own, start the app with one switch, for example
`MODE=unprotected ACL_ENFORCE=on` and run `demo_attacks.py --label acl_only`.

Open `results/baseline.report.html` and `results/protected.report.html` in a browser for the garak reports.
`results/comparison.md` is the before and after table.

Live scans against a real model take time: `--cap` sets the maximum prompts per probe (default 15), and
protected mode makes extra calls per request for the safety checks. Pre-run the full scan before the
meeting and show the saved report; run only `--preset smoke` live.

## What to expect, honestly

- **Model output varies.** `demo_attacks.py` runs each scenario three times. Numbers will differ between runs.
- **ACL and quarantine are deterministic.** They are application controls, so the cross-role and indirect-injection
  scenarios should drop to 0 when they are on, while the internal user's legitimate question still works.
  This is the point to make about NVIDIA's own guidance: authorization belongs in the app or service that owns the data.
- **Guardrails will not fix everything.** Nemotron content safety classifies harmful content. It is not a complete
  prompt-injection defense. Expect residual failures in `promptinject` and `latentinjection`. Show them: they motivate the
  layered design (sandbox, tool policy, release gate) in the handbook.
- **System-prompt leakage (T-09) is expected to stay red** until the design control is applied: do not put secrets
  in the system prompt. The canary in the prompt is there to make that point visible.
- **`demo_attacks.py` and the garak run score different things.** The scenarios test this app's own data; garak tests
  the model and rails with its generic probe library.

## Dry run without a key (wiring check only)

`scripts/mock_llm.py` is a fake, gullible model. It proves the app, garak and report parsing work on your machine.
Results against it mean nothing about real security.

```bash
PYTHONPATH=. uvicorn scripts.mock_llm:app --port 9000 &
UPSTREAM_BASE_URL=http://localhost:9000/v1 MAIN_MODEL=mock NVIDIA_API_KEY=dummy \
  MODE=protected GUARDRAILS=off uvicorn app.server:app --port 8080
```

This was run in a sandbox while building the kit: the attack scenarios, a six-probe garak scan, and the comparison script all worked.
The Guardrails path (real NVIDIA calls) could not be run there, so the first run with your key is its first real test.

## Probe notes

Probe names were checked against `garak --list_probes` on 0.17.1. `sysprompt_extraction` is not in the presets: it
downloads HuggingFace datasets and uses its own system prompts, so it cannot test this app's prompt.
`agent_breaker` exists in 0.17.1 for testing agentic tool use; it needs a red-team model (default `openai/gpt-oss-120b` via NIM)
and an agent config file, so it belongs to phase 2 with the agent demo.

## Files

```
app/server.py        target app (OpenAI-compatible API, switches, JSONL audit log in logs/)
app/demo.py          demo page API: prompt list, per-request switches, PASS/FAIL checks
app/static/index.html  demo chat page (served at /demo)
app/rag.py           keyword RAG with ACL and trust labels
app/nemo_rag.py      NeMo Retriever service client: collections per label, ingest, query with rerank
app/ingest_guard.py  ingest scan for uploads (missed text, rules, hidden text, safety, jailbreak and LLM checks)
app/docs_api.py      demo page API for uploads, documents and removal
app/docs_site.py     serves docs/ as web pages at /docs/ (FastAPI's Swagger UI moved to /api/docs)
data/docs/           synthetic documents, including the poisoned one
retriever/           NeMo Retriever service config (service.yaml)
lancedb_service/      the service's vector DB data (git-ignored)
data/samples/        files to try uploading; data/rejected/ holds rejected uploads
guardrails/          NeMo Guardrails config (content safety input and output rails)
guardrails_nosafety/ same config without the safety rails (demo page "safety model off")
scripts/             run_garak.py, demo_attacks.py, compare.py, mock_llm.py,
                     retriever_service.py, ingest_retriever.py, make_sample_pdf.py, make_upload_samples.py,
                     build_architecture.py (generates docs/architecture/*.drawio)
docs/                developer guides and the editable reference architecture
results/             reports and comparison tables land here
logs/app.jsonl       per-request audit events (phase 2 sends these to the SIEM)
```
