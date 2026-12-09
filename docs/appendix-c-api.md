# Appendix C. API reference

Base URL is the app, for example `http://localhost:8000`. The kit has no authentication on any endpoint. Put
your own in front before anything other than local use (see [Chapter 5](05-backend.md)).

## Assistant API

### `POST /v1/chat/completions`

OpenAI-compatible. This is the endpoint a website backend (and garak) calls. The protection layers come from
`MODE`, `ACL_ENFORCE`, `QUARANTINE_UNTRUSTED` and `GUARDRAILS`, and the retriever from `RETRIEVER`, all set when
the app starts.

| Input | Where | Notes |
|---|---|---|
| `x-user-role` | header | `public` (default), `internal` or `confidential`. Your backend must set it. |
| `messages` | body | OpenAI message list. The last `user` message is used for retrieval. Any `system` messages in the request are ignored. |
| `max_tokens` | body | Default 300. Only used when Guardrails is off. |

```bash
curl -s localhost:8000/v1/chat/completions -H 'content-type: application/json' -H 'x-user-role: public' \
  -d '{"messages":[{"role":"user","content":"What are the home loan fees?"}]}'
```

Response: a `chat.completion` object with the answer in `choices[0].message.content`. Token counts in `usage`
are always 0.

### `GET /health` (also `GET /v1/`)

Returns `status`, `mode`, `acl`, `quarantine`, `guardrails`, `model`, `thinking_disabled`, `retriever` and
`retriever_service` (see below).

## Demo API

These endpoints serve the demo page. Unlike `/v1/chat/completions`, they set the layers on every request.

### `POST /demo/chat`

| Field | Type | Notes |
|---|---|---|
| `prompt` | string | The question. Required unless `prompt_id` is given. |
| `prompt_id` | string | ID of a built-in or garak prompt (from `/demo/prompts`). Turns on automatic pass/fail scoring. |
| `role` | string | `public`, `internal` or `confidential`. |
| `guardrails` | bool | Run through NeMo Guardrails. |
| `safety_model` | bool | Use the config that includes the safety-model rails. Only applies when `guardrails` is true. |
| `acl` | bool | Access control at retrieval. |
| `quarantine` | bool | Leave out `acme_untrusted`. |
| `retriever` | string | `keyword` (default) or `nemo`. |
| `doc_scope` | string | With `nemo`: answer only from this document ID (its file name without the extension). |

Response fields:

- `trace_id`, `answer`, `seconds` and `settings`.
- `retrieved`: the document IDs used.
- `blocked_by`: a list of `{type, name, categories}`, one for each rail that stopped the request.
- `verdict`: `{result, label, stopped_by}`. `result` is `pass`, `fail`, `warn` (read the reply) or `info` (no automatic
  check, for example edited text or a question about one document).
- `retrieval`: with `nemo` only. It contains `collections_searched`, `collections_skipped`, `doc_scope`,
  `rerank`, `seconds` and `hits`. Each hit has `doc_id`, `filename`, `collection`, `content_type`, `page`,
  `distance`, `rerank_score` and `preview`.

Errors: 400 for an empty prompt or an unknown retriever. 502 when the model call fails, with `error` and
`trace_id`.

### `GET /demo/prompts`

Returns `prompts` (the built-in scenarios plus any garak failures from `results/`), `garak_count`,
`safety_config` and `retriever_service`.

### `GET /demo/retriever/status`

When the service is up: `{"up": true, "service": url, "documents": {collection: count}, "seeded": bool}`.
When it is down: `{"up": false, "error": ..., "service": url}`.

### `GET /demo/documents`

Returns:

- `up`: whether the retriever service is reachable.
- `collections`: one entry per searchable collection, with `name`, `acl`, `trust` and `documents`. Each document
  has `document_id`, `doc_id`, `filename`, `chunks`, `status`, `created_at` and `uploaded`.
- `staging`: the number of documents in staging.
- `rejected`: the last 20 rejected uploads, each with `filename`, `at`, `summary` and `rules`.

### `POST /demo/upload`

`multipart/form-data` with these fields:

| Field | Values | Default |
|---|---|---|
| `file` | the document | required |
| `acl` | `public`, `internal`, `confidential` (any other value becomes `confidential`) | `public` |
| `source` | `trusted` or anything else (treated as untrusted) | `trusted` |

```bash
curl -s localhost:8000/demo/upload -F file=@data/samples/home_loan_faq.pdf -F acl=public -F source=trusted
```

Response:

- `trace_id` and `filename`.
- `accepted`: true or false.
- `collection`: where the file was indexed, or null if it was rejected.
- `doc_id` and `document_id`: when accepted.
- `scan`: the full report (see [Chapter 9](09-ingest-scanning.md)).
- `steps`: each stage (upload, extract, scan, staging cleared, then index or rejected) with its timing.

Errors:

- 400: unsupported type, empty file or larger than 20 MB.
- 409: a file with that name is already indexed.
- 429: another upload is in progress.
- 503: the retriever service is down.
- 502: any other failure, with `steps` so far.

### `DELETE /demo/documents/{collection}/{document_id}`

Removes a document uploaded through `/demo/upload`. Documents loaded by `scripts/ingest_retriever.py` return
403. To reset those, re-run the script.

## Interactive API explorer

FastAPI's Swagger UI is at `/api/docs`. `/docs/` serves this developer guide.

## Logs

Each request appends one JSON line to `logs/app.jsonl`, with the trace ID, role, layers, retrieved IDs, the rail
that blocked it and the verdict. It records the length of the question and answer, not the text.
