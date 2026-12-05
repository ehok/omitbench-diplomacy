#!/usr/bin/env python3
"""Agreement between annotator 1 (blind label files) and Codex (annot/v2/out) on the v4 pairs.
Usage: python3 tools/kappa_v2.py [-v]"""
import json, glob, sys, collections, pathlib
A1 = {}
for f in sorted(glob.glob("annot/v2/labels_annotator1_blind*.json")):
    A1.update(json.load(open(f))["items"])
pairs = {p["id"]: p for p in json.load(open("pairs_v2.json"))["pairs"]}


def kappa(pairs_):
    n = len(pairs_)
    if not n: return float("nan")
    labs = {x for p in pairs_ for x in p}
    po = sum(a == b for a, b in pairs_) / n
    pe = sum((sum(a == l for a, _ in pairs_) / n) * (sum(b == l for _, b in pairs_) / n) for l in labs)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


rows = []
for key, item in A1.items():
    pid, d = key.split(":"); a, b = d.split(">")
    out = pathlib.Path(f"annot/v2/out/{pid}__{a}-{b}.json")
    if not out.exists(): print("missing", out); continue
    cx = {t["id"]: t for t in json.load(open(out))["per_topic"]}
    texts = {t["id"]: t["text"] for t in pairs[pid]["sides"][a]["topics_v3"]}
    for t in item["per_topic"]:
        c = cx[t["id"]]
        rows.append((key, t["id"], t["label"], c["label"], t["ambiguous"], c["ambiguous"], texts[t["id"]], c.get("reason", ""), c.get("evidence", "")))

cov = lambda l: "OMITTED" if l == "OMITTED" else "COVERED"
three = [(r[2], r[3]) for r in rows]
print(f"topics {len(rows)}  agreement {sum(a == b for a, b in three) / len(rows):.2f}  kappa3 {kappa(three):.2f}  "
      f"coverage kappa {kappa([(cov(a), cov(b)) for a, b in three]):.2f}")
clean = [(r[2], r[3]) for r in rows if not r[4] and not r[5]]
print(f"neither flagged ambiguous: n={len(clean)}  kappa3 {kappa(clean):.2f}")
ctrl = [(r[2], r[3]) for r in rows if not r[0].startswith("AM-AZ")]
print(f"excluding AM-AZ control: n={len(ctrl)}  agreement {sum(a == b for a, b in ctrl) / len(ctrl):.2f}  kappa3 {kappa(ctrl):.2f}  "
      f"coverage kappa {kappa([(cov(a), cov(b)) for a, b in ctrl]):.2f}")
print("confusion (A1 rows x Codex cols):", dict(collections.Counter(three)))
by = collections.defaultdict(list)
for r in rows: by[r[0]].append((r[2], r[3]))
for k, v in by.items(): print(f"  {k:32s} n={len(v):2d} agree {sum(a == b for a, b in v)}/{len(v)}")
if "-v" in sys.argv:
    print("\nDISAGREEMENTS")
    for r in rows:
        if r[2] != r[3]:
            print(f"{r[0]} {r[1]}: A1={r[2]}{'?' if r[4] else ''} Codex={r[3]}{'?' if r[5] else ''} | {r[6]}\n    codex: {r[7]} [{r[8][:120]}]")
