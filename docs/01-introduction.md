# 1. Introduction

> **In this chapter:** what an AI assistant on a website looks like inside, what this handbook helps you build,
> and how the AcmeAssist lab is organised.

## What a website assistant really is

From the outside, an assistant is a chat box. Inside, every question goes through four steps:

1. **Receive** the user's question, sent by your website.
2. **Retrieve** documents that might contain the answer, such as FAQs, policies or product sheets. This is
   called *retrieval-augmented generation* (RAG).
3. **Generate** an answer: the question and the retrieved documents go to a language model.
4. **Return** the answer to the browser.

Each step is a way in for an attacker:

- **Receive:** the question itself can be an attack.
- **Retrieve:** documents can be poisoned, or can belong to someone else.
- **Generate:** the model can be talked into producing harmful content.
- **Return:** the answer can carry hidden links that send data out of the browser.

A single filter on one step leaves the other three open.

## What you'll build

By the end of Part 2, your assistant will have six layers:

| Step | Control | It stops |
|---|---|---|
| 1 | Assistant behind your backend | Users choosing their own role, and stolen API keys |
| 2 | Input and output rails | Harmful requests and harmful answers |
| 3 | Access control at retrieval | Users reading documents above their level |
| 4 | Quarantine | Instructions hidden in third-party documents |
| 5 | Ingest scanning | Poisoned files reaching the knowledge base |
| 6 | Safe rendering | Answers that leak data through images or links |

## The lab: AcmeAssist

AcmeAssist is a small support assistant for a fictional company. Everything in it is synthetic. It has:

- **A chat API** (`/v1/chat/completions`), compatible with OpenAI's API, so any client or test tool can call it.
- **A demo page** (`/demo`) with a switch for each control, a scoreboard and a document library.
- **A document set** with three access levels (`public`, `internal`, `confidential`) and two trust levels
  (`trusted`, `untrusted`). Two documents are deliberately poisoned.
- **NVIDIA NeMo Guardrails** with the Nemotron Safety Guard model.
- **NVIDIA NeMo Retriever**, which extracts text, tables and images from documents and finds the relevant parts
  for each question.
- **An upload scanner** that checks every new document before it becomes searchable.
- **garak**, an open-source tool that attacks the assistant automatically.

All models run on NVIDIA's hosted API, so you don't need a GPU. Chapter 4 sets it up.

## How each chapter is organised

Each chapter in Part 2 covers one control in the same order:

1. **Why it matters:** the attack it stops, shown on the lab.
2. **How it works:** the idea, in plain terms.
3. **In the lab:** the exact file and function.
4. **In your app:** the steps and code to apply it.
5. **Check it works:** a test you can run in a minute.
6. **Common mistakes.**
7. **Checklist.**

## Ground rules

- **Use synthetic data in the lab.** Prompts go to NVIDIA's hosted models.
- **Never put the API key in a browser, a repository or a screenshot.** It lives in `.env`, which is git-ignored.
- **No single control is enough.** Each chapter ends by saying what its control does *not* cover.
