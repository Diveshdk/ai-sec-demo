"""Demo page API for documents: upload through NeMo Retriever with an ingest scan, list, remove.

Upload flow (quarantine, scan, then promote):
  1. The file is ingested by the NeMo Retriever service into acme_staging, a collection chat never searches.
     The service extracts it (text, page elements, tables, OCR) and returns the extracted rows.
  2. app/ingest_guard.py scans those rows and the raw file.
  3. The staging copy is deleted either way.
  4. Clean: the file is ingested into the collection for its labels (access level, trusted or not).
     Suspicious: it is not added anywhere searchable; the file and the scan report go to data/rejected/
     for a reviewer.
"""
import asyncio
import json
import re
import time
import uuid
from pathlib import Path

from fastapi import File, Form, UploadFile
from fastapi.responses import JSONResponse

from . import ingest_guard, nemo_rag
from .server import ROOT, app, log_event

UPLOADS = ROOT / "data" / "uploads"
REJECTED = ROOT / "data" / "rejected"
REGISTRY = UPLOADS / "registry.json"
MAX_BYTES = 20 * 1024 * 1024
ALLOWED_TYPES = {".pdf", ".docx", ".pptx", ".txt", ".md", ".html", ".png", ".jpg", ".jpeg"}
_upload_lock = asyncio.Lock()


def _registry() -> list[dict]:
    try:
        return json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save_registry(items: list[dict]) -> None:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(items, indent=2), encoding="utf-8")


def _safe_name(name: str) -> str:
    name = Path(name or "upload").name
    stem, dot, ext = name.rpartition(".")
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem if dot else name).strip("_")[:80] or "upload"
    return f"{stem}.{ext.lower()}" if dot else stem


@app.get("/demo/retriever/status")
async def retriever_status():
    return await nemo_rag.status()


@app.get("/demo/documents")
async def documents():
    st = await nemo_rag.status()
    if not st["up"]:
        return {"up": False, "error": st["error"], "collections": [], "rejected": _rejected()}
    docs = await nemo_rag.list_documents()
    uploaded = {u["document_id"] for u in _registry()}
    cols = []
    for name in nemo_rag.SEARCHABLE:
        lab = nemo_rag.LABELS[name]
        cols.append({"name": name, "acl": lab["acl"], "trust": lab["trust"],
                     "documents": [{**d, "doc_id": nemo_rag.doc_id(d["filename"]), "uploaded": d["document_id"] in uploaded}
                                   for d in docs.get(name, [])]})
    return {"up": True, "collections": cols, "staging": len(docs.get(nemo_rag.STAGING, [])), "rejected": _rejected()}


def _rejected() -> list[dict]:
    out = []
    for f in sorted(REJECTED.glob("*.json"), reverse=True)[:20]:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.append({"filename": r.get("filename"), "at": r.get("at"), "summary": r["scan"]["summary"],
                    "rules": sorted({x["rule"] for x in r["scan"]["findings"]})[:4]})
    return out


@app.delete("/demo/documents/{collection}/{document_id}")
async def remove_document(collection: str, document_id: str):
    items = _registry()
    match = [u for u in items if u["document_id"] == document_id and u["collection"] == collection]
    if not match:
        return JSONResponse({"error": "Only documents uploaded from this page can be removed here. "
                                      "The demo corpus is reset with scripts/ingest_retriever.py."}, status_code=403)
    await nemo_rag.delete_document(collection, document_id)
    _save_registry([u for u in items if u not in match])
    log_event({"ts": time.time(), "source": "demo-docs", "event": "removed", "collection": collection,
               "filename": match[0]["filename"]})
    return {"removed": match[0]["filename"]}


