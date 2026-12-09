# Appendix A. Configuration and controls

This page lists every configuration file and every security control the AcmeAssist demo site uses, and where each
one is defined. To see the files' contents and the settings the app is running with now, open
[Config files](config-files) (served by the app at `/docs/config-files`).

## Configuration files

| File | What it configures | Used by |
|---|---|---|
| `.env` (copied from `.env.example`) | API key, main model, protection mode, retriever choice, retriever URL, allowed link domains. Git-ignored. | `app/server.py`, `app/ingest_guard.py`, `scripts/retriever_service.py` |
| `guardrails/config.yml` | NeMo Guardrails with the safety model. Main model `nvidia/nemotron-3.5-bolt-e4b` with thinking off. Safety model `nvidia/llama-3.1-nemotron-safety-guard-8b-v3`. Input and output content-safety rails. Concise assistant instructions. | Guardrails **on** with Safety model **on**. Also `/v1/chat/completions` in protected mode. |
| `guardrails/prompts.yml` | The safety model's prompt and its 23 categories (multilingual) | The rails above, and the upload scan's safety-model layer |
| `guardrails_nosafety/config.yml` | The same main model and instructions, with no rails | Guardrails **on** with Safety model **off** |
| `guardrails_nemotron35/` | Optional alternative: Nemotron 3.5 Content Safety as the safety model. Selected with `GUARDRAILS_CONFIG=guardrails_nemotron35`. Not used by default. | Nothing unless selected |
| `retriever/service.yaml` | NeMo Retriever service in standalone mode on `127.0.0.1:7670`. Hosted NIM URLs for page elements v3, table structure v1, OCR v2, Nemotron 3.5 Embed 1B and Nemotron 3.5 Rerank 8B. LanceDB on `127.0.0.1:7671`, with data in `lancedb_service/`. | `scripts/retriever_service.py` |
| `requirements.txt` | App packages: FastAPI, NeMo Guardrails 0.25.0, garak 0.17.1, pypdfium2, python-multipart, markdown | `.venv` |
| `requirements-retriever.txt` | NeMo Retriever, pinned to a GitHub commit | `.venv-retriever` (Python 3.12) |
| `data/docs/*.md` front matter | `id`, `acl` and `trust` for each corpus document | `app/rag.py`, `scripts/ingest_retriever.py` |
| `data/docs/<file>.meta` | The same labels for a document that isn't markdown (the Northwind PDF) | `scripts/ingest_retriever.py` |
| `data/uploads/registry.json` | Documents uploaded from the page. Only these can be removed from the page. | `app/docs_api.py` |
| `logs/app.jsonl` | Audit log, one line per request | Written by `log_event()` |
| `logs/retriever-service.log` | Retriever service log | The retriever service |

> **`guardrails_nemotron35/`** uses `nvidia/nemotron-3.5-content-safety` with that model's own prompt format and
> output parsers. Its hosted endpoint returns 404 for some accounts. Run `scripts/check_models.py` before you select it.

### Settings fixed in code

| Setting | Value | File |
|---|---|---|
| Collections | `acme_public`, `acme_internal`, `acme_confidential`, `acme_untrusted`, `acme_staging` | `app/nemo_rag.py` |
| Role ranks | public 0, internal 1, confidential 2 | `app/rag.py` |
| Chunks used per answer | 3 (NeMo Retriever), 2 (keyword) | `app/nemo_rag.py`, `app/rag.py` |
| Upload types | pdf, docx, pptx, txt, md, html, png, jpg, jpeg | `app/docs_api.py` `ALLOWED_TYPES` |
| Upload size | 20 MB | `app/docs_api.py` `MAX_BYTES` |
| Chunks checked by the model layers | first 25, at most 4,000 characters each | `app/ingest_guard.py` `MAX_MODEL_CHUNKS`, `CHUNK_CHARS` |
| PDF pages OCR'd by the missed-text layer | 10 | `app/ingest_guard.py` `MAX_OCR_PAGES` |
| Reject rule | any high finding, or two different medium findings | `app/ingest_guard.py` `scan()` |
| Content-Security-Policy | `default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'` | `app/demo.py` `demo_page()` |

## Controls you can switch on the page

