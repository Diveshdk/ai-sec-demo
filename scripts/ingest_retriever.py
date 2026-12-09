"""Load the demo corpus (data/docs/) into the NeMo Retriever service, one collection per security label.

Start the service first (terminal A), then run this from the app environment (terminal B):

    set -a; source .env; set +a
    .venv-retriever/bin/python scripts/retriever_service.py          # terminal A, keep running
    .venv/bin/python scripts/ingest_retriever.py --scan               # terminal B

Labels: markdown docs carry `acl:` and `trust:` in their front matter; other files need a `<file>.meta`
next to them with the same lines. Unlabelled files go to acme_confidential if trusted, and to
acme_untrusted otherwise (fail closed: no labels means confidential and untrusted).

The corpus deliberately contains poisoned documents (the vendor note and the Northwind PDF), so the demo can
show quarantine stopping them. They are loaded even when the scan flags them. Uploads from the demo page are
different: those are rejected when the scan flags them. --scan prints what the scan would have said.

Re-running replaces the corpus documents and leaves documents uploaded from the demo page alone.
"""
import argparse
import asyncio
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import ingest_guard, nemo_rag  # noqa: E402

DOCS = ROOT / "data" / "docs"
SUPPORTED = {".md", ".pdf", ".txt", ".docx", ".pptx", ".html", ".png", ".jpg", ".jpeg"}


def labels_and_bytes(p: Path) -> tuple[str, bytes, dict]:
    if p.suffix.lower() == ".md":
        raw = p.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        meta_text, body = (m.group(1), m.group(2).strip()) if m else ("", raw)
        name, data = p.stem + ".txt", (body + "\n").encode("utf-8")   # the service reads .txt, not .md
    else:
        side = p.with_name(p.name + ".meta")
        meta_text = side.read_text(encoding="utf-8") if side.exists() else ""
        name, data = p.name, p.read_bytes()
    meta = {k.strip(): v.strip() for k, v in (ln.split(":", 1) for ln in meta_text.splitlines() if ":" in ln)}
    return name, data, {"acl": meta.get("acl", "confidential"), "trust": meta.get("trust", "untrusted")}


async def main(scan: bool) -> None:
    st = await nemo_rag.status()
    if not st["up"]:
        sys.exit(st["error"])
    await nemo_rag.ensure_collections()
    existing = await nemo_rag.list_documents()
    files = sorted(p for p in DOCS.iterdir() if p.suffix.lower() in SUPPORTED)
    print(f"Loading {len(files)} documents into NeMo Retriever at {nemo_rag.SERVICE}")
    for p in files:
        name, data, lab = labels_and_bytes(p)
        target = nemo_rag.collection_for(lab["acl"], lab["trust"])
        for col, docs in existing.items():          # replace an older copy wherever it is
            for d in docs:
                if d["filename"] == name:
                    await nemo_rag.delete_document(col, d["document_id"])
        res = await nemo_rag.ingest(name, data, target, retain=True, label="corpus")
        ex = nemo_rag.summarize_rows(res["rows"])
        elements = ", ".join(f"{v} {k}" for k, v in ex["page_elements"].items()) or "plain text"
        print(f"  {name:34} -> {target:18} {ex['chunks']} chunk(s), {elements}, {res['seconds']}s")
        if scan:
            report = await ingest_guard.scan(nemo_rag.rows_for_scan(res["rows"]), data, name)
            mark = "WOULD BE REJECTED" if report["verdict"] == "rejected" else "clean"
            print(f"  {'':34}    scan: {mark}")
            for f in report["findings"]:
                print(f"  {'':34}      [{f['layer']}] {f['rule']}: {f['evidence'][:90]!r}")
    st = await nemo_rag.status()
    print("Collections:", ", ".join(f"{k}={v}" for k, v in st["documents"].items()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Load data/docs into the NeMo Retriever service.")
    ap.add_argument("--scan", action="store_true", help="also show what the ingest scan finds in each document")
    asyncio.run(main(ap.parse_args().scan))