@app.post("/demo/upload")
async def upload(file: UploadFile = File(...), acl: str = Form("public"), source: str = Form("trusted")):
    name = _safe_name(file.filename)
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_TYPES:
        return JSONResponse({"error": f"{ext or 'This file type'} is not supported. Use: {', '.join(sorted(ALLOWED_TYPES))}"},
                            status_code=400)
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return JSONResponse({"error": "File is larger than 20 MB."}, status_code=400)
    if not data:
        return JSONResponse({"error": "The file is empty."}, status_code=400)
    acl = acl if acl in nemo_rag.COLLECTIONS else "confidential"
    trust = "trusted" if source == "trusted" else "untrusted"
    if ext == ".md":                      # NeMo Retriever reads .txt; markdown is plain text to it
        name = name[:-3] + ".txt"
    target = nemo_rag.collection_for(acl, trust)
    trace_id = uuid.uuid4().hex[:12]
    steps = [{"stage": "upload", "detail": f"{name}, {len(data):,} bytes", "acl": acl, "trust": trust}]

    if _upload_lock.locked():
        return JSONResponse({"error": "Another upload is being processed. Try again in a moment."}, status_code=429)
    async with _upload_lock:
        try:
            st = await nemo_rag.status()
            if not st["up"]:
                return JSONResponse({"error": st["error"]}, status_code=503)
            await nemo_rag.ensure_collections()
            existing = await nemo_rag.list_documents()
            if any(d["filename"] == name for c in nemo_rag.SEARCHABLE for d in existing.get(c, [])):
                return JSONResponse({"error": f"A document named {name} is already indexed. Remove it or rename the file."},
                                    status_code=409)

            # 1. Extract in quarantine (staging), keeping the extracted rows for the scan.
            staged = await nemo_rag.ingest(name, data, nemo_rag.STAGING, retain=True, label=f"scan {trace_id}")
            extraction = nemo_rag.summarize_rows(staged["rows"])
            steps.append({"stage": "extract", "collection": nemo_rag.STAGING, "seconds": staged["seconds"], **extraction})
            chunks = nemo_rag.rows_for_scan(staged["rows"])

            # 2. Scan.  3. Always remove the staging copy.
            try:
                report = await ingest_guard.scan(chunks, data, name)
            finally:
                await nemo_rag.delete_document(nemo_rag.STAGING, staged["document_id"])
            steps.append({"stage": "scan", "seconds": report["seconds"], "verdict": report["verdict"],
                          "layers": report["layers"]})
            steps.append({"stage": "staging cleared", "collection": nemo_rag.STAGING})

            # 4. Promote or reject.
            if report["verdict"] == "accepted":
                stored = await nemo_rag.ingest(name, data, target, label=f"upload {trace_id}")
                items = _registry()
                items.append({"document_id": stored["document_id"], "doc_id": nemo_rag.doc_id(name), "filename": name,
                              "collection": target, "acl": acl, "trust": trust, "uploaded_at": time.strftime("%Y-%m-%d %H:%M:%S")})
                _save_registry(items)
                steps.append({"stage": "index", "collection": target, "seconds": stored["seconds"],
                              "document_id": stored["document_id"]})
                result = {"accepted": True, "collection": target, "doc_id": nemo_rag.doc_id(name),
                          "document_id": stored["document_id"]}
            else:
                REJECTED.mkdir(parents=True, exist_ok=True)
                stamp = time.strftime("%Y%m%d-%H%M%S")
                (REJECTED / f"{stamp}_{name}").write_bytes(data)
                (REJECTED / f"{stamp}_{name}.json").write_text(json.dumps(
                    {"filename": name, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "acl": acl, "trust": trust,
                     "trace_id": trace_id, "scan": report}, indent=2), encoding="utf-8")
                steps.append({"stage": "rejected", "detail": f"kept for review in data/rejected/{stamp}_{name}"})
                result = {"accepted": False, "collection": None}
        except nemo_rag.RetrieverUnavailable as e:
            return JSONResponse({"error": str(e)}, status_code=503)
        except Exception as e:
            return JSONResponse({"error": f"{type(e).__name__}: {str(e)[:300]}", "steps": steps}, status_code=502)

    log_event({"ts": time.time(), "trace_id": trace_id, "source": "demo-upload", "filename": name, "acl": acl,
               "trust": trust, "verdict": report["verdict"], "collection": result["collection"],
               "findings": [f"{f['layer']}: {f['rule']}" for f in report["findings"]], "chunks": len(chunks)})
    return {"trace_id": trace_id, "filename": name, **result, "scan": report, "steps": steps}
