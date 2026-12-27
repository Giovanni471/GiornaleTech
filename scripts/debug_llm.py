"""Debug: ispeziona la risposta grezza del server LM Studio."""
import json

import requests

payload = {
    "model": "qwen/qwen4-35b-a3b",
    "messages": [
        {"role": "user", "content": 'Rispondi SOLO con un array JSON valido: [{"title": "t", "url": "https://x"}]'},
    ],
    "max_tokens": 500,
    "temperature": 0.3,
    "stream": False,
}
r = requests.post("http://localhost:1234/v1/chat/completions", json=payload, timeout=180)
print("status:", r.status_code)
d = r.json()
choice = d.get("choices", [{}])[0]
print("finish_reason:", choice.get("finish_reason"))
print("usage:", d.get("usage"))
msg = choice.get("message", {})
print("content repr:", repr(msg.get("content"))[:500])
print("chiavi message:", list(msg.keys()))
for k, v in msg.items():
    if k != "content":
        print(f"{k} repr:", repr(v)[:300])
