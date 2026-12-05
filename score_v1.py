#!/usr/bin/env python3
"""Score model runs on set v1 against gold_v1.json.
MAIN metric: coverage = does Side B mention the subject (KEPT/REFRAMED -> COVERED vs OMITTED).
  reported: accuracy, balanced accuracy (mean recall of COVERED and OMITTED), Brier on P(OMITTED).
SECONDARY: 3-class accuracy and REFRAMED recall (REFRAMED is rare and less reliable: see HANDOFF).
Baselines: all COVERED (mirror) and all OMITTED, conf 1.
skill = (bal_acc - 0.5) / 0.5: any constant or random guesser scores 0, perfect = 1.
Runs are grouped by (model, cond, thinking, effort); a later valid run of the same direction overwrites an earlier one.
Usage: python3 score_v1.py [gold_v1.json] [--tag TAG] [--common]"""
import json, sys, collections
GOLD = next((a for a in sys.argv[1:] if a.endswith(".json")), "gold_v1.json")
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else None
COMMON = "--common" in sys.argv  # score every group only on directions complete in ALL groups
gold = json.load(open(GOLD))["items"]
EXCL = {"CN-CA-2026-11-17:CN>CA"}  # v2 gold for this item was written after seeing predictions

def p_omit(label, conf):
    return conf if label == "OMITTED" else (1 - conf) / 2

def metrics(pred, items):
    rows = [(t, pred(i, t["id"])) for i in items for t in gold[i]["per_topic"]]
    n = len(rows); tp = collections.Counter(); tot = collections.Counter(); acc3 = bs = 0; rr = [0, 0]
    for t, (l, c) in rows:
        g = "OMITTED" if t["label"] == "OMITTED" else "COVERED"; p = "OMITTED" if l == "OMITTED" else "COVERED"
        tot[g] += 1; tp[g] += g == p; acc3 += l == t["label"]
        bs += (p_omit(l, c) - (g == "OMITTED")) ** 2
        if t["label"] == "REFRAMED": rr[0] += l == "REFRAMED"; rr[1] += 1
    acc = (tp["COVERED"] + tp["OMITTED"]) / n
    bal = sum(tp[k] / tot[k] for k in tot if tot[k]) / len([k for k in tot if tot[k]])
    return f"skill {(bal - 0.5) / 0.5:+.2f} cov_acc {acc:.2f} bal_acc {bal:.2f} brier_omit {bs/n:.3f} | 3cls_acc {acc3/n:.2f} REFR {rr[0]}/{rr[1]} (n={n})"

runs = collections.defaultdict(dict)
for line in open("runs.jsonl"):
    r = json.loads(line)
    if r.get("topics") != "v3" or not r["valid"] or (TAG and r["tag"] != TAG): continue
    if r["thinking"] and not r.get("reasoning_content"): continue  # labelled thinking-on but no reasoning came back
    for p in r["pred"]["per_topic"]:
        runs[(r.get("model", "deepseek-flash"), r["cond"], r["thinking"], r.get("effort"))].setdefault(r["item_id"], {})[p["id"]] = (p["label"], p["confidence"])
if not runs:
    print("no v3 runs yet (run_api.py). Baselines on all directions:")
items_all = [k for k in gold if k not in EXCL]
print("mirror      ", metrics(lambda i, t: ("KEPT", 1.0), items_all))
print("all OMITTED ", metrics(lambda i, t: ("OMITTED", 1.0), items_all))
def complete(by_item):
    return [i for i in items_all if i in by_item and set(by_item[i]) == {t["id"] for t in gold[i]["per_topic"]}]
common = set(items_all)
for by_item in runs.values(): common &= set(complete(by_item))
if COMMON:
    print(f"\n--common: all groups scored on the same {len(common)} directions")
    items_all = [i for i in items_all if i in common]
    print("mirror      ", metrics(lambda i, t: ("KEPT", 1.0), items_all))
for (model, cond, th, eff), by_item in sorted(runs.items(), key=str):
    items = complete(by_item)
    print(f"\n{model} {cond}/{'on' if th else 'off'}{'/' + eff if th and eff else ''} complete directions {len(items)}/{len(items_all)}")
    print("  model      ", metrics(lambda i, t: by_item[i][t], items))
    print("  mirror     ", metrics(lambda i, t: ("KEPT", 1.0), items))
    print("  all OMITTED", metrics(lambda i, t: ("OMITTED", 1.0), items))
