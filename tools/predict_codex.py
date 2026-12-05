#!/usr/bin/env python3
"""Run the benchmark (prediction task, topics v3) with Codex instead of an API model.

Same prompts as run_api.py (prompt_full: zero / base / fewshot). Isolation:
  codex exec from an empty dir, read-only sandbox, --ignore-user-config (no plugins), --ephemeral,
  web_search disabled, structured output schema. Any tool/search item in the JSON log makes the run invalid.
Results are appended to runs.jsonl in the same record format (provider "codex"), so score_v1.py scores them.

Usage: python3 tools/predict_codex.py PAIR_ID A_SIDE COND [--effort medium] [--tag codex1]
       COND = full | base | fewshot
Note: Codex was annotator 2 for the answer key (it saw both readouts then; here it sees only Side A,
and sessions keep no memory). Report its score with that footnote."""
import json, pathlib, subprocess, sys, time
B = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(B))
import run_api as R

MODEL = "gpt-6.1-sol"
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["per_topic", "b_additions"],
    "properties": {
        "per_topic": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["id", "label", "confidence"],
            "properties": {"id": {"type": "string"}, "label": {"type": "string", "enum": R.LABELS},
                           "confidence": {"type": "number"}}}},
        "b_additions": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["text", "confidence"],
            "properties": {"text": {"type": "string"}, "confidence": {"type": "number"}}}}}}
ALLOWED_ITEMS = {"agent_message", "reasoning"}


def main():
    pair, a, cond = sys.argv[1:4]
    effort = sys.argv[sys.argv.index("--effort") + 1] if "--effort" in sys.argv else "medium"
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "codex1"
    R.TOPICS = "v3"
    if "--pairs" in sys.argv: R.PAIRS_FILE = sys.argv[sys.argv.index("--pairs") + 1]  # e.g. pairs_v2.json
    if "--gold" in sys.argv: R.GOLD_FILE = sys.argv[sys.argv.index("--gold") + 1]     # few-shot examples
    import os; os.chdir(B)
    it = R.load_item(pair, a)
    prompt = R.prompt_full(it, {"full": "zero"}.get(cond, cond))
    ids = [t["id"] for t in it["topics"]]
    d = B / "annot/predict_codex"; d.mkdir(exist_ok=True)
    stem = f"{pair}__{a}-{it['b']}__{cond}"
    schema_p, out_p, log_p = d / "schema.json", d / f"{stem}.out.json", d / f"{stem}.jsonl"
    schema_p.write_text(json.dumps(SCHEMA))
    pathlib.Path("/tmp/codex_empty").mkdir(exist_ok=True)
    cmd = ["codex", "exec", "-m", MODEL, "--sandbox", "read-only", "--skip-git-repo-check", "--ignore-user-config",
           "--ephemeral", "-c", 'web_search="disabled"', "-c", f'model_reasoning_effort="{effort}"',
           "-C", "/tmp/codex_empty", "--output-schema", str(schema_p), "-o", str(out_p), "--json", "-"]
    out_p.unlink(missing_ok=True)
    t0 = time.time()
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=1800)
    dt = time.time() - t0
    log_p.write_text(r.stdout + "\n#STDERR\n" + r.stderr)
    items, reasoning, usage = [], [], None
    for line in r.stdout.splitlines():
        try: e = json.loads(line)
        except json.JSONDecodeError: continue
        if e.get("type") == "turn.completed": usage = e.get("usage")
        item = e.get("item") or {}
        if e.get("type") == "item.completed" and item:
            items.append(item.get("type"))
            if item.get("type") == "reasoning": reasoning.append(item.get("text", ""))
    content = out_p.read_text() if out_p.exists() else None
    pred = R.parse_json(content)
    probs = R.validate(pred, ids)
    bad = sorted(set(items) - ALLOWED_ITEMS)
    if bad: probs.append(f"tool/search items used: {bad}")
    if r.returncode: probs.append(f"codex exit {r.returncode}")
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "item_id": it["item_id"], "cond": cond, "tag": tag,
           "model": f"codex/{MODEL}", "provider": "codex", "thinking": True, "effort": effort, "attempt": 1,
           "finish_reason": "stop" if content else None, "usage": usage, "seconds": round(dt, 1),
           "valid": not probs, "problems": probs, "prompt": prompt, "content": content,
           "reasoning_content": "\n".join(reasoning) or "[reasoning hidden by provider]",
           "pred": pred, "raw_error": None if not r.returncode else r.stderr[-2000:], "topics": "v3",
           "request_params": {"model": MODEL, "reasoning_effort": effort, "item_types": items}}
    with open(B / R.OUT, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{it['item_id']} {cond}: valid={rec['valid']} items={dict((t, items.count(t)) for t in set(items))} "
          f"usage={usage} {rec['seconds']}s {probs[:3]}")


if __name__ == "__main__":
    main()
