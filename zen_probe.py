"""Probe the OpenCode Zen free models: run in a session where OPENCODE_API_KEY is set."""
import json
import os
import sys
import urllib.error
import urllib.request

KEY = os.environ.get("OPENCODE_API_KEY")
if not KEY:
    sys.exit("Set OPENCODE_API_KEY first (user level: [Environment]::SetEnvironmentVariable('OPENCODE_API_KEY', '<key>', 'User'))")

URL = "https://opencode.ai/zen/v1/chat/completions"
prompt = open("experiment/prompts/review_v1.txt", encoding="utf-8-sig").read()
context = None
with open("experiment/runs/pilot-live-glm/smoke-rendered.jsonl", encoding="utf-8-sig") as stream:
    for line in stream:
        row = json.loads(line)
        if row["variant_id"] == "sql_p01:far:buggy":
            context = row["context"]

models = ["deepseek-v4.1-flash-free", "mimo-v2.6-flash-free", "hy4-flash-free",
          "flint-40b-free", "beam-free", "tidepool-alpha-free"]
for model in models:
    payload = {"model": model,
               "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": context}],
               "max_tokens": 4096, "temperature": 0}
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json",
        "User-Agent": "evidence-relocation-experiment/0.1 (research script)",
        "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
            choice = data["choices"][0]
            content = (choice["message"].get("content") or "").strip()
            if content.startswith("```"):
                content = content[content.find("\n") + 1:]
                if content.rstrip().endswith("```"):
                    content = content.rstrip()[:-3]
            try:
                parsed = json.loads(content)
                verdict = "valid JSON, %d bugs" % len(parsed.get("bugs", []))
            except json.JSONDecodeError as decode_error:
                verdict = "INVALID JSON (%s)" % str(decode_error)[:50]
            print(model, "-> 200 | finish:", choice.get("finish_reason"), "|", verdict)
    except urllib.error.HTTPError as error:
        print(model, "->", error.code, "|", error.read().decode("utf-8", "replace")[:200])
    except Exception as error:
        print(model, "->", type(error).__name__, str(error)[:150])
