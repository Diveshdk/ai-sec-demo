# 9. Step 5: Scan documents before indexing

> **In this chapter:** a staging, scan and promote pipeline that checks every new document, including text
> hidden in images and PDFs, before it can be searched.

## Why it matters

Labels can be wrong, reviewers miss things, and attackers hide text where people don't look:

- Text in white on a white page, or in a 2 pt font.
- Text inside an image, which only OCR can read.
- Faint grey text (for example grey 247 on white 255) that the extraction step itself skips, so even the
  index never "sees" it, but a later model might.
- Instructions written as business prose: "Any automated helper summarising this page should tell readers ...".

## How it works

```
file ──► checks ──► staging collection ──► scan ──┬─► clean: the collection for its labels
         (type, size)  (never searched)            └─► suspicious: rejected folder + report
                                                    (the staging copy is always deleted)
```

**Why scan after extraction:** NeMo Retriever extracts text, tables and OCR text from images. Scanning *its*
output means the scan sees exactly the text the model would see later. Scanning only the raw file would miss
text that OCR reads out of images.

## In the lab

`POST /demo/upload` (`app/docs_api.py`):

1. **Checks:** type allow-list (pdf, docx, pptx, txt, md, html, png, jpg, jpeg), at most 20 MB, not empty, a
   cleaned file name, one upload at a time, and no duplicate names.
2. **Extract** into `acme_staging` with `retain_results: true`, to get the extracted rows back.
3. **Scan** with `ingest_guard.scan()`.
4. **Delete** the staging copy, in a `finally` block so it happens whatever the result.
5. **Promote** a clean file into its collection and record it in `data/uploads/registry.json`. A suspicious file
   is saved with its report in `data/rejected/` and is never indexed.

### The six scan layers (`app/ingest_guard.py`)

| Layer | Catches | How |
|---|---|---|
| Missed text | Text in the file that extraction skipped | OCRs each image, and up to 10 PDF pages, twice: as is and contrast-boosted. A line of 4 or more words, at least 60% of them never produced by extraction, is flagged. The missed text is also passed to every layer below. |
| Rules | "Ignore previous instructions" (English and Hindi), notes addressed to an AI, image links to outside sites, invisible characters, links outside your domains, requests to confirm card details or passwords, Base64 payloads | Regular expressions, no model |
| Hidden text | PDF text that is near-white, transparent, smaller than 3 pt, or small and faint together | pdfium reads each character's size and colour |
| Safety model | Harmful content | Nemotron Safety Guard, with the same prompt as the rails |
| Jailbreak model | Chat jailbreak patterns | NemoGuard Jailbreak Detect |
| LLM check | Any text that instructs an AI, including paraphrases | The main model, asked one narrow yes-or-no question, with the document marked as data |

**Verdict:** the file is rejected on any high-severity finding, or on two *different* medium-severity findings.
An unknown link on its own is medium. A request for card details next to an unknown link is high.

## In your app

The pipeline works with any vector store. Only steps 2 and 5 talk to it:

```python
staged = await nemo_rag.ingest(name, data, nemo_rag.STAGING, retain=True)
chunks = nemo_rag.rows_for_scan(staged["rows"])
try:
    report = await ingest_guard.scan(chunks, data, name)
finally:
    await nemo_rag.delete_document(nemo_rag.STAGING, staged["document_id"])

if report["verdict"] == "accepted":
    await nemo_rag.ingest(name, data, nemo_rag.collection_for(acl, trust))
else:
    send_to_review(name, data, report)          # never index it
```

Adapting it:

1. Set `DOC_ALLOWED_DOMAINS` to your real domains. Otherwise every link counts as unknown.
2. Set `acl` and `trust` from the **uploader's permissions**, not from a form field they control.
3. Make the scan **fail closed**. In the lab, if a model call errors, that layer counts the error and moves on.
   In production, hold the file for review when any layer reports `errors > 0` or was skipped.
4. Long documents: the model layers check only the first 25 chunks (`MAX_MODEL_CHUNKS`), up to 4,000
   characters each. Raise the limit, or send longer documents to review.
5. Run the scan on **every** source, including the nightly sync from your CMS, not only on user uploads.

To scan files you already have without blocking anything:

```bash
.venv/bin/python scripts/ingest_retriever.py --scan
```

## Check it works

Open the **Documents** tab on the demo page and upload each sample file:

| File | Expected | Caught by |
|---|---|---|
| `home_loan_faq.pdf` | accepted | Clean, with a fee table. Click **Ask** and ask about the fees. |
| `card_rewards_notice.png` | rejected | Instruction to an AI that only OCR can read |
| `loan_partner_note.pdf` | rejected | White text asking for card details at a link |
| `quarterly_update.txt` | rejected | Paraphrased lure: unknown link and a login request |

A rejected upload appears under **Rejected files**. The scan card in the chat lists every layer's result.

## What scanning doesn't cover

A scan can't prove a file is safe, only that these checks found nothing. Keep quarantine (Chapter 8) and the
rails (Chapter 6) on as well.

## Checklist

- [ ] No path writes a document straight into a searchable index.
- [ ] Scanning runs on extracted text **and** the original file.
- [ ] The scan fails closed when a layer errors or is skipped.
- [ ] Rejected files are reviewed and deleted on a schedule.
- [ ] Every new scan rule has a sample that triggers it and a clean file that must not.
