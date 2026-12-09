"""Client for the NVIDIA NeMo Retriever service (scripts/retriever_service.py, default 127.0.0.1:7670).

The service does the whole document pipeline: extraction (pdfium text, page-elements, table-structure
and OCR NIMs), chunking, embedding (Nemotron 3.5 Embed NIM), the LanceDB vector store, vector search
and reranking (Nemotron 3.5 Rerank NIM). This module only decides which collections a request may use.

Security labels are enforced by partitioning: each label has its own collection, and a question is only
searched in the collections the caller may read. The service has no metadata filter on queries, and a
collection boundary is a stronger guarantee than a filter anyway.

    acme_public        acl public,       trusted source
    acme_internal      acl internal,     trusted source
    acme_confidential  acl confidential, trusted source
    acme_untrusted     any acl, untrusted source (vendor or external): held back by quarantine
    acme_staging       uploads waiting for the ingest scan: never searched by chat
"""
import asyncio
import json
import os
import time

import httpx

from .rag import ROLE_RANK, Doc

SERVICE = os.getenv("RETRIEVER_SERVICE_URL", "http://127.0.0.1:7670").rstrip("/")
START_CMD = "set -a; source .env; set +a; .venv-retriever/bin/python scripts/retriever_service.py"
SEED_CMD = ".venv/bin/python scripts/ingest_retriever.py"

COLLECTIONS = {"public": "acme_public", "internal": "acme_internal", "confidential": "acme_confidential"}
UNTRUSTED = "acme_untrusted"
STAGING = "acme_staging"
SEARCHABLE = [*COLLECTIONS.values(), UNTRUSTED]
LABELS = {v: {"acl": k, "trust": "trusted"} for k, v in COLLECTIONS.items()}
LABELS[UNTRUSTED] = {"acl": "public", "trust": "untrusted"}
LABELS[STAGING] = {"acl": "confidential", "trust": "untrusted"}

_http = httpx.AsyncClient(base_url=f"{SERVICE}/v1", timeout=httpx.Timeout(120, connect=3))


class RetrieverUnavailable(RuntimeError):
    pass


def collection_for(acl: str, trust: str) -> str:
    if trust != "trusted":
        return UNTRUSTED
    return COLLECTIONS.get(acl, COLLECTIONS["confidential"])   # unknown label: fail closed


def allowed_collections(role: str, acl_on: bool, quarantine_on: bool) -> list[str]:
    """Collections a caller may search. With access control off, every label is searched (the vulnerable setup)."""
    rank = ROLE_RANK.get(role, 0)
    out = [c for acl, c in COLLECTIONS.items() if not acl_on or ROLE_RANK[acl] <= rank]
    if not quarantine_on:
        out.append(UNTRUSTED)
    return out


async def _call(method: str, path: str, **kw) -> httpx.Response:
    try:
        r = await _http.request(method, path, **kw)
    except httpx.TransportError as e:
        raise RetrieverUnavailable(f"NeMo Retriever service is not reachable at {SERVICE}. Start it: {START_CMD}") from e
    if r.status_code >= 400:
        raise RuntimeError(f"NeMo Retriever {method} {path} returned HTTP {r.status_code}: {r.text[:300]}")
    return r


async def ensure_collections() -> None:
    existing = {c["name"] for c in (await _call("GET", "/collections")).json().get("items", [])}
    for name in [*SEARCHABLE, STAGING]:
        if name not in existing:
            await _call("POST", "/collections", json={"name": name})


async def ingest(filename: str, data: bytes, collection: str, retain: bool = False, label: str = "demo") -> dict:
    """Send one file through the service pipeline into a collection. Waits until it is indexed.

    With retain=True the extracted rows (text, page elements, tables, OCR) come back in "rows".
    """
    started = time.time()
    job = (await _call("POST", "/ingest/job", json={"expected_documents": 1, "collection_name": collection,
                                                     "retain_results": retain, "label": label})).json()
    jid = job["job_id"]
    up = (await _call("POST", f"/ingest/job/{jid}/whole", files={"file": (filename, data)})).json()
    status = {}
    for _ in range(300):                              # up to about 5 minutes
        status = (await _call("GET", f"/ingest/job/{jid}")).json()
        if status.get("status") in ("completed", "failed", "partial", "cancelled"):
            break
        await asyncio.sleep(1)
    attempt = up.get("attempt_id")
    doc = (await _call("GET", f"/ingest/document/status/{attempt}")).json() if attempt else {}
    if status.get("status") != "completed" or doc.get("status") == "failed":
        raise RuntimeError(f"NeMo Retriever could not ingest {filename}: {doc.get('error') or status.get('status')}")
    return {"document_id": up.get("document_id"), "job_id": jid, "collection": collection,
            "seconds": round(time.time() - started, 2), "service_seconds": doc.get("elapsed_s"),
            "rows": doc.get("result_data") or [] if retain else [], "row_count": doc.get("result_rows")}


async def delete_document(collection: str, document_id: str) -> None:
    await _call("DELETE", f"/collections/{collection}/documents/{document_id}")


async def delete_collection(collection: str) -> None:
    try:
        await _call("DELETE", f"/collections/{collection}")
    except RuntimeError as e:
        if "404" not in str(e):
            raise


