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
for model in ("glm-4.5-flash", "glm-4-32b-0414-128k"):
    payload = {"model": model,
               "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
               "max_tokens": 2048, "temperature": 0, "reasoning_effort": "none"}
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
            choice = data["choices"][0]
            print(model, "-> 200 | finish:", choice.get("finish_reason"),
                  "| content:", repr((choice["message"].get("content") or "")[:40]))
    except urllib.error.HTTPError as error:
        print(model, "->", error.code, "|", error.read().decode("utf-8", "replace")[:250])
    except Exception as error:
        print(model, "->", type(error).__name__, str(error)[:150])
