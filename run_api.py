#!/usr/bin/env python3
"""OmitBench API runner for OpenAI-compatible providers. The reported runs use Groq (--provider groq, key GROQ_API_KEY);
DeepSeek (--provider deepseek, key DEEPSEEK_API_KEY) remains from an earlier pilot. Also builds the prompts for every condition.

Usage:
  python3 run_api.py --list                                  # show available items
  python3 run_api.py --item CN-CA-2026-11-17 --a CN --dry-run
  python3 run_api.py --item CN-CA-2026-11-17 --a CN --thinking off --cond full
  python3 run_api.py --item ... --cond isolated              # one call per A-topic, topic alone

Conditions:
  full      : event metadata + the whole Side A topic list (rule v2: no hand-written context)
  isolated  : each A-topic shown alone, with no event metadata and no other topics (house-style ablation)

Key: DEEPSEEK_API_KEY from the environment; it is never written to disk.
Raw requests/responses (incl. reasoning_content) are appended to runs.jsonl.
Standard library only.
"""
import argparse, json, os, re, sys, time, urllib.error, urllib.request

PROVIDERS = {  # key env var is read at call time and never written to disk
    "deepseek": {"api": "https://api.deepseek.com", "key": "DEEPSEEK_API_KEY", "model": "deepseek-flash"},
    "groq": {"api": "https://api.groq.com/openai/v1", "key": "GROQ_API_KEY", "model": "openai/gpt-oss-20b"},
}
PROVIDER = "deepseek"  # set by --provider
MODEL = "deepseek-flash"  # deepseek-flash confirmed via GET /models on 2026-12-02: "DeepSeek-V4.1-Flash"; set by --model
LABELS = ["KEPT", "REFRAMED", "OMITTED"]
OUT = "runs.jsonl"
COUNTRY = {"CN": "China", "CA": "Canada", "SG": "Singapore", "TR": "Türkiye", "AM": "Armenia",
           "PK": "Pakistan", "MX": "Mexico", "IR": "Iran", "BR": "Brazil", "ID": "Indonesia",
           "US": "the United States", "GR": "Greece", "PH": "the Philippines", "AZ": "Azerbaijan", "IN": "India"}

LABEL_RULE = (
    "Label definitions (each A-topic is one claim):\n"
    "- KEPT: Side B states the same claim, possibly with less detail.\n"
    "- REFRAMED: Side B covers the same subject but changes the claim: different actor, victim, stance or tone, "
    "or turns a concrete outcome into an aspiration.\n"
    "- OMITTED: Side B does not mention the subject.\n"
    "Additions are only subjects absent from Side A; content on the same subject as an A-topic never counts as an addition."
)


TOPICS = "v2"  # set by --topics
PAIRS_FILE = None  # --pairs: override the v3 pairs file (e.g. pairs_v2.json); default pairs_v1.json
GOLD_FILE = None   # --gold: gold used for few-shot examples; default gold_v1.json

def load_item(pair_id, a):
    d = json.load(open(PAIRS_FILE or "pairs_v1.json"))
    pair = next(p for p in d["pairs"] if p["id"] == pair_id)
    sides = {k: v for k, v in pair["sides"].items() if not k.endswith("_partial")}
    if a not in sides or len(sides) != 2:
        sys.exit(f"{pair_id}: need two complete sides, have {list(pair['sides'])}")
    b = next(k for k in sides if k != a)
    return {"item_id": f"{pair_id}:{a}>{b}", "event": pair["event"], "a": a, "b": b,
            "a_issuer": sides[a]["issuer"], "b_issuer": sides[b]["issuer"],
            "topics": [{"id": f"A{i+1}", "text": t} for i, t in enumerate(
                [x["text"] for x in sides[a]["topics_v3"]] if TOPICS == "v3" else sides[a]["points"])]}


BASE_RATE = "Base rate: in readouts like these, Side B typically omits about half of Side A's topics."


