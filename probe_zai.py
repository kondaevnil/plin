import json
import os
import urllib.error
import urllib.request

os.environ["ZAI_API_KEY"] = "placeholder-probe"
from experiment.src.common import read_json, read_jsonl

prompt = open("experiment/prompts/review_v1.txt", encoding="utf-8-sig").read()
context = read_jsonl("experiment/runs/pilot-live-glm/smoke-rendered.jsonl")[0]["context"]
settings = read_json("experiment/configs/models-glm.json")["models"][0]["settings"]

def probe(label, payload):
    body = json.dumps(payload, sort_keys=True).encode()
    request = urllib.request.Request(
        "https://api.z.ai/api/paas/v4/chat/completions", data=body,
        headers={"Authorization": "Bearer placeholder-probe", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print(label, "->", response.status, response.read()[:200])
    except urllib.error.HTTPError as error:
        print(label, "->", error.code, "| body:", error.read().decode("utf-8", "replace")[:400])
    except Exception as error:
        print(label, "->", type(error).__name__, str(error)[:200])

base = {"model": "glm-5.3-flash", "messages": [{"role": "system", "content": "You are a static analyzer."},
        {"role": "user", "content": "def f():\n    return 1\n"}], "max_tokens": 64}
probe("A: minimal payload, no thinking", {**base, "temperature": 0})
probe("B: minimal + thinking disabled", {**base, "temperature": 0, "thinking": {"type": "disabled"}})
probe("C: full settings + thinking", {**base, "temperature": 0, "thinking": {"type": "enabled"}})
probe("D: model glm-5.3 minimal", {**base, "model": "glm-5.3", "temperature": 0})
