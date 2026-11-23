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
context = read_context = None
with open("experiment/runs/pilot-live-glm/smoke-rendered.jsonl", encoding="utf-8-sig") as stream:
    for line in stream:
        row = json.loads(line)
        if row["variant_id"] == "sql_p01:far:buggy":
            context = row["context"]
if context is None:
    sys.exit("no context")

def probe(label, extra):
    payload = {"model": "glm-5.3",
               "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": context}],
               "max_tokens": 16384, "temperature": 0}
    payload.update(extra)
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
            choice = data["choices"][0]
            usage = data.get("usage", {})
            print(label, "-> 200 | finish:", choice.get("finish_reason"),
                  "| content chars:", len(choice["message"].get("content") or ""),
                  "| reasoning chars:", len(choice["message"].get("reasoning_content") or ""),
                  "| completion tokens:", usage.get("completion_tokens"))
    except urllib.error.HTTPError as error:
        print(label, "->", error.code, "|", error.read().decode("utf-8", "replace")[:300])
    except Exception as error:
        print(label, "->", type(error).__name__, str(error)[:200])

probe("A reasoning_effort low        ", {"reasoning_effort": "low"})
probe("B effort+thinking enabled    ", {"reasoning_effort": "low", "thinking": {"type": "enabled"}})
probe("C thinking type max          ", {"thinking": {"type": "max"}})
probe("D no field, 16384 budget     ", {})
