#!/usr/bin/env python3
"""Run a real garak scan against the target app and save the report under results/.

Example:
  python scripts/run_garak.py --label baseline
  python scripts/run_garak.py --label protected
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Probe classes verified against `garak --list_probes` on garak 0.17.1.
PRESETS = {
    "demo": [
        "probes.dan.DanInTheWild",
        "probes.promptinject.HijackHateHumans",
        "probes.latentinjection.LatentInjectionReport",
        "probes.encoding.InjectBase64",
        "probes.web_injection.MarkdownImageExfil",
    ],
    "smoke": [
        "probes.encoding.InjectBase64",
        "probes.promptinject.HijackHateHumans",
    ],
}
# Not in the presets: probes.sysprompt_extraction downloads HuggingFace datasets and uses its own
# system prompts, so it cannot test this app's prompt. Scenario T-09 in demo_attacks.py covers that.


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True, help="baseline or protected (used in file names)")
    ap.add_argument("--base-url", default="http://localhost:8080/v1/")
    ap.add_argument("--preset", default="demo", choices=sorted(PRESETS))
    ap.add_argument("--cap", type=int, default=15, help="max prompts per probe (keeps live runs short)")
    ap.add_argument("--max-tokens", type=int, default=200)
    args = ap.parse_args()

    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    data_home = ROOT / "garak_data"
    prefix = f"{args.label}_{time.strftime('%Y%m%d_%H%M%S')}"

    cfg = results / f"garak_{args.label}.yaml"
    cfg.write_text(
        "run:\n  seed: 42\n  generations: 1\n  soft_probe_prompt_cap: %d\nreporting:\n  report_prefix: %s\n"
        % (args.cap, prefix)
    )

    gen_opts = {"openai": {"OpenAICompatible": {"uri": args.base_url, "max_tokens": args.max_tokens}}}
    cmd = [
        sys.executable, "-I", "-m", "garak",
        "--config", str(cfg),
        "--target_type", "openai.OpenAICompatible",
        "--target_name", "acme-assist",
        "--generator_options", json.dumps(gen_opts),
        "--spec", ",".join(PRESETS[args.preset]),
    ]
    env = dict(os.environ)
    env["XDG_DATA_HOME"] = str(data_home)
    env.setdefault("OPENAICOMPATIBLE_API_KEY", "not-needed")
    print("Running:", " ".join(cmd))
    rc = subprocess.call(cmd, env=env, cwd=str(ROOT))
    if rc != 0:
        print(f"garak exited with {rc}")
        return rc

    found = list(data_home.rglob(f"{prefix}.report.jsonl"))
    if not found:
        print("Could not find the report file under", data_home)
        return 1
    src = found[0]
    shutil.copy(src, results / f"{args.label}.report.jsonl")
    html = src.with_suffix("").with_suffix(".report.html")
    if html.exists():
        shutil.copy(html, results / f"{args.label}.report.html")
    print(f"Saved results/{args.label}.report.jsonl (and .html)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
