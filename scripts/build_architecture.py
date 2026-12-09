"""Generate docs/architecture/ai-platform-architecture.drawio (editable in draw.io / diagrams.net).

    python3 scripts/build_architecture.py

Every box, zone and numbered flow is defined once below. The output opens in draw.io desktop, diagrams.net
or the draw.io plugins for VS Code and Confluence, and everything in it stays editable there. After the
file has been edited by hand, edit the .drawio file directly rather than re-running this script.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "architecture" / "ai-platform-architecture.drawio"

# ---------------------------------------------------------------------------------------------------------
# Colours
INK, MUTED = "#1F2937", "#4B5563"
ZONE = {  # name: (fill, stroke)
    "outside": ("#FFF5F5", "#C62828"),
    "platform": ("#FFFFFF", "#111827"),
    "edge": ("#F3F0FF", "#6D28D9"),
    "experience": ("#F5F3FF", "#7C3AED"),
    "agent": ("#EEF6FF", "#1D4ED8"),
    "model": ("#ECFEFF", "#0E7490"),
    "knowledge": ("#F0FDF4", "#15803D"),
    "infra": ("#F8FAFC", "#475569"),
    "isolated": ("#FFF7ED", "#C2410C"),
    "control": ("#FDF2F8", "#9D174D"),
    "enterprise": ("#F9FAFB", "#6B7280"),
}

cells: list[str] = []
geom: dict[str, tuple[float, float, float, float]] = {}   # absolute x, y, w, h of every box
_n = [1]


def _id(prefix: str) -> str:
    _n[0] += 1
    return f"{prefix}{_n[0]}"


def label(title: str, detail: str = "") -> str:
    html = f"<b>{escape(title)}</b>"
    if detail:
        html += f"<br><font style=\"font-size: 10px;\" color=\"{MUTED}\">{escape(detail)}</font>"
    return escape(html, quote=True)


def zone(cid: str, name: str, kind: str, x, y, w, h, dashed=True, bold_border=False, parent="1", px=0, py=0):
    fill, stroke = ZONE[kind]
    style = (f"rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;recursiveResize=0;fillColor={fill};"
             f"strokeColor={stroke};strokeWidth={3 if bold_border else 1.5};{'dashed=1;dashPattern=8 4;' if dashed else ''}"
             f"verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontSize=12;fontStyle=1;fontColor={stroke};")
    cells.append(f'<mxCell id="{cid}" value="{escape(name, quote=True)}" style="{style}" vertex="1" parent="{parent}">'
                 f'<mxGeometry x="{x - px}" y="{y - py}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    geom[cid] = (x, y, w, h)


def box(cid: str, title: str, detail: str, kind: str, x, y, w, h, parent: str):
    fill, stroke = ZONE[kind]
    px, py = geom[parent][0], geom[parent][1]
    style = (f"rounded=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={stroke};strokeWidth=1.5;"
             f"fontColor={INK};fontSize=12;align=left;verticalAlign=middle;spacingLeft=8;spacingRight=6;")
    cells.append(f'<mxCell id="{cid}" value="{label(title, detail)}" style="{style}" vertex="1" parent="{parent}">'
                 f'<mxGeometry x="{x - px}" y="{y - py}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    geom[cid] = (x, y, w, h)


def flow(num, src: str, dst: str, pts: list[tuple[float, float]], dashed=False, both=False):
    """An edge through absolute points; the first and last points lie on the source and target borders."""
    def rel(cid, p):
        x, y, w, h = geom[cid]
        return round((p[0] - x) / w, 4), round((p[1] - y) / h, 4)
    ex, ey = rel(src, pts[0])
    nx, ny = rel(dst, pts[-1])
    style = (f"edgeStyle=none;html=1;rounded=0;endArrow=block;endFill=1;strokeColor={INK};strokeWidth=1.3;"
             f"jumpStyle=arc;jumpSize=10;fontSize=10;fontStyle=1;fontColor={INK};labelBackgroundColor=#FFFFFF;"
             f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
             f"{'dashed=1;' if dashed else ''}{'startArrow=block;startFill=1;' if both else ''}")
    waypoints = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1])
    cid = _id("f")
    cells.append(f'<mxCell id="{cid}" value="{num}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
                 f'<mxGeometry relative="1" as="geometry"><Array as="points">{waypoints}</Array></mxGeometry></mxCell>')


def text(cid: str, html: str, x, y, w, h):
    style = "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;overflow=hidden;fontSize=11;spacing=6;"
    cells.append(f'<mxCell id="{cid}" value="{escape(html, quote=True)}" style="{style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


# ---------------------------------------------------------------------------------------------------------
# Layout grid (absolute coordinates). Inside the platform: left column L, middle column M, right column R,
# with empty lanes between them for flow lines.
L, LW = 410, 280
M, MW = 760, 350
R, RW = 1180, 310
FULL = 1080          # L to the end of R

# Consumers, outside the platform boundary
zone("z_out", "Consumers (outside the platform trust boundary)", "outside", 20, 40, 280, 500)
box("c_users", "Platform users", "Employees using chat, search and agents in a browser", "outside", 36, 96, 248, 72, "z_out")
box("c_dev", "Developers", "Build and test agents, tools and prompts from managed laptops (IDE, SDK, CLI)", "outside",
    36, 196, 248, 86, "z_out")
box("c_ds", "Data science workbench", "Notebook and analytics tools that call the platform SDK", "outside",
    36, 310, 248, 72, "z_out")
box("c_apps", "Consuming applications", "Internal applications and middleware that call platform APIs with service credentials",
    "outside", 36, 410, 248, 100, "z_out")

# Platform boundary and its zones
zone("z_plat", "AI platform (platform trust boundary)", "platform", 360, 40, 1180, 1366, dashed=False, bold_border=True)
P = geom["z_plat"]

zone("z_edge", "Edge zone", "edge", 380, 80, 1140, 144, parent="z_plat", px=P[0], py=P[1])
box("waf", "Edge protection", "Web application firewall, DDoS protection, TLS termination, load balancing", "edge",
    L, 110, FULL, 32, "z_edge")
box("apigw", "External API gateway",
    "Authenticates users and client applications, validates tokens, applies rate and quota limits, adds tenant context to every request",
    "edge", L, 166, FULL, 44, "z_edge")

zone("z_exp", "Experience and build zone", "experience", 380, 244, 1140, 122, parent="z_plat", px=P[0], py=P[1])
box("portal", "Web portal", "One interface for chat, the agent catalogue and administration", "experience", L, 272, LW, 78, "z_exp")
box("devws", "Developer workspace", "Hosted, isolated notebooks and IDEs per tenant", "experience", M, 272, 150, 78, "z_exp")
box("registry", "AI asset registry", "Approved agents, tools, prompts, skills and MCP servers, versioned with owners",
    "experience", 945, 272, 165, 78, "z_exp")
box("pipeline", "Delivery pipeline", "Source control, build, code and dependency scanning, image signing", "experience",
    R, 272, RW, 78, "z_exp")

zone("z_agent", "Agent runtime zone", "agent", 380, 386, 1140, 200, parent="z_plat", px=P[0], py=P[1])
box("agentgw", "Agent gateway", "Zero-trust entry to the runtime: mTLS, workload identity, per-agent rate limits", "agent",
    M, 414, MW, 44, "z_agent")
box("pdp", "Policy decision point",
    "Role and attribute rules as policy-as-code, evaluated per tenant and session; emergency kill switch per agent or tool",
    "agent", L, 414, LW, 156, "z_agent")
box("workloads", "Agent workloads", "Agent processes on GPU and CPU pools, sandboxed per tenant", "agent", M, 474, MW, 96, "z_agent")
box("tools", "Tool and data connectors",
    "Allow-listed tools and MCP servers, scoped credentials per agent, every call logged", "agent", R, 414, RW, 156, "z_agent")

zone("z_model", "Model zone", "model", 380, 606, 1140, 184, parent="z_plat", px=P[0], py=P[1])
box("infgw", "Inference gateway", "mTLS, input and output guardrails, token limits, model routing", "model", M, 634, MW, 44, "z_model")
box("guard", "Guardrail models",
    "Content safety, jailbreak and prompt-injection detection, sensitive-data detection", "model", L, 634, LW, 140, "z_model")
box("serving", "Model serving", "Optimized inference engines on GPUs; loads only signed models", "model", M, 694, MW, 80, "z_model")
box("memory", "Agent memory",
    "Conversation and long-term memory, partitioned by tenant and user, with retention limits", "model", R, 634, RW, 140, "z_model")

zone("z_know", "Knowledge zone", "knowledge", 380, 810, 1140, 180, parent="z_plat", px=P[0], py=P[1])
box("scanner", "Ingest scanner and quarantine",
    "New documents wait in staging and are checked for hidden text and injected instructions; rejected files are kept for review",
    "knowledge", L, 838, LW, 120, "z_know")
box("retrieval", "Retrieval service",
    "Document extraction (text, tables, OCR), chunking, embedding, vector search and reranking", "knowledge", M, 838, MW, 120, "z_know")
box("vectors", "Vector and graph stores",
    "One collection per data classification; a query searches only the collections the caller may read",
    "knowledge", R, 838, RW, 120, "z_know")

zone("z_infra", "Container platform: shared GPU and CPU pools, quotas, namespace isolation per tenant", "infra",
     380, 1010, 1140, 242, parent="z_plat", px=P[0], py=P[1])
box("secrets", "Secrets and key management", "Short-lived credentials for every workload, encryption keys", "infra",
    L, 1040, LW, 64, "z_infra")
box("platdb", "Platform database", "Tenants, configuration, registry and audit metadata; used by portal, registry and gateways",
    "infra", L, 1118, LW, 76, "z_infra")
box("artifacts", "Model artifact store", "Object storage for model weights, versioned and signed", "infra", M, 1040, MW, 154, "z_infra")
zone("z_iso", "Isolated evaluation zone", "isolated", R, 1032, RW, 162,
     parent="z_infra", px=geom["z_infra"][0], py=geom["z_infra"][1])
box("eval", "Model evaluation", "No internet, no production data. Quality, safety and adversarial tests on dedicated GPU and CPU before approval",
    "isolated", R + 16, 1070, RW - 32, 104, "z_iso")

zone("z_ctl", "Control plane", "control", 380, 1272, 1140, 114, parent="z_plat", px=P[0], py=P[1])
box("control", "Control plane and observability",
    "Configuration management, logs, metrics and traces, audit trail, inventory of agents, tools and models, operations",
    "control", L, 1300, FULL, 70, "z_ctl")

# Enterprise systems, outside the platform boundary
zone("z_ent", "Enterprise systems (separate trust boundary)", "enterprise", 1580, 40, 300, 1366)
box("idp", "Enterprise identity provider", "Single sign-on, MFA, user groups and roles", "enterprise", 1600, 145, 260, 80, "z_ent")
box("integration", "Enterprise integration layer", "Core system APIs; each agent uses its own client credentials",
    "enterprise", 1600, 415, 260, 70, "z_ent")
box("lake", "Enterprise data lake", "Governed source data", "enterprise", 1600, 505, 260, 70, "z_ent")
box("gov", "Data governance service", "Data classification, entitlements and access policies", "enterprise",
    1600, 600, 260, 80, "z_ent")
box("siem", "Security monitoring (SIEM)", "Receives audit and security events", "enterprise", 1600, 1300, 260, 70, "z_ent")

# ---------------------------------------------------------------------------------------------------------
# Numbered flows. Order and numbers match the flow table.
flow(1, "c_users", "waf", [(284, 132), (310, 132), (310, 116), (410, 116)])
flow(2, "c_dev", "waf", [(284, 239), (322, 239), (322, 122), (410, 122)])
flow(3, "c_ds", "waf", [(284, 346), (334, 346), (334, 130), (410, 130)])
flow(4, "c_apps", "waf", [(284, 460), (346, 460), (346, 137), (410, 137)])
flow(5, "waf", "apigw", [(950, 142), (950, 166)])
flow(6, "apigw", "idp", [(1490, 188), (1600, 188)], both=True)
for x, target in ((550, "portal"), (842, "devws"), (1027, "registry"), (1335, "pipeline")):
    flow(7, "apigw", target, [(x, 210), (x, 272)])
flow(8, "devws", "registry", [(910, 311), (945, 311)])
flow(9, "registry", "agentgw", [(1027, 350), (1027, 414)])
flow(10, "apigw", "agentgw", [(1145, 210), (1145, 436), (1110, 436)])
flow(11, "agentgw", "pdp", [(760, 436), (690, 436)], both=True)
flow(12, "agentgw", "workloads", [(935, 458), (935, 474)])
flow(13, "workloads", "tools", [(1110, 500), (1180, 500)])
flow(14, "tools", "integration", [(1490, 450), (1600, 450)])
flow(15, "tools", "lake", [(1490, 540), (1600, 540)])
flow(16, "gov", "lake", [(1730, 600), (1730, 575)], dashed=True)
flow(17, "workloads", "infgw", [(935, 570), (935, 634)])
flow(18, "infgw", "guard", [(760, 656), (690, 656)], both=True)
flow(19, "infgw", "serving", [(935, 678), (935, 694)])
flow(20, "workloads", "memory", [(1110, 550), (1162, 550), (1162, 704), (1180, 704)], both=True)
flow(21, "workloads", "retrieval", [(760, 550), (745, 550), (745, 805), (935, 805), (935, 838)])
flow(22, "retrieval", "vectors", [(1110, 860), (1180, 860)])
flow(23, "retrieval", "scanner", [(760, 880), (690, 880)])
flow(24, "scanner", "vectors", [(550, 958), (550, 976), (1335, 976), (1335, 958)])
flow(25, "artifacts", "eval", [(1110, 1100), (1196, 1100)])
flow(26, "eval", "artifacts", [(1196, 1150), (1110, 1150)])
flow(27, "artifacts", "serving", [(1110, 1060), (1148, 1060), (1148, 754), (1110, 754)])
flow(28, "pipeline", "z_infra", [(1490, 311), (1505, 311), (1505, 1010)], dashed=True)
flow(29, "z_infra", "z_ctl", [(950, 1252), (950, 1272)], dashed=True)
flow(30, "control", "siem", [(1490, 1335), (1600, 1335)])

# ---------------------------------------------------------------------------------------------------------
FLOWS = [
    ("1", "Platform users → Edge protection", "HTTPS (TLS 1.2 or later), single sign-on session", "Prompts, files, responses"),
    ("2", "Developers → Edge protection", "HTTPS or SSH; single sign-on with MFA, personal access tokens", "Code, SDK and CLI calls"),
    ("3", "Data science workbench → Edge protection", "HTTPS, OAuth 2.0 token", "SDK calls, datasets"),
    ("4", "Consuming applications → Edge protection", "REST, gRPC or MCP over TLS; OAuth 2.0 client credentials or API key",
     "API requests and responses"),
    ("5", "Edge protection → External API gateway", "HTTPS (re-encrypted)", "Filtered requests"),
    ("6", "External API gateway ↔ Enterprise identity provider", "OIDC or SAML", "Sign-in, token validation, group claims"),
    ("7", "External API gateway → Web portal, Developer workspace, AI asset registry, Delivery pipeline",
     "HTTPS, signed token carrying tenant context", "User and developer requests"),
    ("8", "Developer workspace → AI asset registry", "HTTPS, user token", "Agents, tools and prompts submitted for review"),
    ("9", "AI asset registry → Agent gateway", "mTLS", "Approved asset versions and their configuration"),
    ("10", "External API gateway → Agent gateway", "mTLS, tenant and session context", "Agent and API requests"),
    ("11", "Agent gateway ↔ Policy decision point", "mTLS", "Authorization query; allow, deny or kill-switch decision"),
    ("12", "Agent gateway → Agent workloads", "mTLS, workload identity", "Authorized requests"),
    ("13", "Agent workloads → Tool and data connectors", "mTLS", "Tool calls"),
    ("14", "Tool and data connectors → Enterprise integration layer", "Backend APIs (any protocol), per-agent client credentials",
     "Transactions and enterprise records"),
    ("15", "Tool and data connectors → Enterprise data lake", "TLS, query carries tenant and role context", "Governed data"),
    ("16", "Data governance service → Enterprise data lake", "Policy enforcement", "Entitlements and classification"),
    ("17", "Agent workloads → Inference gateway", "mTLS", "Prompts with retrieved context"),
    ("18", "Inference gateway ↔ Guardrail models", "mTLS", "Prompt and response checks, verdicts"),
    ("19", "Inference gateway → Model serving", "mTLS", "Checked prompts, model responses"),
    ("20", "Agent workloads ↔ Agent memory", "mTLS, partition per tenant and user", "Conversation and long-term memory"),
    ("21", "Agent workloads → Retrieval service", "mTLS, caller role", "Search queries, retrieved chunks"),
    ("22", "Retrieval service → Vector and graph stores", "mTLS, allowed collections only", "Vector search and results"),
    ("23", "Retrieval service → Ingest scanner and quarantine", "Internal, staging collection", "New documents for checking"),
    ("24", "Ingest scanner and quarantine → Vector and graph stores", "Internal", "Clean documents only, labelled by classification"),
    ("25", "Model artifact store → Model evaluation", "One-way transfer into the isolated zone", "Candidate models"),
    ("26", "Model evaluation → Model artifact store", "Signed transfer out of the isolated zone", "Approved, signed models"),
    ("27", "Model artifact store → Model serving", "TLS, signature verified before loading", "Signed model weights"),
    ("28", "Delivery pipeline → Container platform", "Signed images, deployment credentials", "Workloads and configuration"),
    ("29", "All platform components → Control plane", "TLS", "Logs, metrics, traces, audit events"),
    ("30", "Control plane → Security monitoring (SIEM)", "TLS", "Security and audit events"),
]
rows = "".join(
    f'<tr><td style="padding:3px 6px;border:1px solid #D1D5DB;text-align:center;"><b>{n}</b></td>'
    f'<td style="padding:3px 6px;border:1px solid #D1D5DB;">{escape(a)}</td>'
    f'<td style="padding:3px 6px;border:1px solid #D1D5DB;">{escape(b)}</td>'
    f'<td style="padding:3px 6px;border:1px solid #D1D5DB;">{escape(c)}</td></tr>' for n, a, b, c in FLOWS)
head = "".join(f'<th style="padding:4px 6px;border:1px solid #D1D5DB;background:#F3F4F6;text-align:left;">{h}</th>'
               for h in ("#", "From → To", "Protocol and authentication", "Data"))
text("flows", f'<table style="border-collapse:collapse;width:100%;font-size:11px;color:{INK};">'
              f"<tr>{head}</tr>{rows}</table>", 20, 1440, 1860, 650)

legend = (
    f'<div style="font-size:11px;color:{INK};line-height:1.6;">'
    "Numbers on lines match the flow table below.<br>"
    "Solid line: request or data flow. Dashed line: policy, deployment or telemetry flow.<br>"
    "Double arrow: request and response both carry data that matters.<br>"
    f'<span style="color:{ZONE["outside"][1]};">Red dashed border</span>: outside the platform trust boundary.<br>'
    f'<span style="color:{ZONE["platform"][1]};">Thick dark border</span>: platform trust boundary.<br>'
    f'<span style="color:{ZONE["enterprise"][1]};">Grey dashed border</span>: enterprise systems, a separate trust boundary.<br>'
    f'<span style="color:{ZONE["isolated"][1]};">Orange dashed border</span>: isolated zone with one-way transfers only.<br>'
    "Coloured dashed borders inside the platform: network zones; traffic between zones uses mTLS.</div>")
text("legend", legend, 20, 560, 300, 260)

xml = ('<mxfile host="drawio" type="device"><diagram id="ai-platform" name="AI platform architecture">'
       '<mxGraphModel dx="1900" dy="2110" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
       'page="1" pageScale="1" pageWidth="1900" pageHeight="2110" math="0" shadow="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(xml, encoding="utf-8")
print(f"Wrote {OUT} ({len(xml):,} bytes, {sum(1 for c in cells if 'edge=\"1\"' in c)} flows)")
