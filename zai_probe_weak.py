import json
import os
import sys
import urllib.error
import urllib.request
import winreg

try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        KEY = winreg.QueryValueEx(key, "ZAI_API_KEY")[0]
except OSError:
    KEY = os.environ.get("ZAI_API_KEY")
if not KEY:
    sys.exit("ZAI_API_KEY not found")

URL = "https://api.z.ai/api/paas/v4/chat/completions"
prompt = open("experiment/prompts/review_v1.txt", encoding="utf-8-sig").read()
context = None
with open("experiment/runs/pilot-live-glm/smoke-rendered.jsonl", encoding="utf-8-sig") as stream:
    for line in stream:
        row = json.loads(line)
        if row["variant_id"] == "sql_p01:far:buggy":
            context = row["context"]

def probe(label, model, extra):
    payload = {"model": model,
               "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": context}],
               "max_tokens": 4096, "temperature": 0}
    payload.update(extra)
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
            choice = data["choices"][0]
            content = choice["message"].get("content") or ""
            stripped = content.strip()
            if stripped.startswith("```"):
                stripped = stripped[stripped.find("\n") + 1:]
                if stripped.rstrip().endswith("```"):
                    stripped = stripped.rstrip()[:-3]
            try:
                parsed = json.loads(stripped)
                verdict = "valid JSON, %d bugs" % len(parsed.get("bugs", []))
            except json.JSONDecodeError as decode_error:
                verdict = "INVALID JSON: %s" % str(decode_error)[:60]
            print(label, "-> 200 | finish:", choice.get("finish_reason"), "| reasoning:",
                  len(choice["message"].get("reasoning_content") or ""), "|", verdict)
    except urllib.error.HTTPError as error:
        print(label, "->", error.code, "|", error.read().decode("utf-8", "replace")[:300])
    except Exception as error:
        print(label, "->", type(error).__name__, str(error)[:200])

probe("glm-4.5-flash + thinking disabled", "glm-4.5-flash", {"thinking": {"type": "disabled"}})
probe("glm-4-32b-0414-128k plain        ", "glm-4-32b-0414-128k", {})
