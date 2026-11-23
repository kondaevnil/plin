import os

os.environ["ZAI_API_KEY"] = "preflight-placeholder-not-a-real-key"
from experiment.src.common import read_json, read_jsonl
from experiment.src.run import prepare_jobs

rendered = read_jsonl("experiment/runs/pilot-v1/rendered.jsonl")
validation = read_jsonl("experiment/runs/pilot-v1/validation.jsonl")
config = read_json("experiment/configs/models-glm.json")
prompt = open("experiment/prompts/review_v1.txt", encoding="utf-8-sig").read()
jobs = prepare_jobs(rendered, validation, config, prompt, "live")
reserved = sum(job["reserved_cost"] for job in jobs)
per_model = {}
for job in jobs:
    per_model[job["model"]["model_id"]] = per_model.get(job["model"]["model_id"], 0.0) + job["reserved_cost"]
print("jobs prepared:", len(jobs), "(expect 480 = 240 contexts x 2 models)")
print("worst-case preflight total: $%.2f (ceiling $%.0f) -> passes: %s" % (
    reserved, config["max_cost_usd"], reserved <= config["max_cost_usd"]))
print("per model:", {k: round(v, 2) for k, v in per_model.items()})
expected = 240 * 8300 * 1.4 / 1e6 + 240 * 400 * 4.4 / 1e6 + 240 * 8300 * 0.15 / 1e6 + 240 * 400 * 0.5 / 1e6
print("realistic expected spend (no retries, ~400 output tokens): $%.2f" % expected)
