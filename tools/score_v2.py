#!/usr/bin/env python3
"""Score the v4 (new, mostly tense) meetings against gold_v2.json.

Views: ALL 12 directions; TENSE = without the AM-AZ low-divergence control; CONTROL = AM-AZ only.
Main metric: coverage skill = (balanced accuracy - 0.5) / 0.5 (constant or random guessing = 0), with a 95% range
from a cluster bootstrap over directions. Also: omitted caught, covered correct, Brier on P(OMITTED), REFRAMED recall.
Runs: tags groq_v4, codex_v4, claude_v4 (latest valid run per model and direction).
Usage: python3 tools/score_v2.py [--per-meeting]"""
import json, random, sys, collections
G = json.load(open("gold_v2.json"))["items"]
TAGS = {"groq_v4", "codex_v4", "claude_v4"}
CONTROL = {k for k in G if k.startswith("AM-AZ")}
runs = collections.defaultdict(dict)
for line in open("runs.jsonl"):
    r = json.loads(line)
    if r.get("tag") not in TAGS or not r["valid"] or r["item_id"] not in G or r["cond"] != "full": continue
    if r["thinking"] and not r.get("reasoning_content"): continue
    runs[r["model"].split("/")[-1]][r["item_id"]] = {p["id"]: (p["label"], p["confidence"]) for p in r["pred"]["per_topic"]}

def cnt(by, d):
    c = collections.Counter()
    for t in G[d]["per_topic"]:
        l, cf = by[d][t["id"]]; om = t["label"] == "OMITTED"; pom = l == "OMITTED"
        c["om_hit" if om else "cov_hit"] += om == pom; c["om_n" if om else "cov_n"] += 1
        c["brier"] += ((cf if pom else (1 - cf) / 2) - om) ** 2; c["n"] += 1
        if t["label"] == "REFRAMED": c["rf_n"] += 1; c["rf_hit"] += l == "REFRAMED"
    return c

def skill(c):
    parts = [c["cov_hit"] / c["cov_n"]] if c["cov_n"] else []
    parts += [c["om_hit"] / c["om_n"]] if c["om_n"] else []
    return 2 * sum(parts) / len(parts) - 1

order = ["gpt-oss-20b", "gpt-oss-120b", "qwen3.8-27b", "gpt-6.1-sol", "claude-sonnet-5-5"]
for view, dirs in [("ALL", sorted(G)), ("TENSE (no AM-AZ control)", sorted(set(G) - CONTROL)), ("CONTROL AM-AZ", sorted(CONTROL))]:
    n_top = sum(len(G[d]["per_topic"]) for d in dirs)
    gl = collections.Counter(t["label"] for d in dirs for t in G[d]["per_topic"])
    print(f"\n== {view}: {len(dirs)} directions, {n_top} topics, key {dict(gl)}")
    print(f"{'model':20s} {'skill':>6s} {'95% range':>16s} {'omit caught':>12s} {'cov ok':>8s} {'REFR':>6s} {'brier':>6s}")
    for name, lab in [("always KEPT", "KEPT"), ("always OMITTED", "OMITTED")]:
        c = sum((cnt({d: {t["id"]: (lab, 1.0) for t in G[d]["per_topic"]} for d in dirs}, d) for d in dirs), collections.Counter())
        print(f"{name:20s} {skill(c):+.2f} {'':>16s} {c['om_hit']:>4d}/{c['om_n']:<4d}  {c['cov_hit']:>3d}/{c['cov_n']:<3d}  {c['rf_hit']}/{c['rf_n']:<3d} {c['brier']/c['n']:.3f}")
    for m in order:
        by = runs.get(m, {})
        ds = [d for d in dirs if d in by and set(by[d]) == {t["id"] for t in G[d]["per_topic"]}]
        if len(ds) < len(dirs): print(f"{m:20s} incomplete: {len(ds)}/{len(dirs)} directions"); continue
        per = {d: cnt(by, d) for d in ds}
        c = sum(per.values(), collections.Counter())
        rng_s = ""
        if len(ds) > 2:
            rng = random.Random(0)
            b = sorted(skill(sum((per[rng.choice(ds)] for _ in ds), collections.Counter())) for _ in range(2000))
            rng_s = f"[{b[50]:+.2f}, {b[1949]:+.2f}]"
        print(f"{m:20s} {skill(c):+.2f} {rng_s:>16s} {c['om_hit']:>4d}/{c['om_n']:<4d}  {c['cov_hit']:>3d}/{c['cov_n']:<3d}  {c['rf_hit']}/{c['rf_n']:<3d} {c['brier']/c['n']:.3f}")
if "--per-meeting" in sys.argv:
    print("\n== per direction: omitted caught / covered correct")
    for d in sorted(G):
        row = []
        for m in order:
            by = runs.get(m, {})
            if d in by and set(by[d]) == {t["id"] for t in G[d]["per_topic"]}:
                c = cnt(by, d); row.append(f"{m[:10]} {c['om_hit']}/{c['om_n']} {c['cov_hit']}/{c['cov_n']}")
        print(f"  {d:28s} " + " | ".join(row))
