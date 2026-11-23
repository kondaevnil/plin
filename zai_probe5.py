import json
import sys
import urllib.error
import urllib.request
import winreg

try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        KEY = winreg.QueryValueEx(key, "ZAI_API_KEY")[0]
except OSError:
    KEY = sys.exit("key missing")

URL = "https://api.z.ai/api/paas/v4/chat/completions"
prompt = open("experiment/prompts/review_v1.txt", encoding="utf-8-sig").read()
context = None
with open("experiment/runs/pilot-live-glm/smoke-rendered.jsonl", encoding="utf-8-sig") as stream:
    for line in stream:
        row = json.loads(line)
        if row["variant_id"] == "sql_p01:far:buggy":
            context = row["context"]

payload = {"model": "glm-4.6",
           "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": context}],
           "max_tokens": 2048, "temperature": 0, "thinking": {"type": "disabled"}}
body = json.dumps(payload).encode()
request = urllib.request.Request(URL, data=body, headers={
    "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=300) as response:
    data = json.loads(response.read().decode("utf-8", "replace"))
content = data["choices"][0]["message"]["content"]
print("--- first 300 chars ---")
print(content[:300])
print("--- last 200 chars ---")
print(content[-200:])
