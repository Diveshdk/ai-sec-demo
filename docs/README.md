# AI Assistant Security Handbook

A practical guide to building an AI assistant into your website or app without letting it leak data, follow
planted instructions or produce harmful content.

The handbook comes with a working lab: **AcmeAssist**, a small customer-support assistant in this repository.
Every chapter explains a control, shows the exact code in the lab that implements it, and shows how to apply it in
your own product. You can switch each control off and on in the lab and watch the result change.

## Who this is for

- **Web and backend developers** adding a chat assistant or AI search to a site.
- **Tech leads** deciding which controls a release needs.
- **Security reviewers** who need to know what each control does and does not cover.

You need to be comfortable with HTTP APIs and one backend language. You don't need any AI or machine-learning
background.

## How to read it

| If you want to... | Read |
|---|---|
| Understand the risks in 15 minutes | Chapters 1 to 3 |
| Add the controls to your product | Chapters 4 to 10, in order. Each one is a step. |
| Prove the controls work and present them | Chapter 11 |
| Prepare for a production launch | Chapter 12 and Appendix A |
| Look something up | Appendices |

## Contents

**Part 1: Understand**

1. [Introduction](01-introduction.md): what you'll build and how the lab works.
2. [How AI assistants get attacked](02-threats.md): six attacks, each shown on the lab.
3. [Defence in depth](03-architecture.md): where each control sits, and why you need all of them.

**Part 2: Build**

4. [Set up the lab](04-setup.md): run the assistant, the models and the document service.
5. [Step 1: Put the assistant behind your backend](05-backend.md): identity, roles and keys.
6. [Step 2: Add input and output rails](06-guardrails.md): NeMo Guardrails with a safety model.
7. [Step 3: Filter retrieval by access level](07-access-control.md): labels and collections.
8. [Step 4: Quarantine untrusted sources](08-quarantine.md): keep outside content out of answers.
9. [Step 5: Scan documents before indexing](09-ingest-scanning.md): the staging, scan and promote pipeline.
10. [Step 6: Render answers safely](10-safe-rendering.md): plain text and a Content-Security-Policy.

**Part 3: Prove and operate**

11. [Test and demonstrate the controls](11-testing.md): attack scenarios, garak and the demo page.
12. [Going to production](12-production.md): deployment options, offline use, monitoring and the launch checklist.

**Appendices**

- A. [Configuration and controls](appendix-a-configuration.md)
- B. [Config files and live settings](config-files)
- C. [API reference](appendix-c-api.md)
- D. [Troubleshooting](appendix-d-troubleshooting.md)
- E. [Glossary](appendix-e-glossary.md)
- F. [Reference architecture for an enterprise AI platform](architecture/)
