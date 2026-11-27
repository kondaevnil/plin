import json
import os
import sys
import urllib.error
import urllib.request
import winreg

try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        KEY = winreg.QueryValueEx(key, "OPENCODE_API_KEY")[0]
except OSError:
    KEY = os.environ.get("OPENCODE_API_KEY")
if not KEY:
    sys.exit("OPENCODE_API_KEY not found")

URL = "https://opencode.ai/zen/v1/chat/completions"
payload = {"model": "gpt-5.4-nano",
           "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
           "max_completion_tokens": 4096, "temperature": 0, "reasoning_effort": "none"}
body = json.dumps(payload).encode()
request = urllib.request.Request(URL, data=body, headers={
    "Authorization": "Bearer " + KEY, "Content-Type": "application/json",
    "User-Agent": "evidence-relocation-experiment/0.1"})
try:
    with urllib.request.urlopen(request, timeout=180) as response:
        data = json.loads(response.read().decode("utf-8", "replace"))
        choice = data["choices"][0]
        print("-> 200 | finish:", choice.get("finish_reason"),
              "| content:", repr((choice["message"].get("content") or "")[:40]),
              "| usage:", data.get("usage"))
except urllib.error.HTTPError as error:
    print("->", error.code, "|", error.read().decode("utf-8", "replace")[:300])
except Exception as error:
    print("->", type(error).__name__, str(error)[:150])
