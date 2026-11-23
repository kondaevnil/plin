"""Diagnose the z.ai 400: run in the SAME session where ZAI_API_KEY is set.

Tries four payload shapes and prints the server's own error message."""
import json
import os
import sys
import urllib.error
import urllib.request

KEY = os.environ.get("ZAI_API_KEY")
if not KEY:
    sys.exit("Set ZAI_API_KEY first: $env:ZAI_API_KEY = '...'")

URL = "https://api.z.ai/api/paas/v4/chat/completions"


def probe(label, payload):
    body = json.dumps(payload).encode()
    request = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            text = response.read().decode("utf-8", "replace")
            print(label, "-> 200 |", text[:260])
    except urllib.error.HTTPError as error:
        print(label, "->", error.code, "|", error.read().decode("utf-8", "replace")[:400])
    except Exception as error:
        print(label, "->", type(error).__name__, str(error)[:200])


minimal = {"model": "glm-5.3-flash",
           "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
           "max_tokens": 16, "temperature": 0}
probe("1 minimal glm-5.3-flash", minimal)
probe("2 minimal + thinking disabled", {**minimal, "thinking": {"type": "disabled"}})
probe("3 glm-5.3 minimal", {**minimal, "model": "glm-5.3"})
probe("4 glm-5.3 + thinking disabled", {**minimal, "model": "glm-5.3", "thinking": {"type": "disabled"}})
probe("5 glm-5.3 full runner settings", {**minimal, "model": "glm-5.3", "max_tokens": 2048,
                                        "temperature": 0, "thinking": {"type": "disabled"}})