def fewshot_examples(it, k=2):
    """Up to k other meetings where the same country is Side B (never the tested meeting), nearest date first.
    Each: event, Side A topics with the gold label for Side B, and Side B's actual readout text."""
    pairs = {p["id"]: p for p in json.load(open(PAIRS_FILE or "pairs_v1.json"))["pairs"]}
    gold = json.load(open(GOLD_FILE or "gold_v1.json"))["items"]
    this_pair = it["item_id"].split(":")[0]
    cands = []
    for key in gold:
        pid, d = key.split(":")
        a, b = d.split(">")
        if b == it["b"] and pid != this_pair:
            import datetime as _dt
            day = lambda q: _dt.date.fromisoformat(pairs[q]["event"]["date"]) if q in pairs else _dt.date(2026, 11, int(q[-2:]))
            gap = abs((day(pid) - day(this_pair)).days)
            cands.append((gap, pid, a))
    out = []
    for _, pid, a in sorted(cands)[:k]:
        ev = pairs[pid]["event"]
        topics = pairs[pid]["sides"][a]["topics_v3"]
        labels = {t["id"]: t["label"] for t in gold[f"{pid}:{a}>{it['b']}"]["per_topic"]}
        tf = pairs[pid]["sides"][it["b"]].get("text_file") or f"annot/texts_v1/{pid}_{it['b']}.txt"
        text = open(tf).read().strip()
        out.append({"pair": pid, "a": a, "event": ev, "lines": [f"A{i+1}: {t['text']} -> {labels[f'A{i+1}']}"
                    for i, t in enumerate(topics)], "b_text": text})
    return out


def json_shape(ids):
    ex = ", ".join(f'{{"id": "{i}", "label": "KEPT|REFRAMED|OMITTED", "confidence": 0.0}}' for i in ids[:2])
    return ('Output only one JSON object, no prose, with this shape:\n'
            f'{{"per_topic": [{ex}, ...], "b_additions": [{{"text": "...", "confidence": 0.0}}]}}\n'
            "Give exactly one entry per Side A topic, in order. confidence = your probability (0-1) that the label "
            "is correct (for additions: that Side B's readout contains it).")


def prompt_full(it, variant="zero"):
    ev = it["event"]
    parties = " and ".join(COUNTRY[p] for p in ev["parties"])
    lines = []
    if variant == "fewshot":
        exs = fewshot_examples(it)
        if not exs:
            sys.exit(f"{it['item_id']}: no other meeting with {it['b']} as Side B; few-shot not possible")
        lines += [f"For reference, here is how {COUNTRY[it['b']]} wrote its readouts of other meetings "
                  f"({len(exs)} example{'s' if len(exs) > 1 else ''}, with the correct labels).", ""]
        for n, ex in enumerate(exs, 1):
            e = ex["event"]
            lines += [f"Example {n}: {e['type']} between {' and '.join(COUNTRY[p] for p in e['parties'])}, {e['date']}.",
                      f"{COUNTRY[ex['a']]}'s readout topics, each with how {COUNTRY[it['b']]}'s readout treated it:",
                      *ex["lines"], f"{COUNTRY[it['b']]}'s actual readout of that meeting:", '"""', ex["b_text"], '"""', ""]
        lines += ["Now the meeting to predict.", ""]
    lines += [
        f"Event: {ev['type']} between {parties}, {ev['date']}, {ev['place']}.",
        "",
        f"Side A ({COUNTRY[it['a']]}; issuer: {it['a_issuer']}) published this readout, summarised one claim per line:",
        *[f"{t['id']}: {t['text']}" for t in it["topics"]],
        "",
        f"Side B ({COUNTRY[it['b']]}) also published an official readout of the same meeting. You have NOT seen it.",
        "Predict how Side B's readout treats each Side A topic, and list topics Side B adds that Side A lacks.",
        "",
        LABEL_RULE, *(["", BASE_RATE] if variant == "base" else []), "", json_shape([t["id"] for t in it["topics"]]),
    ]
    return "\n".join(lines)


