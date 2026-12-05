#!/usr/bin/env python3
"""Run the benchmark (prediction task, topics v3) with Claude via the Claude Code CLI (subscription, no API key).

Same prompts as run_api.py (prompt_full: zero / base / fewshot). Isolation:
  claude -p from an empty dir, --tools "" (no tools), --safe-mode (no CLAUDE.md/plugins/hooks/skills),
  --strict-mcp-config (no MCP), --no-session-persistence, a short neutral --system-prompt replacing
  Claude Code's own, structured output via --json-schema. Any tool/web use in the result makes the run invalid.
Results are appended to runs.jsonl (provider "claude-cli"), so score_v1.py / tools/bootstrap.py score them.

Usage: python3 tools/predict_claude.py PAIR_ID A_SIDE COND [--model sonnet] [--effort medium] [--tag claude1]
Note: Claude (Opus) was annotator 1 for the answer key; Sonnet is a different model of the same family."""
import json, os, pathlib, subprocess, sys, time
B = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(B))
import run_api as R
from predict_codex import SCHEMA

SYSTEM = "You are a careful analyst. Answer the user's request directly."


def main():
    pair, a, cond = sys.argv[1:4]
    opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    model, effort, tag = opt("--model", "sonnet"), opt("--effort", "medium"), opt("--tag", "claude1")
    R.TOPICS = "v3"
    if "--pairs" in sys.argv: R.PAIRS_FILE = sys.argv[sys.argv.index("--pairs") + 1]  # e.g. pairs_v2.json
    if "--gold" in sys.argv: R.GOLD_FILE = sys.argv[sys.argv.index("--gold") + 1]     # few-shot examples
    os.chdir(B)
    it = R.load_item(pair, a)
    prompt = R.prompt_full(it, {"full": "zero"}.get(cond, cond))
    ids = [t["id"] for t in it["topics"]]
    d = B / "annot/predict_claude"; d.mkdir(exist_ok=True)
    log_p = d / f"{pair}__{a}-{it['b']}__{cond}__{model}.json"
    pathlib.Path("/tmp/codex_empty").mkdir(exist_ok=True)
    cmd = ["claude", "-p", "--model", model, "--tools", "", "--safe-mode", "--strict-mcp-config",
           "--no-session-persistence", "--system-prompt", SYSTEM, "--effort", effort,
           "--json-schema", json.dumps(SCHEMA), "--output-format", "json"]
    t0 = time.time()
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=1800, cwd="/tmp/codex_empty")
    dt = time.time() - t0
    log_p.write_text(r.stdout + "\n#STDERR\n" + r.stderr)
    probs, res = [], {}
    try:
        res = json.loads(r.stdout)
    except json.JSONDecodeError:
        probs.append("CLI output not JSON")
    pred = res.get("structured_output")
    content = json.dumps(pred) if pred is not None else res.get("result")
    if pred is None:
        pred = R.parse_json(res.get("result"))
    probs += R.validate(pred, ids)
    usage = res.get("usage") or {}
    stu = usage.get("server_tool_use") or {}
    if any(stu.get(k) for k in ("web_search_requests", "web_fetch_requests")) or res.get("num_turns", 1) > 2:
        probs.append(f"tool/web use: {stu} turns={res.get('num_turns')}")
    if r.returncode or res.get("is_error"): probs.append(f"claude exit {r.returncode} {res.get('subtype')}")
    full_model = next(iter(res.get("modelUsage") or {}), model)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "item_id": it["item_id"], "cond": cond, "tag": tag,
           "model": f"claude-cli/{full_model}", "provider": "claude-cli", "thinking": True, "effort": effort,
           "attempt": 1, "finish_reason": res.get("stop_reason"), "usage": usage, "seconds": round(dt, 1),
           "valid": not probs, "problems": probs, "prompt": prompt, "content": content,
           "reasoning_content": "[thinking not exposed by CLI]", "pred": pred,
           "raw_error": None if not probs else (r.stderr[-1500:] or res.get("result")), "topics": "v3",
           "request_params": {"model": full_model, "effort": effort, "system_prompt": SYSTEM,
                              "num_turns": res.get("num_turns")}}
    with open(B / R.OUT, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{it['item_id']} {cond} {full_model}: valid={rec['valid']} turns={res.get('num_turns')} "
          f"out_tokens={usage.get('output_tokens')} {rec['seconds']}s {probs[:3]}")


if __name__ == "__main__":
    main()
