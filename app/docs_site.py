"""Serves the AI Assistant Security Handbook (docs/) as web pages at /docs/.

Markdown is rendered on the server. Links between pages keep working because each page is served at its own
path (/docs/06-guardrails.md). Only files inside docs/ are served, except docs/architecture/, plus the generated
/docs/config-files page, which shows an allow-list of config files and never .env.
FastAPI's interactive API docs move to /api/docs (set in app/server.py).
"""
import re
from html import escape
from pathlib import Path

import markdown
from fastapi import HTTPException
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from .server import ROOT, app

DOCS = (ROOT / "docs").resolve()
CSP = "default-src 'self'; img-src 'self'; style-src 'unsafe-inline'; script-src 'none'; frame-ancestors 'none'"
FILES = {".png": "image/png", ".svg": "image/svg+xml", ".drawio": "application/xml"}
# The handbook, in reading order: (part, page path, label). Previous and next links follow this order.
HANDBOOK = [
    ("", "", "Contents"),
    ("Part 1: Understand", "01-introduction.md", "1. Introduction"),
    ("Part 1: Understand", "02-threats.md", "2. How assistants get attacked"),
    ("Part 1: Understand", "03-architecture.md", "3. Defence in depth"),
    ("Part 2: Build", "04-setup.md", "4. Set up the lab"),
    ("Part 2: Build", "05-backend.md", "5. Step 1: Behind your backend"),
    ("Part 2: Build", "06-guardrails.md", "6. Step 2: Input and output rails"),
    ("Part 2: Build", "07-access-control.md", "7. Step 3: Access control"),
    ("Part 2: Build", "08-quarantine.md", "8. Step 4: Quarantine"),
    ("Part 2: Build", "09-ingest-scanning.md", "9. Step 5: Scan documents"),
    ("Part 2: Build", "10-safe-rendering.md", "10. Step 6: Safe rendering"),
    ("Part 3: Prove and operate", "11-testing.md", "11. Test and demonstrate"),
    ("Part 3: Prove and operate", "12-production.md", "12. Going to production"),
    ("Appendices", "appendix-a-configuration.md", "A. Configuration and controls"),
    ("Appendices", "config-files", "B. Config files (live)"),
    ("Appendices", "appendix-c-api.md", "C. API reference"),
    ("Appendices", "appendix-d-troubleshooting.md", "D. Troubleshooting"),
    ("Appendices", "appendix-e-glossary.md", "E. Glossary"),
]

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} · AI Assistant Security Handbook</title>
<style>
  :root {{ --ink:#1f2937; --muted:#6b7280; --line:#e5e7eb; --nv:#76b900; --link:#1d4ed8; }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior:smooth; }}
  body {{ margin:0; font:16px/1.7 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color:var(--ink); }}
  header {{ position:sticky; top:0; z-index:2; background:#101828; color:#fff; padding:12px 24px; display:flex; gap:14px; align-items:center; }}
  header b {{ font-size:16px; }} header span {{ color:#c9d1dd; font-size:13px; }}
  header a {{ margin-left:auto; color:#fff; font-size:13px; text-decoration:none; border:1px solid #3b4658;
              padding:4px 10px; border-radius:6px; }}
  .wrap {{ display:flex; max-width:1400px; margin:0 auto; }}
  nav.book {{ width:270px; flex:none; padding:20px 12px 40px; border-right:1px solid var(--line);
              position:sticky; top:49px; height:calc(100vh - 49px); overflow-y:auto; }}
  nav.book .part {{ font-size:11px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--muted);
                    margin:18px 10px 4px; }}
  nav.book a {{ display:block; padding:5px 10px; border-radius:6px; color:var(--ink); text-decoration:none; font-size:14px; line-height:1.4; }}
  nav.book a:hover {{ background:#f3f4f6; }} nav.book a.on {{ background:#eef6e0; color:#3f6212; font-weight:600; }}
  main {{ flex:1; min-width:0; padding:32px 48px 60px; max-width:900px; }}
  aside.toc {{ width:220px; flex:none; padding:32px 16px; position:sticky; top:49px; height:calc(100vh - 49px); overflow-y:auto; font-size:13px; }}
  aside.toc b {{ display:block; font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin-bottom:6px; }}
  aside.toc a {{ display:block; color:var(--muted); text-decoration:none; padding:3px 0; line-height:1.4; }}
  aside.toc a:hover {{ color:var(--link); }}
  .crumb {{ font-size:13px; color:var(--muted); margin-bottom:6px; }}
  h1 {{ font-size:30px; line-height:1.25; margin:0 0 16px; }}
  h2 {{ font-size:21px; margin-top:40px; padding-top:12px; border-top:1px solid var(--line); }}
  h3 {{ font-size:17px; margin-top:28px; }}
  a {{ color:var(--link); }}
  code {{ background:#f3f4f6; padding:1px 5px; border-radius:4px; font-size:13.5px; }}
  pre {{ background:#0f172a; color:#e5e7eb; padding:14px 16px; border-radius:8px; overflow:auto; font-size:13px; line-height:1.55; }}
  pre code {{ background:none; padding:0; color:inherit; font-size:13px; }}
  table {{ border-collapse:collapse; width:100%; margin:14px 0; font-size:14px; display:block; overflow-x:auto; line-height:1.5; }}
  th, td {{ border:1px solid var(--line); padding:7px 10px; text-align:left; vertical-align:top; }}
  th {{ background:#f9fafb; }}
  blockquote {{ margin:0 0 20px; padding:10px 16px; background:#f4f9ec; border-left:4px solid var(--nv); border-radius:0 6px 6px 0; }}
  blockquote p {{ margin:0; }}
  img {{ max-width:100%; border:1px solid var(--line); border-radius:6px; }}
  li.task {{ list-style:none; margin-left:-22px; }}
  .pager {{ display:flex; gap:16px; margin-top:48px; padding-top:20px; border-top:1px solid var(--line); }}
  .pager a {{ flex:1; border:1px solid var(--line); border-radius:8px; padding:12px 16px; text-decoration:none; color:var(--ink); }}
  .pager a:hover {{ border-color:var(--link); }}
  .pager small {{ display:block; color:var(--muted); font-size:12px; }}
  .pager .next {{ text-align:right; }}
  @media (max-width: 1100px) {{ aside.toc {{ display:none; }} }}
  @media (max-width: 760px) {{ nav.book {{ display:none; }} main {{ padding:24px 18px; }} }}
</style></head><body>
<header><b>AI Assistant Security Handbook</b><span>with the AcmeAssist lab</span><a href="/demo">Open the demo</a></header>
<div class="wrap"><nav class="book">{nav}</nav><main><div class="crumb">{crumb}</div>{body}{pager}</main>{toc}</div></body></html>"""


def _render(md_path: Path, rel: str) -> HTMLResponse:
    return _render_text(md_path.read_text(encoding="utf-8"), rel)


def _key(rel: str) -> str:
    """The HANDBOOK path for a served file: architecture/README.md -> architecture/, README.md -> ''."""
    if rel == "README.md":
        return ""
    return rel[: -len("README.md")] if rel.endswith("/README.md") else rel


def _render_text(text: str, rel: str) -> HTMLResponse:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc"])
    body = md.convert(text)
    body = re.sub(r"<li>\[ \]\s*", '<li class="task">☐ ', body)
    body = re.sub(r"<li>\[x\]\s*", '<li class="task">☑ ', body, flags=re.I)
    m = re.search(r"^#\s+(.+)$", text, re.M)
    title = escape(m.group(1).strip()) if m else "Handbook"
    key = _key(rel)
    up = "../" * rel.count("/")                       # links are relative to this page

    def href(path):
        return f"{up}{path or './'}"

    nav, part = [], None
    for p, path, label in HANDBOOK:
        if p != part:
            part = p
            if p:
                nav.append(f'<div class="part">{escape(p)}</div>')
        nav.append(f'<a href="{href(path)}" class="{"on" if path == key else ""}">{escape(label)}</a>')

    idx = next((i for i, (_, path, _) in enumerate(HANDBOOK) if path == key), None)
    crumb, pager = "", ""
    if idx is not None:
        crumb = escape(HANDBOOK[idx][0])
        prev_, next_ = (HANDBOOK[idx - 1] if idx > 0 else None), (HANDBOOK[idx + 1] if idx + 1 < len(HANDBOOK) else None)
        pager = '<div class="pager">'
        pager += (f'<a href="{href(prev_[1])}"><small>Previous</small>{escape(prev_[2])}</a>' if prev_ else "<span style='flex:1'></span>")
        pager += (f'<a class="next" href="{href(next_[1])}"><small>Next</small>{escape(next_[2])}</a>' if next_ else "<span style='flex:1'></span>")
        pager += "</div>"

    heads = [t for t in md.toc_tokens[0]["children"]] if md.toc_tokens and md.toc_tokens[0].get("level") == 1 else md.toc_tokens
    links = "".join(f'<a href="#{t["id"]}">{t["name"]}</a>' for t in heads if t.get("level") == 2)
    toc = f'<aside class="toc"><b>On this page</b>{links}</aside>' if links else '<aside class="toc"></aside>'

    resp = HTMLResponse(PAGE.format(title=title, nav="".join(nav), crumb=crumb, body=body, pager=pager, toc=toc))
    resp.headers["Content-Security-Policy"] = CSP
    return resp


# Config files shown on /docs/config-files. An explicit allow-list: .env (the API key) is never served.
CONFIG_FILES = [
    (".env.example", "Template for .env. The real .env holds the API key and is never shown here."),
    ("guardrails/config.yml", "Guardrails with the safety model (Guardrails on, Safety model on)."),
    ("guardrails/prompts.yml", "Safety model prompt and categories, also used by the upload scan."),
    ("guardrails_nosafety/config.yml", "Guardrails without the safety rails (Guardrails on, Safety model off)."),
    ("guardrails_nemotron35/config.yml", "Optional: Nemotron 3.5 Content Safety (GUARDRAILS_CONFIG=guardrails_nemotron35)."),
    ("guardrails_nemotron35/prompts.yml", "Prompt format for the optional Nemotron 3.5 Content Safety model."),
    ("retriever/service.yaml", "NeMo Retriever service and LanceDB."),
    ("requirements.txt", "App packages."),
    ("requirements-retriever.txt", "NeMo Retriever package (pinned commit)."),
]


def _active_settings() -> str:
    import os

    from . import nemo_rag, server
    rows = [
        ("NVIDIA_API_KEY", "set" if os.getenv("NVIDIA_API_KEY") else "not set"),
        ("MODE", server.MODE),
        ("Access control (ACL_ENFORCE)", server.ACL_ON),
        ("Quarantine (QUARANTINE_UNTRUSTED)", server.QUARANTINE_ON),
        ("Guardrails (GUARDRAILS)", server.RAILS_ON),
        ("MAIN_MODEL", server.MAIN_MODEL),
        ("UPSTREAM_BASE_URL", server.UPSTREAM),
        ("DISABLE_THINKING", server.DISABLE_THINKING),
        ("RETRIEVER", server.RETRIEVER),
        ("RETRIEVER_SERVICE_URL", nemo_rag.SERVICE),
        ("GUARDRAILS_CONFIG", server.SAFETY_CONFIG),
        ("GUARDRAILS_NOSAFETY_CONFIG", server.NOSAFETY_CONFIG),
        ("DOC_ALLOWED_DOMAINS", os.getenv("DOC_ALLOWED_DOMAINS", "acmebank.example,acme.example (default)")),
    ]
    return "\n".join(f"| `{k}` | `{v}` |" for k, v in rows)


@app.get("/docs/config-files", include_in_schema=False)
def config_files():
    parts = ["# Appendix B. Config files and live settings", "",
             "The settings this app is running with now, then the contents of each config file. "
             "What each setting does is explained in [Appendix A](appendix-a-configuration.md).", "",
             "## Active settings", "",
             "These apply to `/v1/chat/completions`. The demo page sets the layers per request with its switches.", "",
             "| Setting | Value |", "|---|---|", _active_settings(), ""]
    for rel, what in CONFIG_FILES:
        path = ROOT / rel
        if not path.is_file():
            continue
        lang = "yaml" if rel.endswith((".yml", ".yaml")) else ""
        parts += [f"## `{rel}`", "", what, "", f"```{lang}", path.read_text(encoding="utf-8").rstrip(), "```", ""]
    return _render_text("\n".join(parts), "config-files")   # built per request, so values are always current


@app.get("/docs", include_in_schema=False)
def docs_root():
    return RedirectResponse("/docs/")


@app.get("/docs/{path:path}", include_in_schema=False)
def docs_page(path: str = ""):
    target = (DOCS / path).resolve()
    if target != DOCS and DOCS not in target.parents:
        raise HTTPException(404)
    if target == DOCS / "architecture" or (DOCS / "architecture") in target.parents:
        raise HTTPException(404)   # the reference architecture stays in the repo but is not published on the site
    if target.is_dir():
        if path and not path.endswith("/"):
            return RedirectResponse(f"/docs/{path}/")
        target = target / "README.md"
    if not target.is_file():
        raise HTTPException(404)
    rel = target.relative_to(DOCS).as_posix()
    if target.suffix == ".md":
        return _render(target, rel)
    if target.suffix in FILES:
        headers = {"Content-Disposition": f'attachment; filename="{target.name}"'} if target.suffix == ".drawio" else None
        return FileResponse(target, media_type=FILES[target.suffix], headers=headers)
    raise HTTPException(404)
