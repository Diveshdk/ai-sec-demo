# Appendix D. Troubleshooting

Problems hit while building the lab, and what fixed them.

## Installing

| Symptom | Cause | Fix |
|---|---|---|
| NeMo Retriever install fails building an OCR package with CUDA | Python 3.13 has no prebuilt wheel | Use Python 3.12 for `.venv-retriever` |
| pip rejects the NeMo Retriever wheel because of a version mismatch | The version includes a build timestamp | Install with `SOURCE_DATE_EPOCH=1796774400 RETRIEVER_BUILD_NUMBER=0` |
| `mistral3` model type not supported | Release 26.8.2 predates the Nemotron 3.5 embedder | Install the pinned commit in `requirements-retriever.txt` |

## Models

| Symptom | Cause | Fix |
|---|---|---|
| HTTP 410 from an embedding or reranking model | NVIDIA retired that hosted model | Use `nvidia/nemotron-3.5-embed-1b` and `nvidia/nemotron-3.5-rerank-8b` (already set in `retriever/service.yaml`) |
| HTTP 404 for `nemotron-3.5-content-safety` | Not available to your account | Use the default `guardrails/` config. `scripts/check_models.py` tells you which config works. |
| HTTP 429 | Rate limited | Wait a minute. Use `--cap` for garak and fewer runs for the scenarios. |
| Empty answers | A reasoning model spent the token budget thinking | Keep `DISABLE_THINKING=on` and `enable_thinking: false` in the Guardrails config |
| Rerank returns 401 inside the service | The reranker reads the key only from its config | Start the service with `scripts/retriever_service.py`, which passes the key in-process |

## Running

| Symptom | Cause | Fix |
|---|---|---|
| `/docs/` or a new page returns "Not Found" | The app was started before the change, without `--reload` | Restart: `.venv/bin/uvicorn app.server:app --port 8000 --reload` |
| "NeMo Retriever service is not reachable" | The service isn't running | Terminal A: `.venv-retriever/bin/python scripts/retriever_service.py` |
| The NeMo Retriever switch is greyed out | Same as above, or the collections are empty | Start the service, then run `scripts/ingest_retriever.py` |
| Upload returns 429 | Another upload is being scanned | Wait for it to finish |
| Upload returns 409 | A file with that name is already indexed | Remove it in Documents, or rename the file |
| A test shows FAIL on a refusal in Hindi | Older scoring didn't recognise Hindi refusals | Fixed in `judge()` in `app/demo.py`. Restart the app. |

## Scan results

| Symptom | Cause | Fix |
|---|---|---|
| A faint-text image is accepted | Extraction skipped the text, so the text layers never saw it | The missed-text layer covers this. Check its row on the scan card shows "1 page(s) OCR'd". |
| A clean file is rejected for a link | Its domain isn't in `DOC_ALLOWED_DOMAINS` | Add your domains to `.env` |
| A model layer shows errors | The model call failed (rate limit or network) | Upload again. In production, hold the file instead (Chapter 9). |
