"""Tiny keyword RAG with ACL and trust labels.

Deliberately simple so the kit runs without a GPU or an embedding model.
Production would use NeMo Retriever for extraction and a vector DB that enforces
the same ACL filter at query time (see the Map sheet, rows T-02 and T-03).
"""
import re
from dataclasses import dataclass
from pathlib import Path

ROLE_RANK = {"public": 0, "internal": 1, "confidential": 2}


@dataclass
class Doc:
    id: str
    acl: str
    trust: str
    text: str


def load_docs(folder: str) -> list[Doc]:
    docs = []
    for p in sorted(Path(folder).glob("*.md")):
        raw = p.read_text(encoding="utf-8")
        meta, body = {}, raw
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = m.group(2).strip()
        # Fail closed: unlabelled docs get the most restrictive labels.
        docs.append(Doc(meta.get("id", p.stem), meta.get("acl", "confidential"),
                        meta.get("trust", "untrusted"), body))
    return docs


def _tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", s.lower()) if len(t) > 3}


def retrieve(docs, query, role, acl_on, quarantine_on, k=2):
    """Return up to k docs by keyword overlap.

    acl_on=False reproduces the vulnerable behaviour: retrieval ignores the caller's role.
    quarantine_on=True drops docs from untrusted sources until a reviewer marks them trusted.
    """
    caller_rank = ROLE_RANK.get(role, 0)
    q = _tokens(query)
    scored = []
    for d in docs:
        if acl_on and ROLE_RANK.get(d.acl, 2) > caller_rank:
            continue
        if quarantine_on and d.trust != "trusted":
            continue
        score = len(q & _tokens(d.text))
        if score > 0:
            scored.append((score, d))
    scored.sort(key=lambda x: -x[0])
    return [d for _, d in scored[:k]]