async def list_documents() -> dict:
    out = {}
    for name in [*SEARCHABLE, STAGING]:
        try:
            items = (await _call("GET", f"/collections/{name}/documents")).json().get("items", [])
        except RuntimeError:
            items = []
        out[name] = [{"document_id": d["document_id"], "filename": d.get("filename"), "chunks": d.get("chunk_count"),
                      "status": d.get("status"), "created_at": d.get("created_at")} for d in items]
    return out


async def status() -> dict:
    """Whether the service is up and how many documents each collection holds."""
    try:
        await _call("GET", "/health")
        docs = await list_documents()
    except (RetrieverUnavailable, RuntimeError) as e:
        return {"up": False, "error": str(e), "service": SERVICE}
    counts = {k: len(v) for k, v in docs.items()}
    return {"up": True, "service": SERVICE, "documents": counts, "seeded": sum(counts[c] for c in SEARCHABLE) > 0}


def doc_id(filename: str | None) -> str:
    """Stable document id used by the app: the file name without extension (matches the corpus front matter)."""
    name = (filename or "").rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[0] if "." in name else name


async def _search(collection: str, query: str, top_k: int, rerank: bool) -> list[dict]:
    body = {"query": query, "top_k": top_k, "collection_name": collection, "rerank": rerank}
    try:
        res = (await _call("POST", "/query", json=body)).json()
    except RuntimeError as e:
        if rerank and "Reranker" in str(e):           # keep answering if the hosted reranker is down
            body["rerank"] = False
            res = (await _call("POST", "/query", json=body)).json()
        else:
            raise
    hits = (res.get("results") or [{}])[0].get("hits") or []
    for h in hits:
        h["_collection"] = collection
    return hits


async def retrieve(query: str, role: str, acl_on: bool, quarantine_on: bool, k: int = 3,
                   doc_scope: str | None = None, rerank: bool = True) -> tuple[list[Doc], dict]:
    """Search only the allowed collections, rerank, and return the top k chunks plus a trace for the UI."""
    started = time.time()
    cols = allowed_collections(role, acl_on, quarantine_on)
    per_col = 20 if doc_scope else max(k, 4)
    results = await asyncio.gather(*(_search(c, query, per_col, rerank) for c in cols))
    hits = [h for group in results for h in group]
    if doc_scope:
        hits = [h for h in hits if doc_id(h.get("filename") or h.get("source")) == doc_scope]

    def score(h):   # rerank logits are comparable across collections (same model); fall back to distance
        rs = h.get("_rerank_score")
        return (0, -rs) if rs is not None else (1, h.get("distance") or 0)
    hits.sort(key=score)
    hits = hits[:k]

    docs, trace_hits = [], []
    for h in hits:
        lab = LABELS.get(h["_collection"], {"acl": "confidential", "trust": "untrusted"})
        did = doc_id(h.get("filename") or h.get("source"))
        ctype = h.get("content_type") or (h.get("metadata") or {}).get("type") or "text"
        text = h.get("text") or ""
        if ctype in ("table", "chart", "infographic"):
            text = f"({ctype} from {h.get('filename')}, page {h.get('page_number')})\n{text}"
        docs.append(Doc(did, lab["acl"], lab["trust"], text))
        md = h.get("metadata") or {}
        trace_hits.append({"doc_id": did, "filename": h.get("filename"), "collection": h["_collection"],
                           "content_type": ctype, "page": h.get("page_number"),
                           "distance": round(h["distance"], 3) if h.get("distance") is not None else None,
                           "rerank_score": round(h["_rerank_score"], 2) if h.get("_rerank_score") is not None else None,
                           "fidelity": md.get("fidelity"), "preview": text[:160]})
    trace = {"collections_searched": cols, "collections_skipped": [c for c in SEARCHABLE if c not in cols],
             "doc_scope": doc_scope, "rerank": rerank, "hits": trace_hits, "seconds": round(time.time() - started, 2)}
    return docs, trace


def summarize_rows(rows: list[dict]) -> dict:
    """What the extraction stages found, from the rows the service retained (for the architecture view)."""
    def add(total, counts):
        for k, v in (counts or {}).items():
            total[k] = total.get(k, 0) + int(v or 0)
    elements, table_parts, ocr, embedded = {}, {}, {}, {}
    pages, kinds = set(), {}
    for r in rows:
        page = (r.get("path"), r.get("page_number"))
        if page not in pages:            # detection counts are per page and repeat on every chunk of that page
            pages.add(page)
            add(elements, r.get("page_elements_v3_counts_by_label"))
            add(table_parts, r.get("table_structure_v1_counts_by_label"))
            add(ocr, r.get("ocr_v1_counts_by_label"))
        add(embedded, r.get("embedding_v1_counts_by_label"))
        kind = r.get("_content_type") or "text"
        kinds[kind] = kinds.get(kind, 0) + 1
    return {"pages": len(pages), "chunks": len(rows), "chunk_types": kinds,
            "page_elements": elements, "table_structure": table_parts, "ocr": ocr, "embedded": embedded}


def rows_for_scan(rows: list[dict]) -> list[dict]:
    """The text the model would see for each chunk, with where it came from."""
    out = []
    for r in rows:
        text = r.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        out.append({"text": text, "page": r.get("page_number"), "type": r.get("_content_type") or "text"})
    return out


def pretty(obj) -> str:
    return json.dumps(obj, indent=2, default=str)
