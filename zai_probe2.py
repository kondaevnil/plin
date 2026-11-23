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
    sys.exit("ZAI_API_KEY not found in registry or environment")

URL = "https://api.z.ai/api/paas/v4/chat/completions"


def probe(label, payload):
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            text = response.read().decode("utf-8", "replace")
            data = json.loads(text)
            choice = data["choices"][0]
            print(label, "-> 200 | finish:", choice.get("finish_reason"), "| content:",
                  repr(choice["message"].get("content"))[:80], "| reasoning len:",
                  len(choice["message"].get("reasoning_content") or ""))
    except urllib.error.HTTPError as error:
        print(label, "->", error.code, "|", error.read().decode("utf-8", "replace")[:300])
    except Exception as error:
        print(label, "->", type(error).__name__, str(error)[:200])


minimal = {"model": "glm-5.3-flash",
           "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
           "max_tokens": 4096, "temperature": 0}
probe("1 flash no thinking field", minimal)
probe("2 flash thinking low", {**minimal, "thinking": {"type": "low"}})
probe("3 glm-5.3 no thinking field", {**minimal, "model": "glm-5.3"})
probe("4 glm-5.3 thinking low", {**minimal, "model": "glm-5.3", "thinking": {"type": "low"}})
probe("5 glm-5.3 thinking enabled", {**minimal, "model": "glm-5.3", "thinking": {"type": "enabled"}})
