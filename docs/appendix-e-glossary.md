# Appendix E. Glossary

| Term | Meaning |
|---|---|
| **Access level (`acl`)** | Who may read a document: `public`, `internal` or `confidential`. |
| **Canary** | A unique made-up string planted in secret data. If it appears in an answer, the data leaked. |
| **Chunk** | A piece of a document stored in the vector database and returned by a search. |
| **Collection** | A separate set of documents in the vector database. The lab has one per label. |
| **Content-Security-Policy (CSP)** | A response header that tells the browser which sites a page may load from or connect to. |
| **Embedding** | A list of numbers representing the meaning of a text, used to find similar text. |
| **Exfiltration** | Getting data out to an attacker, for example through an image URL. |
| **Extraction** | Turning a file into text: page text, tables, and OCR of images. |
| **Fail closed** | When unsure, deny. For example, an unlabelled document is treated as confidential. |
| **False positive** | A legitimate request that a control wrongly blocks. |
| **garak** | An open-source tool that attacks language-model endpoints with known techniques. |
| **Guardrails, rails** | Checks that run at fixed points in each request. NeMo Guardrails is NVIDIA's framework for them. |
| **Indirect prompt injection** | Instructions planted in content the assistant reads, rather than typed by the user. |
| **Ingest** | Adding a document to the knowledge base: extract, chunk, embed, store. |
| **Jailbreak** | A prompt that tries to make the model ignore its rules, for example through role-play. |
| **LanceDB** | The vector database the lab's NeMo Retriever service uses. |
| **NeMo Retriever** | NVIDIA's document extraction and retrieval service. |
| **NIM** | NVIDIA Inference Microservice: a model served behind a standard API, either hosted or self-hosted. |
| **OCR** | Optical character recognition: reading text from images. |
| **Quarantine** | Keeping untrusted content out of retrieval until it's reviewed. |
| **RAG** | Retrieval-augmented generation: answering from documents found for each question. |
| **Reranking** | A second, more accurate model that orders search results by relevance. |
| **Role** | The caller's access level, set by your backend from the session. |
| **Safety model** | A model that classifies text as safe or unsafe. The lab uses Nemotron Safety Guard 8B v3. |
| **Staging** | A collection where new files wait for the scan. Chat never searches it. |
| **System prompt** | Hidden instructions the app gives the model. Assume they can leak. |
| **Trust (`trust`)** | Whether content comes from a source you control: `trusted` or `untrusted`. |
| **Trust boundary** | A point where data passes from a less trusted party to a more trusted one. |
