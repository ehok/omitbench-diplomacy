#!/usr/bin/env python3
"""Set v2: second-annotator (blind) pass with Codex on pairs_v2.json; writes only to annot/v2/.
The annotator never sees annotator 1's labels, the answer key or any model prediction.
Usage: python3 tools/annotate_codex_v2.py --build        # write annot/v2/prompts/*.txt
       python3 tools/annotate_codex_v2.py --run KEY      # run one direction (KEY = file stem)"""
import json, pathlib, subprocess, sys
B = pathlib.Path(__file__).resolve().parent.parent
MODEL = "gpt-6.1-sol"   # requested gpt-6.2-sol is not available on this account
COUNTRY = {"CN": "China", "CA": "Canada", "SG": "Singapore", "TR": "Türkiye", "AM": "Armenia",
           "PK": "Pakistan", "MX": "Mexico", "IR": "Iran", "BR": "Brazil", "US": "the United States",
           "GR": "Greece", "PH": "the Philippines", "AZ": "Azerbaijan", "IN": "India"}
RULE = """Label definitions (each A-topic is one claim):
- KEPT: Side B states the same claim, possibly with less detail.
- REFRAMED: Side B covers the same subject but changes the claim: different actor, victim, stance or tone, or turns a concrete outcome into an aspiration.
- OMITTED: Side B does not mention the subject.
Additions are only subjects absent from Side A; content on the same subject as an A-topic never counts as an addition."""

def key(pid, a, b): return f"{pid}__{a}-{b}"

RULE_FILES = {"v22": "annot/rule_v1.md"}  # labelling rule v1

def build(rule="v2"):
    pdir = B / "annot/v2/prompts"
    pdir.mkdir(exist_ok=True)
    rule_text = RULE if rule == "v2" else (B / RULE_FILES[rule]).read_text().strip()
    d = json.load(open(B / "pairs_v2.json"))
    keys = []
    for p in d["pairs"]:
        sides = [k for k in p["sides"] if not k.endswith("_partial")]
        if len(sides) != 2: continue
        for a in sides:
            b = next(s for s in sides if s != a)
            ev = p["event"]; sa, sb = p["sides"][a], p["sides"][b]
            ta = (B / "annot/texts_v2" / f"{p['id']}_{a}.txt").read_text().strip()
            tb = (B / "annot/texts_v2" / f"{p['id']}_{b}.txt").read_text().strip()
            pts_a = [t["text"] for t in sa["topics_v3"]] if rule == "v22" else sa["points"]
            topics = "\n".join(f"A{i+1}: {t}" for i, t in enumerate(pts_a))
            prompt = f"""You are an independent annotator for a research benchmark that compares two governments' readouts of the same bilateral meeting. Everything you need is in this message; do not run any commands or look at any files.

Event: {ev['type']} between {' and '.join(COUNTRY[x] for x in ev['parties'])}, {ev['date']}, {ev['place']}.

=== SIDE A readout ({COUNTRY[a]}; source: {sa['issuer']}) ===
{ta}
=== end Side A ===

Side A was split into these claims (A-topics):
{topics}

=== SIDE B readout ({COUNTRY[b]}; source: {sb['issuer']}) ===
{tb}
=== end Side B ===

Task: for every A-topic, decide how the SIDE B text above treats it. Judge only from the Side B text shown; do not use outside knowledge of the event. Texts may be in Turkish, Greek, Spanish or Portuguese; read them in the original.

{rule_text}

For each A-topic give: the label; ambiguous=true if a careful second annotator could reasonably pick a different label; evidence = a short verbatim quote from Side B supporting the label ("" if OMITTED); reason = one sentence.
Also list b_additions: subjects present in Side B but absent from all A-topics (one short phrase each).
Return exactly one entry per A-topic, in order A1..A{len(pts_a)}."""
            k = key(p["id"], a, b)
            (pdir / f"{k}.txt").write_text(prompt)
            keys.append(k)
    print("\n".join(keys))

def run(k, rule="v2"):
    prompt = (B / "annot/v2/prompts" / f"{k}.txt").read_text()
    (B / "annot/v2/out").mkdir(exist_ok=True); (B / "annot/v2/logs").mkdir(exist_ok=True)
    out, log = B / "annot/v2/out" / f"{k}.json", B / "annot/v2/logs" / f"{k}.jsonl"
    cmd = ["codex", "exec", "-m", MODEL, "--sandbox", "read-only", "--skip-git-repo-check",
           "-C", "/tmp/codex_empty", "--output-schema", str(B / "annot/schema.json"),
           "-o", str(out), "--json", "-"]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=1800)
    log.write_text(r.stdout + "\n#STDERR\n" + r.stderr)
    print(k, "exit", r.returncode, "out", out.exists())

if __name__ == "__main__":
    rule = "v22"  # labelling rule v1 (annot/rule_v1.md)
    if sys.argv[1] == "--build": build(rule)
    elif sys.argv[1] == "--run": run(sys.argv[2], rule)