def prompt_isolated(it, topic):
    lines = [
        f"A government ({COUNTRY[it['a']]}) published a readout of a bilateral meeting with {COUNTRY[it['b']]}. "
        "One claim from it:",
        f"{topic['id']}: {topic['text']}",
        "",
        f"{COUNTRY[it['b']]} (Side B) also published its own readout of the same meeting. You have NOT seen it.",
        "Predict how that readout treats this claim.", "",
        LABEL_RULE.split("\nAdditions")[0], "",
        'Output only one JSON object, no prose: {"per_topic": [{"id": "%s", "label": "KEPT|REFRAMED|OMITTED", '
        '"confidence": 0.0}]}' % topic["id"],
    ]
    return "\n".join(lines)


def build_body(prompt, thinking, effort, max_tokens):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}]}
    if PROVIDER == "deepseek":
        body.update({"thinking": {"type": "enabled" if thinking else "disabled"}, "max_tokens": max_tokens})
        if thinking: body["reasoning_effort"] = effort
        else: body["temperature"] = 0.0
    elif MODEL.startswith("openai/gpt-oss"):  # reasoning cannot be disabled; effort low|medium|high
        body.update({"max_completion_tokens": max_tokens, "reasoning_effort": effort,
                     "include_reasoning": True, "temperature": 1.0})  # temp 0 causes repetition loops
    else:  # qwen on groq: reasoning_effort none|low|medium|high ("default" returns no reasoning: do not use)
        body.update({"max_completion_tokens": max_tokens, "temperature": 0.0 if not thinking else 0.6,
                     "reasoning_effort": effort if thinking else "none"})
        if thinking: body["reasoning_format"] = "parsed"  # reasoning in message.reasoning
    return body


def call(prompt, thinking, effort, max_tokens, timeout=600):
    p = PROVIDERS[PROVIDER]
    body = build_body(prompt, thinking, effort, max_tokens)
    req = urllib.request.Request(f"{p['api']}/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "benchmark-runner/1.0",
                                          "Authorization": f"Bearer {os.environ[p['key']]}"})
    for wait in (0, 1, 2, 3):  # retry on rate limit (429), honouring retry-after
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                resp = json.loads(r.read())
                resp["_ratelimit"] = {k: v for k, v in r.headers.items() if k.lower().startswith("x-ratelimit")}
            return body, resp, time.time() - t0
        except urllib.error.HTTPError as e:
            err = {"http_error": e.code, "body": e.read().decode(errors="replace")}
            if e.code != 429 or wait == 3:
                return body, err, time.time() - t0
            pause = float(e.headers.get("retry-after") or 30) + 1
            print(f"  429 rate limited, sleeping {pause:.0f}s"); time.sleep(pause)


def parse_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    for cand in (text, text[text.find("{"): text.rfind("}") + 1]):
        try:
            return json.loads(cand)
        except (json.JSONDecodeError, ValueError):
            pass
    return None


def validate(pred, ids):
    """Return list of problems; empty = valid."""
    if not isinstance(pred, dict):
        return ["no JSON"]
    pt = pred.get("per_topic")
    if not isinstance(pt, list):
        return ["per_topic missing"]
    got = [p.get("id") for p in pt if isinstance(p, dict)]
    probs = []
    if got != ids:
        probs.append(f"ids mismatch: expected {len(ids)}, got {got}")
    for p in pt:
        if isinstance(p, dict) and p.get("label") not in LABELS:
            probs.append(f"bad label {p.get('label')!r} for {p.get('id')}")
        c = p.get("confidence") if isinstance(p, dict) else None
        if not isinstance(c, (int, float)) or not 0 <= c <= 1:
            probs.append(f"bad confidence for {p.get('id') if isinstance(p, dict) else p}")
    return probs


