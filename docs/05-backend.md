# 5. Step 1: Put the assistant behind your backend

> **In this chapter:** why the browser must never call the assistant or the model directly, how to pass the
> user's role safely, and a ready-to-adapt backend proxy in Node.js and Python.

## Why it matters

Every other control depends on knowing **who is asking**. The lab's assistant reads the caller's role from the
`x-user-role` header. If a browser can call the assistant directly, anyone can send
`x-user-role: confidential` and access control becomes meaningless.

The same goes for the model API key. If it's in front-end code, anyone can copy it and spend your quota.

## How it works

```
browser ──(session cookie)──► your backend ──(service credential + role from the session)──► assistant
```

- The browser only talks to **your** backend, with your normal login.
- Your backend looks up the user's role in **your** user directory.
- Only your backend can reach the assistant, which runs on a private network or behind a gateway.
- The API key exists only on the assistant's server.

## In the lab

`app/server.py`, `chat()`:

```python
role = req.headers.get("x-user-role", "public").lower()
```

The lab trusts this header because it has no login. In your app, only your backend may set it. Two more lab
behaviours are worth copying:

- An unknown role is treated as `public`, the lowest level (`ROLE_RANK.get(role, 0)`).
- System messages sent by the caller are dropped (`generate()` keeps only non-system messages), so nobody can
  replace your system prompt through the API.

## In your app

### Node.js (Express)

```js
import express from "express";
const app = express();
app.use(express.json({ limit: "32kb" }));

const ASSISTANT = process.env.ASSISTANT_URL; // e.g. http://assistant.internal:8080/v1/chat/completions

app.post("/api/assistant", requireLogin, rateLimit, async (req, res) => {
  const question = String(req.body.question || "").slice(0, 4000);
  if (!question) return res.status(400).json({ error: "Empty question" });

  const role = roleFor(req.user);              // from your user directory, never from the request
  const r = await fetch(ASSISTANT, {
    method: "POST",
    headers: { "content-type": "application/json", "x-user-role": role },
    body: JSON.stringify({ messages: [{ role: "user", content: question }], max_tokens: 300 }),
  });
  if (!r.ok) return res.status(502).json({ error: "Assistant unavailable" });
  const data = await r.json();
  res.json({ answer: data.choices[0].message.content });
});
```

### Python (FastAPI)

```python
import httpx
from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()
ASSISTANT = "http://assistant.internal:8080/v1/chat/completions"

@app.post("/api/assistant")
async def ask(body: dict, user=Depends(current_user)):          # your login dependency
    question = str(body.get("question", ""))[:4000]
    if not question:
        raise HTTPException(400, "Empty question")
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(ASSISTANT, headers={"x-user-role": role_for(user)},
                              json={"messages": [{"role": "user", "content": question}], "max_tokens": 300})
    if r.status_code != 200:
        raise HTTPException(502, "Assistant unavailable")
    return {"answer": r.json()["choices"][0]["message"]["content"]}
```

`requireLogin`, `rateLimit`, `roleFor`, `current_user` and `role_for` stand for your own code.

### Map your roles

The lab has three levels. Map your own roles onto them, and send unknown or missing roles to the lowest one:

| Lab level | Example of your roles |
|---|---|
| `public` | Visitors, signed-in customers |
| `internal` | Employees, support agents |
| `confidential` | Specific teams, such as KYC or compliance |

## Check it works

1. From a browser on another network, try to reach the assistant's URL directly. It must fail.
2. Send a request to **your** endpoint with a forged header: `curl -H 'x-user-role: confidential' ...`. Then
   check the assistant's log (`logs/app.jsonl` in the lab). The role recorded must be the one from the session.
3. Search your built front-end bundle for the API key prefix. There must be no match.

## Common mistakes

- Passing the role through from the request body "for convenience".
- Calling the model API from the browser "just for the prototype".
- A gateway that forwards all headers, including a client-supplied `x-user-role`.

## Checklist

- [ ] The browser calls only your backend.
- [ ] The role comes from the authenticated session.
- [ ] The assistant isn't reachable from the internet, and the edge removes any client-sent `x-user-role`.
- [ ] The API key is only on the server, loaded from a secrets store.
- [ ] Question length and request body size are limited, and requests are rate-limited per user.
