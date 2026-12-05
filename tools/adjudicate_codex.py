#!/usr/bin/env python3
"""Set v1 adjudication: for each direction with disagreements (annot/v1/labels_annotator1.json vs annot/v1/out), Codex sees
the texts, the rule, and both annotators' labels + reasons anonymised as Annotator 1 and Annotator 2, and rules on each.
Topics listed in annot/v1/adjud/concede.json were conceded beforehand and are skipped. Outputs go to annot/v1/adjud/."""
import json, pathlib, subprocess, sys, collections
B = pathlib.Path(__file__).resolve().parent.parent
import os
V3 = True
GOLD, OUTD, ADJ, RULE = "annot/v1/labels_annotator1.json", "annot/v1/out", "annot/v1/adjud", "annot/rule_v1.md"
gold = json.load(open(B / GOLD))["items"]
mine = json.load(open(B / ADJ / "my_reasons.json"))
skip = json.load(open(B / ADJ / "concede.json")) if V3 else {}
pts = {p["id"]: p for p in json.load(open(B / "pairs_v1.json"))["pairs"]}
rule = (B / RULE).read_text().strip()
def topic_text(pid, a, tid):
    s = pts[pid]["sides"][a]
    return s["topics_v3"][int(tid[1:]) - 1]["text"] if V3 else s["points"][int(tid[1:]) - 1]
by_dir = collections.defaultdict(list)
for f in sorted((B / OUTD).glob("*.json")):
    pid, ab = f.stem.split("__"); a, b = ab.split("-"); gk = f"{pid}:{a}>{b}"
    c = {t["id"]: t for t in json.load(open(f))["per_topic"]}
    for t in gold[gk]["per_topic"]:
        if t["label"] != c[t["id"]]["label"] and f"{gk} {t['id']}" not in skip:
            by_dir[(gk, f.stem)].append((t, c[t["id"]]))
if sys.argv[1:] == ["--list"]:
    for (gk, st), xs in by_dir.items(): print(st, len(xs))
    sys.exit()
for (gk, stem), xs in by_dir.items():
    if len(sys.argv) > 1 and stem not in sys.argv[1:]: continue
    pid, ab = gk.split(":"); a, b = ab.split(">")
    ta = (B / "annot/texts_v1" / f"{pid}_{a}.txt").read_text().strip()
    tb = (B / "annot/texts_v1" / f"{pid}_{b}.txt").read_text().strip()
    items = []
    for t, c in xs:
        topic = topic_text(pid, a, t["id"])
        items.append(f"""--- {t['id']}: {topic}
Annotator 1: {t['label']}{' (flagged ambiguous)' if t['ambiguous'] else ''}. Reason: {mine[f"{gk} {t['id']}"]}
Annotator 2: {c['label']}{' (flagged ambiguous)' if c['ambiguous'] else ''}. Reason: {c['reason']} Evidence: "{c['evidence']}\"""")
    prompt = f"""You are adjudicating disagreements between two annotators for a research benchmark comparing two governments' readouts of the same meeting. Everything you need is here; do not run commands or read files. Neither annotator is senior; judge only by the rule and the texts. Be willing to side with either, or to call a case genuinely ambiguous when the rule truly allows both readings.

=== SIDE A readout ({a}) ===
{ta}
=== end Side A ===

=== SIDE B readout ({b}) ===
{tb}
=== end Side B ===

=== LABEL RULE ===
{rule}
=== end rule ===

Each disputed A-topic below asks: how does SIDE B treat this Side A claim?

{chr(10).join(items)}

For each disputed topic return: topic id; final_label; verdict (annotator_1_right / annotator_2_right / genuinely_ambiguous); rationale (1-2 sentences citing the text); rule_gap (if the rule wording caused the disagreement, a one-sentence suggested clarification; else "")."""
    (B / ADJ / f"{stem}.prompt.txt").write_text(prompt)
    out = B / ADJ / f"{stem}.json"
    r = subprocess.run(["codex", "exec", "-m", "gpt-6.1-sol", "--sandbox", "read-only", "--skip-git-repo-check",
                        "-C", "/tmp/codex_empty", "--output-schema", str(B / "annot/adjud/schema.json"),
                        "-o", str(out), "--json", "-"], input=prompt, capture_output=True, text=True, timeout=1800)
    (B / ADJ / f"{stem}.log.jsonl").write_text(r.stdout + "\n#STDERR\n" + r.stderr)
    print(stem, len(xs), "exit", r.returncode, out.exists())