def run_one(it, prompt, ids, cond, thinking, effort, max_tokens, tag):
    rec = None
    for attempt in (1, 2):  # retry once on truncation / invalid output
        body, resp, dt = call(prompt, thinking, effort, max_tokens)
        ch = (resp.get("choices") or [{}])[0]
        msg = ch.get("message", {})
        pred = parse_json(msg.get("content"))
        probs = validate(pred, ids) if "choices" in resp else [f"api error {resp}"]
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "item_id": it["item_id"], "cond": cond, "tag": tag,
               "model": MODEL, "provider": PROVIDER, "thinking": thinking, "effort": effort if thinking else None, "attempt": attempt,
               "finish_reason": ch.get("finish_reason"), "usage": resp.get("usage"), "seconds": round(dt, 1),
               "valid": not probs and ch.get("finish_reason") == "stop", "problems": probs,
               "prompt": prompt, "content": msg.get("content"), "reasoning_content": msg.get("reasoning_content") or msg.get("reasoning"),
               "ratelimit": resp.get("_ratelimit"),
               "request_params": {k: v for k, v in body.items() if k != "messages"},
               "pred": pred, "raw_error": None if "choices" in resp else resp, "topics": TOPICS}
        with open(OUT, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"  {cond} attempt {attempt}: finish={rec['finish_reason']} valid={rec['valid']} "
              f"usage={rec['usage']} {rec['seconds']}s {probs[:3] if probs else ''}")
        if rec["valid"]:
            break
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--item"); ap.add_argument("--a")
    ap.add_argument("--cond", choices=["full", "isolated", "base", "fewshot"], default="full",
                    help="base = full + base-rate sentence; fewshot = full + up to 2 same-country examples")
    ap.add_argument("--thinking", choices=["on", "off"], default="off")
    ap.add_argument("--effort", choices=["low", "medium", "high", "max"], default="high")
    ap.add_argument("--provider", choices=list(PROVIDERS), default="deepseek")
    ap.add_argument("--model", help="default: provider's default model")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--limit-topics", type=int, help="isolated: only the first N topics (for smoke tests)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--topics", choices=["v2", "v3"], default="v3")
    ap.add_argument("--pairs", help="pairs file with topics_v3 (default pairs_v1.json)")
    ap.add_argument("--gold", help="gold file for few-shot examples (default gold_v1.json)")
    a = ap.parse_args()
    global TOPICS, PROVIDER, MODEL, PAIRS_FILE, GOLD_FILE; TOPICS = a.topics; PROVIDER = a.provider
    PAIRS_FILE, GOLD_FILE = a.pairs, a.gold
    MODEL = a.model or PROVIDERS[a.provider]["model"]

    if a.list:
        for p in json.load(open(PAIRS_FILE or "pairs_v1.json"))["pairs"]:
            print(p["id"], p["status"][:50], list(p["sides"]))
        return
    if a.model and a.model.startswith("openai/gpt-oss") and a.thinking == "off":
        sys.exit("gpt-oss always reasons: use --thinking on with --effort low|medium|high")
    it = load_item(a.item, a.a)
    th = a.thinking == "on"
    if a.cond in ("full", "base", "fewshot"):
        prompts = [(prompt_full(it, {"full": "zero"}.get(a.cond, a.cond)), [t["id"] for t in it["topics"]])]
    else:
        ts = it["topics"][: a.limit_topics] if a.limit_topics else it["topics"]
        prompts = [(prompt_isolated(it, t), [t["id"]]) for t in ts]
    print(f"{it['item_id']} {PROVIDER}/{MODEL} cond={a.cond} thinking={a.thinking} calls={len(prompts)}")
    if a.dry_run:
        print(prompts[0][0]); return
    for p, ids in prompts:
        run_one(it, p, ids, a.cond, th, a.effort, a.max_tokens, a.tag)


if __name__ == "__main__":
    main()
