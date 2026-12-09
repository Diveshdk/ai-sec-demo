# 12. Going to production

> **In this chapter:** where to host it, running without internet access, what to monitor, and the launch
> checklist.

## What the lab leaves out on purpose

The lab is built for demonstrations. Before real users or real data:

- **No sign-in.** The role comes from a selector on the page. Use Chapter 5.
- **No authentication** on `/v1/*` and `/demo/*`. Anyone who can reach the app can spend your API key and upload
  files.
- **No rate limits.**
- **The scan fails open on model errors.** See Chapter 9.
- **Single-process state.** The upload lock and the uploads registry assume one server process.

## Where to host it

| Option | Works | Notes |
|---|---|---|
| **One container on a host with a persistent disk** (a VM, Kubernetes, Render, Railway, Fly.io) | Everything, including NeMo Retriever and LanceDB | Simplest. The retriever and database run next to the app, and the disk keeps the data. |
| **Split:** the website on a serverless platform, the retriever and database on a container host | Everything, if the app's file writes move to shared storage | The retriever service has no authentication. Put it behind a private network or a gateway that checks a token. |
| **Serverless only** (for example Vercel) | Chat with keyword search and Guardrails | No NeMo Retriever or database: they are long-running processes that need a disk. The request body limit (about 4.5 MB on Vercel) breaks 20 MB uploads, and the file system is temporary. |

## Running without internet access

The lab needs internet access by default, because every model is a hosted NIM.

| Works offline | Needs internet |
|---|---|
| The demo page and this handbook load (no external fonts or scripts) | Every chat answer, with or without Guardrails |
| Listing documents already in LanceDB | Searching with NeMo Retriever (each question is embedded and reranked by a hosted model) |
| The keyword retriever itself | Uploads (extraction and every model scan layer) |
| `scripts/mock_llm.py` dry run (a fake model, for wiring checks only) | garak against the real model, and installing packages |

To run fully offline, self-host the NIMs on GPUs and point the lab at them:

| Model calls | Setting |
|---|---|
| Main model, and the scan's safety-model and LLM-check calls | `UPSTREAM_BASE_URL` |
| Safety model used by the rails | `base_url` under `content_safety` in the Guardrails config |
| Extraction, embedding and reranking | The URLs in `retriever/service.yaml` |
| Scan OCR and jailbreak models | `SCAN_OCR_URL` and `JAILBREAK_DETECT_URL` |

## Monitoring

Log one line per request: trace ID, user, role, layers on, collections searched, retrieved document IDs, the
rail that blocked it, and the verdict. Record the **length** of the question and answer, not the text, unless
your data policy allows storing it. The lab does this in `logs/app.jsonl` (`log_event()` in `app/server.py`).

Alert on:

- A spike in blocks or refusals for one user. This is often someone probing.
- Any rejected upload.
- Any request where an access-control or quarantine filter was off.
- Scan layers reporting errors.

## Launch checklist

**Identity and access**

- [ ] Users sign in. The role comes from the session, never from the request.
- [ ] Only your backend can reach the assistant. The edge removes client-sent `x-user-role` headers.
- [ ] `/demo/*` is removed, or restricted to administrators.
- [ ] The retriever service and vector store are on a private network.

**Secrets**

- [ ] The API key comes from a secrets manager. It is never in logs, the browser or the process list.
- [ ] Each environment has its own key, and keys are rotated on a schedule.

**Model calls**

- [ ] Input and output rails are on for every request.
- [ ] Per-user rate and token limits are in place.
- [ ] Models and versions are pinned. A change triggers the Chapter 11 tests.

**Retrieval and documents**

- [ ] Every chunk has access and trust labels from its source. Unlabelled means confidential and untrusted.
- [ ] Filters are built on the server.
- [ ] Quarantine is on.
- [ ] The scan fails closed. `DOC_ALLOWED_DOMAINS` is set. Long documents are fully scanned or held for review.
- [ ] Rejected files are reviewed and deleted on a schedule.

**Output**

- [ ] Answers are rendered as text, under a strict CSP. Streamed output is checked before it's shown.

**Operations**

- [ ] Request logs go to your security monitoring, and the alerts above are set up.
- [ ] garak and the scenarios run on every release.
- [ ] Dependencies are pinned, including NeMo Retriever's commit in `requirements-retriever.txt`.

For a review of the whole platform, give your security team the
[reference architecture](architecture/) and its flow table.
