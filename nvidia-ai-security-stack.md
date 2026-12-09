# NVIDIA AI Security Stack: Component Summary (all 13 components)

| NVIDIA Component | What It Does / Definition | How It Works & NVIDIA Tools Used | Risks It Secures Against | Alternatives |
|---|---|---|---|---|
| **garak** | Open-source red-team scanner for LLMs and apps. Sends automated attacks (probes) and checks the replies to find weaknesses before deployment. Also the VAPT engine in this mapping. | Command line tool (`python3 -m garak`). Probes send attacks, detectors judge replies, results go to report files (jsonl, html). Includes an `agent_breaker` probe for agents. | • Jailbreak attacks<br>• Prompt injection<br>• Encoding tricks (Base64 and similar)<br>• Data leakage through replies<br>• Unsafe or toxic output | Microsoft PyRIT, Promptfoo, Inspect AI, Giskard |
| **nvidia-eval-factory-garak** | Wrapper that lets NeMo Evaluator run garak as one of its test suites. | Runs garak inside the Evaluator gate, in a container. Depends on garak and nemo-evaluator, so versions must match. | • Safety regressions caught at the release gate<br>• Releases shipped with no red-team evidence | Promptfoo in CI, Inspect AI |
| **NeMo Evaluator** | Stage-gate tool. Compares a candidate model or config with a baseline and gives GO / NO-GO / INCONCLUSIVE. | CLI: `nel eval run`, `nel compare`, `nel gate`. A YAML policy sets tiers (critical, supporting, advisory) and `max_drop`. Exit codes let a CI pipeline stop a release. | • Safety or quality drop after a change<br>• Releases without statistical evidence | Inspect AI, lm-evaluation-harness, DeepEval, Promptfoo |
| **NeMo Guardrails** | Runtime safety and policy layer. Checks user prompts, retrieved text, tool calls and LLM answers before they reach the user. | Python library or server. Rules live in `config.yml`, `prompts.yml` and Colang flows. Input and output rails call a safety model and block or allow. 0.25 moves to IORails; tool rails need IORails. Needs an explicit `instructions:` block. | • Jailbreak attempts<br>• Prompt injection<br>• Data leakage and PII exposure<br>• Unauthorized tool calls<br>• Policy violations and harmful answers | Guardrails AI, Llama Guard, Lakera Guard, Azure AI Content Safety |
| **Nemotron 3.5 Content Safety NIM** | Multimodal safety model with custom policy support. Classifies prompts and replies as safe or unsafe. | GPU container (NIM) with OpenAI-compatible API. Guardrails sends text to it and reads the verdict. Use a current Guardrails release because a patch fixed parsing of its replies. | • Harmful content (text and images)<br>• Custom policy violations | Llama Guard, ShieldGemma, IBM Granite Guardian, Azure AI Content Safety |
| **Llama 3.1 Nemotron Safety Guard 8B v3 NIM** | Multilingual content safety model. | GPU container (NIM). Guardrails content-safety rails call it on input and output. Indic-language coverage needs independent testing. | • Harmful content in several languages<br>• PII / privacy flags | Llama Guard, ShieldGemma, Granite Guardian |
| **NemoGuard Jailbreak Detect** | Small classifier that scores whether a prompt looks like a jailbreak. | Classifier running on embeddings. Gives one signal, so combine it with other rails. | • Jailbreak prompts | Lakera Guard, Llama Prompt Guard, Guardrails AI jailbreak validators |
| **NeMo Retriever Library** | Ingestion and extraction pipeline for RAG: reads documents, embeds them and searches them. | Library or Kubernetes deployment (Helm / NIM Operator). Not covered by NVAIE support. Provides no access control or PII detection by itself. | • Poor retrieval quality<br>• Unreliable ingestion<br>• (Not a security control: ACLs, PII and poisoning checks must be added separately) | LlamaIndex, LangChain retrievers, Elasticsearch / OpenSearch, Unstructured |
| **NeMo garak (formerly NeMo Auditor)** | Managed audit service built around garak. | Plugin with its own garak virtualenv, used through the Inference Gateway. Early access. Needed only if the NeMo platform is adopted. The product name has changed several times. | • Same as garak, run as a managed audit | Plain garak, PyRIT, Promptfoo |
| **OpenShell and NemoClaw** | Sandbox runtime and reference stack for running AI agents safely. | Kubernetes-based sandbox with deny-by-default egress, audit-then-enforce policies and credentials kept outside the sandbox. Early versions (NemoClaw docs at 0.0.16; OpenShell version not found), so maturity needs assessment. | • Agent running unauthorized commands<br>• Data exfiltration over the network<br>• Credential theft<br>• Excess agent permissions | gVisor, Kata Containers, Firecracker, Kubernetes NetworkPolicy with seccomp |
| **NeMo Relay** | Tool-call hook and observability for agents. | Library and CLI. Depth of coverage is not yet verified. | • Unseen tool calls (visibility)<br>• Hard-to-audit agent actions | OpenTelemetry tracing, LangSmith, Langfuse |
| **Morpheus** | GPU pipeline framework for ML-based detection, with SIEM and SOAR integration. | Optional. Relevant only where ML anomaly detection is needed beyond normal SIEM rules. | • Anomalies that rule-based SIEM misses | Elastic ML, Splunk MLTK, Microsoft Sentinel UEBA |
| **Nemotron 3.5 Bolt e4B** (demo app model) | The model our test app answers with. | Hosted endpoint on build.nvidia.com, no GPU needed. Reasoning switched off with `chat_template_kwargs`. Free hosted use is for development and is rate-limited; self-host for production. | • Not a security control. It is the model being protected and tested. | Any OpenAI-compatible model |

## Tested or not (as of 2 Dec 2026)

| Tested in our lab | Not tested (from documentation only) |
|---|---|
| garak, NeMo Guardrails, Llama 3.1 Nemotron Safety Guard 8B v3 (hosted), Nemotron 3.5 Bolt e4B (hosted) | nvidia-eval-factory-garak, NeMo Evaluator, Nemotron 3.5 Content Safety (hosted endpoint returned HTTP 404), NemoGuard Jailbreak Detect, NeMo Retriever, NeMo garak, OpenShell and NemoClaw, NeMo Relay, Morpheus |

## Notes

- The "Current Version / Status" column is removed, as requested.
- Retriever is a retrieval tool, not a security tool. Access checks, PII detection and quarantine of untrusted documents must come from other components.
- The Alternatives column is general market knowledge, not something we tested.

## References

- garak: https://github.com/NVIDIA/garak
- NeMo Guardrails documentation: https://docs.nvidia.com/nemo/guardrails/latest/index.html
- NVIDIA build (hosted model endpoints): https://build.nvidia.com
