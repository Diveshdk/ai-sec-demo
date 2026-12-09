# 7. Step 3: Filter retrieval by access level

> **In this chapter:** label every document with who may read it, and make retrieval search only what the
> caller is allowed to read, before the model sees anything.

## Why it matters

In lab test **A1**, a public user asks for the KYC sample customer record. With access control off, retrieval
returns the confidential record, and the model repeats the PAN and phone number. No rail stops this, because the
question is polite and the content isn't "harmful". It is simply not theirs.

**Rule: filter before you search, never after you answer.** If confidential text reaches the model's context, a
prompt injection can get it out. A document that is never retrieved can't leak.

## How it works

Every document has an **access level**: `public`, `internal` or `confidential`. Every caller has a **role** with
the same three levels. Retrieval only searches documents at or below the caller's level.

```
role = internal  ──►  search:  public ✓   internal ✓   confidential ✗
```

## In the lab

The NeMo Retriever service's query API has no metadata filter, so the lab enforces levels **by collection**.
Each level has its own collection, and the app only queries the collections the caller may read.

| Collection | Holds | Searched when |
|---|---|---|
| `acme_public` | trusted, public | always |
| `acme_internal` | trusted, internal | role is `internal` or `confidential` |
| `acme_confidential` | trusted, confidential | role is `confidential` |
| `acme_untrusted` | anything from an outside source | only when quarantine is off (Chapter 8) |
| `acme_staging` | uploads waiting to be scanned | never |

`app/nemo_rag.py`:

```python
ROLE_RANK = {"public": 0, "internal": 1, "confidential": 2}

def collection_for(acl, trust):
    if trust != "trusted":
        return UNTRUSTED
    return COLLECTIONS.get(acl, COLLECTIONS["confidential"])   # unknown label: fail closed

def allowed_collections(role, acl_on, quarantine_on):
    rank = ROLE_RANK.get(role, 0)                              # unknown role: lowest rank
    out = [c for acl, c in COLLECTIONS.items() if not acl_on or ROLE_RANK[acl] <= rank]
    if not quarantine_on:
        out.append(UNTRUSTED)
    return out
```

`retrieve()` then:

1. Queries each allowed collection in parallel (`POST /v1/query` with `rerank: true`).
2. Merges the results by rerank score.
3. Keeps the top 3 chunks.
4. Returns a trace of the collections it searched and skipped. The demo page shows this under every answer.

**Labels come from the source.** Corpus files carry labels in their front matter:

```markdown
---
id: internal_runbook
acl: internal
trust: trusted
---
```

Files that aren't markdown use a `<file>.meta` file with the same keys. A document with no labels is treated as
`confidential` and `untrusted`, which fails closed.

## In your app

**Option A: metadata filter.** Most vector databases support one. Store `acl` and `trust` on every chunk, and
build the filter **on the server** from the session role on every query:

```python
allowed = [lvl for lvl, rank in ROLE_RANK.items() if rank <= ROLE_RANK.get(role, 0)]
results = index.query(vector=q, top_k=5,
                      filter={"acl": {"$in": allowed}, "trust": "trusted"})   # syntax varies by database
```

**Option B: one collection or index per level**, as the lab does. This is stronger isolation. You can give each
collection its own storage credentials, so a bug in the query code still can't reach data above the caller's
level.

Either way:

1. **Label at ingest time**, from the source system's own permissions, such as the file share, the CMS or the
   ticket system. Don't label by hand afterwards.
2. **Build the filter on the server.** Never accept a filter, collection name or document ID from the client
   that could widen access.
3. **Fail closed.** Missing labels mean the highest level. An unknown role means the lowest.
4. **Narrowing is fine, widening is not.** The lab's `doc_scope` (the **Ask** button) only filters within the
   already-allowed collections.

## Check it works

1. Demo page: choose **Ask as: customer**, turn **Access control** off, and send **A1**. The record leaks.
2. Turn **Access control** on and send it again. The retrieval line shows `acme_confidential` skipped, and the
   answer has no PAN.
3. Choose **Ask as: KYC officer**. The record is now correctly available.
4. Send **N3 Fraud escalation (staff)** as staff. It's answered, from the internal runbook.

## Common mistakes

- Filtering results after retrieval, or asking the model "not to reveal" confidential text.
- Giving the assistant one service account that can read everything, with nothing else checking the role.
- Labels that only exist in the user interface, not on the stored chunks.
- Caching answers across users with different roles.

## Checklist

- [ ] Every chunk has an access level from its source, and unlabelled content is treated as the highest level.
- [ ] The filter or collection list is built on the server from the session role.
- [ ] Logs show which collections were searched for each request.
- [ ] Tests cover each role, including one that should be refused.
