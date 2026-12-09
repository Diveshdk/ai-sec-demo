# 3. Defence in depth

> **In this chapter:** the two paths through an assistant (answering a question and adding a document), where
> each control sits on them, and why removing any one of them reopens an attack.

## Path 1: answering a question

```
 browser
   │  question (session cookie)
   ▼
 your backend ─────────────── Step 1: signs the user in, sets the role, holds the API key
   │  question + role
   ▼
 input rail ───────────────── Step 2: safety model checks the question
   │
   ▼
 retrieval ────────────────── Step 3: search only collections the role may read
   │                          Step 4: skip the untrusted collection
   ▼
 main model ───────────────── answers from the question and the retrieved chunks
   │
   ▼
 output rail ──────────────── Step 2: safety model checks the answer
   │
   ▼
 browser ──────────────────── Step 6: show the answer as plain text, under a strict CSP
```

## Path 2: adding a document

```
 upload or source system
   │  file + labels (access level, trusted or not)
   ▼
 staging collection ───────── never searched by chat
   │  extract: text, tables, OCR
   ▼
 scan ─────────────────────── Step 5: six layers (missed text, rules, hidden text, safety model,
   │                                   jailbreak model, LLM check)
   ├── clean ──► the collection for its labels
   └── suspicious ──► rejected folder, kept for a reviewer, never indexed
```

## Why every layer is needed

Each row shows what happens when one control is removed and all the others stay on:

| Remove... | ...and this gets through |
|---|---|
| Backend identity (Step 1) | A user sends `x-user-role: confidential` and reads everything. Access control is still "on". |
| Rails (Step 2) | Phishing texts, fraud how-tos and jailbreaks. Retrieval controls don't look at the question. |
| Access control (Step 3) | Confidential records reach public users. The safety model doesn't know who may read what. |
| Quarantine (Step 4) | A vendor note that passed the scan but carries a well-disguised instruction. |
| Ingest scanning (Step 5) | Poisoned uploads become "trusted" the moment someone labels them so. |
| Safe rendering (Step 6) | Any instruction that slips through can send data out with an image tag. |

In the lab's tests, no single detection model caught everything:

- The jailbreak model flagged none of the poisoned documents. It is trained on chat jailbreaks, not on
  instructions inside documents.
- The safety model caught the PDF footnote but missed the politely worded vendor note.
- The LLM check missed a paraphrased lure that simple link and credential rules caught.

This is why the controls overlap.

## Trust boundaries

A *trust boundary* is a point where data passes from a party you trust less to one you trust more. Each
boundary needs a check:

| Boundary | Check |
|---|---|
| Browser → your backend | Authentication, input size limits, rate limits |
| Your backend → assistant | Service credential, role set by the server |
| Outside documents → knowledge base | Staging, scan, labels, quarantine |
| Model → browser | Output rail, plain-text rendering, CSP |
| Assistant → hosted models | API key from a secrets store, TLS |

For a full enterprise platform, with agents, tools, model serving and an isolated evaluation zone, see the
editable [reference architecture](architecture/). It has 30 numbered data flows and is ready for a
threat-modelling review.
