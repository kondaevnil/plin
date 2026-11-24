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

def probe(label, payload):
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
            choice = data["choices"][0]
            print(label, "-> 200 | finish:", choice.get("finish_reason"),
                  "| content:", repr((choice["message"].get("content") or "")[:60]))
    except urllib.error.HTTPError as error:
        print(label, "->", error.code, "|", error.read().decode("utf-8", "replace")[:250])
    except Exception as error:
        print(label, "->", type(error).__name__, str(error)[:150])

# 1: exact partner audit settings on glm-4.6 (would need zero code change)
probe("1 glm-4.6 partner audit settings", {
    "model": "glm-4.6",
    "messages": [{"role": "system", "content": "Return JSON only."},
                 {"role": "user", "content": "Reply with exactly: {\"ok\": true}"}],
    "reasoning_effort": "low", "max_completion_tokens": 2400,
    "response_format": {"type": "json_object"}})

# 2: benchmark settings shape for flash (reasoning_effort none + max_completion_tokens)
probe("2 flash reasoning_effort none + max_completion_tokens", {
    "model": "glm-4.5-flash",
    "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
    "reasoning_effort": "none", "max_completion_tokens": 512, "temperature": 0})

# 3: flash with max_tokens (current working shape) as fallback control
probe("3 flash max_tokens control", {
    "model": "glm-4.5-flash",
    "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
    "max_tokens": 512, "temperature": 0})
