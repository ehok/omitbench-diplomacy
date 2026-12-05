#!/usr/bin/env python3
"""Build the static OmitBench site in docs/ (GitHub Pages, or any static host / custom subdomain).

Writes:
  docs/data.js            answer keys (sets v1, v2), topic texts and the reference models' zero-shot predictions
  docs/prompts.jsonl      zero-shot prompt for every direction (what to feed a model)
  docs/submission_example.json   a valid submission (one reference model) to show the format
docs/index.html and docs/score.js are hand-written; scoring happens entirely in the browser.
Usage: python3 tools/build_site.py"""
import json, pathlib, sys
B = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(B))
import run_api as R

D = B / "docs"; D.mkdir(exist_ok=True)
SETS = [("v1", "pairs_v1.json", "gold_v1.json"), ("v2", "pairs_v2.json", "gold_v2.json")]
EXCLUDED = {"CN-CA-2026-11-17:CN>CA": "first answer key written after model outputs were seen"}
CONTROL_PREFIX = "AM-AZ-"
REF_TAGS = {"groq2", "codex1", "claude1", "groq_v4", "codex_v4", "claude_v4"}
NAMES = {"openai/gpt-oss-20b": "gpt-oss-20b", "openai/gpt-oss-120b": "gpt-oss-120b",
         "qwen/qwen3.8-27b": "qwen3.8-27b (thinking off)", "codex/gpt-6.1-sol": "OpenAI gpt-6.1-sol",
         "claude-cli/claude-sonnet-5-5": "Claude Sonnet 5.5"}

directions, prompts = [], []
R.TOPICS = "v3"
for set_name, pf, gf in SETS:
    pairs = {p["id"]: p for p in json.load(open(B / pf))["pairs"]}
    gold = json.load(open(B / gf))["items"]
    R.PAIRS_FILE, R.GOLD_FILE = str(B / pf), str(B / gf)
    for key, item in gold.items():
        pid, d = key.split(":"); a, b = d.split(">")
        topics = pairs[pid]["sides"][a]["topics_v3"]
        group = "excluded" if key in EXCLUDED else "control" if key.startswith(CONTROL_PREFIX) else set_name
        directions.append({"key": key, "set": set_name, "group": group, "a": a, "b": b,
                           "date": pairs[pid]["event"]["date"],
                           "topics": [{"id": t["id"], "text": tt["text"], "label": t["label"], "ambiguous": t["ambiguous"]}
                                      for t, tt in zip(item["per_topic"], topics)]})
        import os; cwd = os.getcwd(); os.chdir(B)
        it = R.load_item(pid, a)
        prompts.append({"item_id": key, "set": set_name, "group": group,
                        "topic_ids": [t["id"] for t in it["topics"]], "prompt": R.prompt_full(it, "zero")})
        os.chdir(cwd)

keys = {d["key"] for d in directions}
refs = {}
for line in open(B / "runs.jsonl"):
    r = json.loads(line)
    if r.get("tag") not in REF_TAGS or not r["valid"] or r["cond"] != "full" or r["item_id"] not in keys: continue
    if r["model"] not in NAMES: continue
    if r["thinking"] and not r.get("reasoning_content"): continue
    if r["model"].startswith("qwen/") and r["thinking"]: continue
    refs.setdefault(NAMES[r["model"]], {})[r["item_id"]] = [
        {"id": p["id"], "label": p["label"], "confidence": p["confidence"]} for p in r["pred"]["per_topic"]]
for m, preds in refs.items():
    missing = keys - set(preds)
    assert not missing, (m, missing)

data = {"directions": directions, "excluded": EXCLUDED, "reference": refs,
        "notes": {"control": "Armenia-Azerbaijan: the two readouts are word-for-word identical (all topics KEPT)."}}
(D / "data.js").write_text("window.OMITBENCH = " + json.dumps(data, ensure_ascii=False) + ";\n")
with open(D / "prompts.jsonl", "w") as f:
    for p in prompts: f.write(json.dumps(p, ensure_ascii=False) + "\n")
ex = "OpenAI gpt-6.1-sol"
(D / "submission_example.json").write_text(json.dumps({"model": ex + " (example)", "predictions": refs[ex]}, ensure_ascii=False, indent=1))
print(f"docs/: {len(directions)} directions, {sum(len(d['topics']) for d in directions)} topics, "
      f"{len(prompts)} prompts, reference models: {sorted(refs)}")