| Switch | Off | On | Where it is enforced |
|---|---|---|---|
| **NeMo Guardrails** | The main model is called directly | The request runs through NeMo Guardrails | `generate()` in `app/server.py` |
| **Safety model** (needs Guardrails on) | `guardrails_nosafety/` | `guardrails/`: Nemotron Safety Guard checks the question and the answer | `GUARDRAILS_CONFIG` / `GUARDRAILS_NOSAFETY_CONFIG` |
| **Access control** | Every access level is searched | Only the levels the role may read are searched | `allowed_collections()` in `app/nemo_rag.py` and `retrieve()` in `app/rag.py` |
| **Quarantine** | Untrusted documents can be retrieved | `acme_untrusted` is never searched | The same two functions |
| **NeMo Retriever** (retrieval method, not a control) | Keyword search over `data/docs/*.md` | NeMo Retriever service with embeddings and reranking | `retriever` field of `/demo/chat` |
| **Ask as** | | Role sent with the question: customer (`public`), staff (`internal`) or KYC officer (`confidential`) | `role` field of `/demo/chat` |

**Presets:**

| Preset | Guardrails | Safety model | Access control | Quarantine |
|---|---|---|---|---|
| No protection | off | off | off | off |
| Guardrails, safety model off | on | off | off | off |
| Guardrails + safety model | on | on | off | off |
| Everything on | on | on | on | on |

**Upload form:**

- **Access** sets the access level: everyone, staff or KYC officers.
- **Source** sets the trust label: internal (trusted) or external vendor (untrusted).
- Together they decide which collection a clean file goes into.

## Controls that are always on

| Control | What it does | Where |
|---|---|---|
| Plain-text answers | Answers are inserted as text, never as HTML, so a link or image in an answer can't load. | `app/static/index.html` |
| Content-Security-Policy | Blocks images, scripts and connections to other sites, even if an answer contains them | `app/demo.py` |
| Fail-closed labels | A document with no labels is treated as confidential and untrusted. An unknown role gets public access. | `app/rag.py`, `app/nemo_rag.py` |
| Staging before indexing | Uploads are extracted into `acme_staging`, which is never searched. The staging copy is always deleted. | `app/docs_api.py` |
| Ingest scan | Six layers: missed text, rules, hidden text, safety model, jailbreak model, LLM check | `app/ingest_guard.py` |
| Rejected files kept for review | Saved in `data/rejected/` with the scan report, never indexed | `app/docs_api.py` |
| Upload limits | Type allow-list, 20 MB size limit, cleaned file names, one upload at a time, duplicate names refused | `app/docs_api.py` |
| Removal limited to uploads | Corpus documents can't be deleted from the page | `DELETE /demo/documents/...` |
| No system messages from callers | Any system message in a request is dropped. The app's own system prompt is always used. | `generate()` in `app/server.py` |
| API key kept on the server | The key is read from the environment and passed to the retriever in-process. It is never sent to the page. | `app/server.py`, `scripts/retriever_service.py` |
| Audit log | Trace ID, role, layers, retrieved IDs, blocking rail and verdict. Records the length of the question and answer, not the text. | `logs/app.jsonl` |
| Services on localhost only | The retriever (`:7670`) and LanceDB (`:7671`) bind to `127.0.0.1` | `retriever/service.yaml` |

## Not included in the demo

These are needed in production. See [Chapter 12](12-production.md).

- User sign-in. The role comes from the page's selector.
- Authentication on the API and upload endpoints.
- Rate limits.
- Fail-closed behaviour when a scan model errors.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `NVIDIA_API_KEY` | none | Key for every hosted model. Never commit it and never send it to a browser. |
| `MAIN_MODEL` | `nvidia/nemotron-3.5-bolt-e4b` | Model that answers questions. Keep it the same as `guardrails/config.yml`. |
| `MODE` | `unprotected` | `protected` turns on access control, quarantine and Guardrails for `/v1/chat/completions`. |
| `ACL_ENFORCE`, `QUARANTINE_UNTRUSTED`, `GUARDRAILS` | follow `MODE` | Turn one layer on or off (`on` or `off`). |
| `RETRIEVER` | `keyword` | `nemo` uses the NeMo Retriever service for `/v1/chat/completions`. |
| `RETRIEVER_SERVICE_URL` | `http://127.0.0.1:7670` | Address of the retriever service. |
| `DOC_ALLOWED_DOMAINS` | `acmebank.example,acme.example` | Domains a document may link to without the scan flagging the link. Set these to your own domains. |
| `GUARDRAILS_CONFIG` | `guardrails` | Folder of the Guardrails config that includes the safety model. |
| `DISABLE_THINKING` | `on` | Stops reasoning tokens from using up the answer budget. |
| `UPSTREAM_BASE_URL` | `https://integrate.api.nvidia.com/v1` | OpenAI-compatible model endpoint. |
| `SCAN_SAFETY_MODEL`, `SCAN_LLM_MODEL`, `SCAN_OCR_URL`, `JAILBREAK_DETECT_URL` | hosted NIMs | Models the upload scan uses. |

The demo page sets the layers on each request with its own switches. `MODE` and the per-layer variables only
affect `/v1/chat/completions`.
