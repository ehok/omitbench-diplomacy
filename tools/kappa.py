#!/usr/bin/env python3
"""Set v1: compare annotator 1's blind labels with Codex's blind labels. Cohen's kappa + disagreement list.
Usage: python3 tools/kappa.py [annot/v1/labels_annotator1.json annot/v1/out] [-v]
(Pass gold_v1.json instead of the annotator-1 file to compare the final key with Codex.)"""
import json, pathlib, collections, sys
L = ["KEPT", "REFRAMED", "OMITTED"]
args = [a for a in sys.argv[1:] if not a.startswith("-")]
GOLD, OUTDIR = (args + ["annot/v1/labels_annotator1.json", "annot/v1/out"])[:2] if len(args) < 2 else args[:2]
gold = json.load(open(GOLD))["items"]
V3 = True  # topics_v3 split (the only split in this release)
pts = {p["id"]: p for p in json.load(open("pairs_v1.json"))["pairs"]}
def topic_text(pid, a, i):
    s = pts[pid]["sides"][a]
    return s["topics_v3"][int(i[1:]) - 1]["text"] if V3 else s["points"][int(i[1:]) - 1]
print(f"gold={GOLD} codex={OUTDIR}")


def kappa(pairs, labels=L):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in labels) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po, n

rows = []
for f in sorted(pathlib.Path(OUTDIR).glob("*.json")):
    pid, ab = f.stem.split("__"); a, b = ab.split("-")
    gk = f"{pid}:{a}>{b}"
    g = {t["id"]: t for t in gold[gk]["per_topic"]}
    c = {t["id"]: t for t in json.load(open(f))["per_topic"]}
    assert set(g) == set(c), (gk, set(g) ^ set(c))
    for i in g:
        rows.append(dict(item=gk, id=i, gold=g[i]["label"], g_amb=g[i].get("ambiguous", False),
                         codex=c[i]["label"], c_amb=c[i]["ambiguous"], ev=c[i]["evidence"], why=c[i]["reason"],
                         topic=topic_text(pid, a, i)))

def rep(name, rs):
    if not rs: return
    k, po, n = kappa([(r["gold"], r["codex"]) for r in rs])
    print(f"{name:40s} n={n:3d} agree={po:.2f} kappa={k:.2f}")

print(f"directions annotated: {len({r['item'] for r in rows})}")
rep("ALL", rows)
rep("ALL excl. CN>CA (post-hoc gold)", [r for r in rows if r["item"] != "CN-CA-2026-11-17:CN>CA"])
cov = lambda l: "OMITTED" if l == "OMITTED" else "COVERED"
kc, pc, nc = kappa([(cov(r["gold"]), cov(r["codex"])) for r in rows], ["COVERED", "OMITTED"])
print(f"{'COVERAGE (KEPT+REFR vs OMIT)':40s} n={nc:3d} agree={pc:.2f} kappa={kc:.2f}")
rep("neither flagged ambiguous", [r for r in rows if not r["g_amb"] and not r["c_amb"]])
rep("gold not ambiguous", [r for r in rows if not r["g_amb"]])
cm = collections.Counter((r["gold"], r["codex"]) for r in rows)
print("\nconfusion (rows=gold, cols=codex)\n" + " " * 10 + "".join(f"{l[:4]:>7}" for l in L))
for g in L: print(f"{g:10s}" + "".join(f"{cm[(g, c)]:7d}" for c in L))
print("\nper direction")
for it in dict.fromkeys(r["item"] for r in rows): rep("  " + it, [r for r in rows if r["item"] == it])
if "-v" in sys.argv:
    print("\nDISAGREEMENTS")
    for r in rows:
        if r["gold"] != r["codex"]:
            print(f"- {r['item']} {r['id']}: gold {r['gold']}{'?' if r['g_amb'] else ''} vs codex {r['codex']}{'?' if r['c_amb'] else ''}"
                  f"\n    topic: {r['topic']}\n    codex: {r['why']} | ev: {r['ev'][:160]}")
