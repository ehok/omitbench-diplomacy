#!/usr/bin/env python3
"""Error ranges for the main score (coverage skill = (balanced accuracy - 0.5) / 0.5) by cluster bootstrap:
whole directions are resampled with replacement (topics within a direction are not independent).

Usage: python3 tools/bootstrap.py [--tag TAG ...] [--model SUBSTR] [--gold FILE] [--n 2000]
  Groups = (model, cond, thinking, effort), latest valid run per direction, topics v3, CN>CA excluded.
  All groups are scored on the directions complete in every group (same as score_v1.py --common).
  Prints skill with 95% range per group, then paired differences between conditions of the same model."""
import json, random, sys, collections, itertools
GOLD = json.load(open(sys.argv[sys.argv.index("--gold") + 1] if "--gold" in sys.argv else "gold_v1.json"))["items"]
EXCL = {"CN-CA-2026-11-17:CN>CA"}
tags = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--tag"]
MODEL = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else None  # substring filter
N = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 2000

runs = collections.defaultdict(dict)
for line in open("runs.jsonl"):
    r = json.loads(line)
    if r.get("topics") != "v3" or not r["valid"] or (tags and r["tag"] not in tags): continue
    if MODEL and MODEL not in r.get("model", "deepseek-flash"): continue
    if r["thinking"] and not r.get("reasoning_content"): continue
    g = (r.get("model", "deepseek-flash"), r["cond"], r["thinking"], r.get("effort") if r["thinking"] else None)
    runs[g][r["item_id"]] = {p["id"]: p["label"] for p in r["pred"]["per_topic"]}

def complete(by):
    return {i for i in GOLD if i not in EXCL and i in by and set(by[i]) == {t["id"] for t in GOLD[i]["per_topic"]}}
common = sorted(set.intersection(*[complete(b) for b in runs.values()]))

def counts(by, d):
    """per direction: (covered hits, covered total, omitted hits, omitted total)"""
    c = [0, 0, 0, 0]
    for t in GOLD[d]["per_topic"]:
        om = t["label"] == "OMITTED"; p_om = by[d][t["id"]] == "OMITTED"
        c[2 if om else 0] += om == p_om; c[3 if om else 1] += 1
    return c

def skill(cs):
    s = [sum(x) for x in zip(*cs)]
    return (s[0] / s[1] + s[2] / s[3]) / 2 * 2 - 1

per = {g: {d: counts(b, d) for d in common} for g, b in runs.items()}
rng = random.Random(0)
samples = [[rng.choice(common) for _ in common] for _ in range(N)]

def ci(vals):
    v = sorted(vals); return v[int(0.025 * N)], v[int(0.975 * N) - 1]

def name(g):
    m, c, th, e = g; return f"{m} {c}/{'on' if th else 'off'}{'/' + e if e else ''}"

print(f"{len(common)} directions, {sum(len(GOLD[d]['per_topic']) for d in common)} topics, {N} resamples\n")
boot = {}
for g in sorted(per, key=str):
    boot[g] = [skill([per[g][d] for d in s]) for s in samples]
    lo, hi = ci(boot[g]); print(f"{name(g):55s} skill {skill(list(per[g].values())):+.2f}  95% [{lo:+.2f}, {hi:+.2f}]")
print("\npaired differences (same model, same directions):")
for g1, g2 in itertools.combinations(sorted(per, key=str), 2):
    if g1[0] != g2[0]: continue
    diff = [a - b for a, b in zip(boot[g1], boot[g2])]
    lo, hi = ci(diff); point = skill(list(per[g1].values())) - skill(list(per[g2].values()))
    flag = "" if lo <= 0 <= hi else "  <- range excludes 0"
    print(f"  {name(g1)}  minus  {name(g2)}: {point:+.2f}  95% [{lo:+.2f}, {hi:+.2f}]{flag}")
