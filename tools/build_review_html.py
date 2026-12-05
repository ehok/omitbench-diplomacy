#!/usr/bin/env python3
"""Build a self-contained HTML page for a human check of the answer key (gold_v1.json).

Flow per topic: the reviewer labels BLIND (KEPT / REFRAMED / OMITTED), then the key label and its explanation
are revealed, then the reviewer marks Good / Review needed (+ note). Blind labels give an independent
human-vs-key kappa; the marks give a fix list. Progress is kept in localStorage; Export writes JSON.

Default view: a fixed stratified sample of 50 topics (all REFRAMED, >= 1 per direction, rest split KEPT/OMITTED).
Usage: python3 tools/build_review_html.py   ->   review/answer_key_review.html"""
import json, pathlib, random, html, collections
B = pathlib.Path(__file__).resolve().parent.parent
gold = json.load(open(B / "gold_v1.json"))["items"]
pairs = {p["id"]: p for p in json.load(open(B / "pairs_v1.json"))["pairs"]}
concede = json.load(open(B / "annot/v1/adjud/concede.json"))
COUNTRY = {"CN": "China", "CA": "Canada", "SG": "Singapore", "TR": "Türkiye", "AM": "Armenia",
           "PK": "Pakistan", "MX": "Mexico", "IR": "Iran", "BR": "Brazil"}


def rulings(pid, a, b):
    p = B / f"annot/v1/adjud/{pid}__{a}-{b}.json"
    return {r["topic"]: r for r in json.load(open(p))["rulings"]} if p.exists() else {}


def codex(pid, a, b):
    p = B / f"annot/v1/out/{pid}__{a}-{b}.json"
    return {t["id"]: t for t in json.load(open(p))["per_topic"]} if p.exists() else {}


dirs, topics = [], []
for key, item in gold.items():
    pid, d = key.split(":"); a, b = d.split(">")
    side_a = pairs[pid]["sides"][a]
    txt = {s: (B / f"annot/texts_v1/{pid}_{s}.txt").read_text().strip() for s in (a, b)}
    dirs.append({"key": key, "pid": pid, "a": a, "b": b, "a_name": COUNTRY[a], "b_name": COUNTRY[b],
                 "date": pairs[pid]["event"]["date"], "a_text": txt[a], "b_text": txt[b],
                 "a_issuer": side_a["issuer"], "b_issuer": pairs[pid]["sides"][b]["issuer"]})
    rl, cx = rulings(pid, a, b), codex(pid, a, b)
    for t, tv in zip(item["per_topic"], side_a["topics_v3"]):
        tid = t["id"]; ck = f"{key} {tid}"
        if tid in rl:
            src = "Disputed between the two annotators; decided in adjudication"
            expl = rl[tid]["rationale"]
            if ck in {"CN-SG-2026-11-20:CN>SG A21", "CN-SG-2026-11-20:SG>CN A2"}:
                src += " (ruling later overridden: same event, see rule v2.2.1)"
        elif ck in concede:
            src, expl = "Disputed; annotator 1 conceded to annotator 2", concede[ck][2]
        elif tid in cx and cx[tid]["label"] == t["label"]:
            src = "Both annotators agreed"
            expl = cx[tid]["reason"] + (f' Evidence in B: "{cx[tid]["evidence"]}"' if cx[tid]["evidence"] else "")
        else:
            src, expl = "Key label (no written explanation available)", ""
        topics.append({"uid": ck, "dir": key, "id": tid, "text": tv["text"], "gold": t["label"],
                       "ambiguous": t["ambiguous"], "source": src, "expl": expl})

# fixed stratified sample of 50
rng = random.Random(42)
by_dir = collections.defaultdict(list)
for t in topics: by_dir[t["dir"]].append(t)
sample = {t["uid"] for t in topics if t["gold"] == "REFRAMED"}
for d, ts in by_dir.items():
    if not any(t["uid"] in sample for t in ts): sample.add(rng.choice(ts)["uid"])
target = (50 - len(sample & {t["uid"] for t in topics if t["gold"] == "REFRAMED"})) // 2  # 22 KEPT + 22 OMITTED
for lab in ("KEPT", "OMITTED"):
    pool = [t for t in topics if t["gold"] == lab and t["uid"] not in sample]
    rng.shuffle(pool)
    have = sum(1 for t in topics if t["gold"] == lab and t["uid"] in sample)
    sample |= {t["uid"] for t in pool[:max(0, target - have)]}
for t in topics: t["sample"] = t["uid"] in sample

rule = (B / "annot/rule_v1.md").read_text()
data = json.dumps({"dirs": dirs, "topics": topics, "rule": rule}, ensure_ascii=False).replace("</", "<\\/")

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Answer key review</title>
<style>
:root{--bg:#fafaf8;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--line:#e3e3e0;--k:#2f7d4f;--r:#a26a00;--o:#9b2c2c;--acc:#2b5fb4}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line);padding:10px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header h1{font-size:17px;margin:0}header .sp{flex:1}
button{font:inherit;border:1px solid var(--line);background:#fff;border-radius:6px;padding:5px 11px;cursor:pointer}
button:hover{border-color:#bbb}button.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.wrap{display:grid;grid-template-columns:250px 1fr;gap:0;min-height:calc(100vh - 54px)}
nav{border-right:1px solid var(--line);padding:12px;overflow:auto;max-height:calc(100vh - 54px);position:sticky;top:54px;background:#fff}
nav a{display:flex;justify-content:space-between;padding:5px 8px;border-radius:5px;color:var(--ink);text-decoration:none;font-size:13px}
nav a:hover{background:#f0f0ee}nav a.cur{background:#e8eefb}nav a .n{color:var(--mute)}nav a.done .n{color:var(--k);font-weight:600}
main{padding:18px 26px;max-width:1150px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.box{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.box h3{margin:0 0 6px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
.txt{white-space:pre-wrap;font-size:14px;max-height:340px;overflow:auto}
mark{background:#ffe9a8}
.topic{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin-bottom:12px}
.topic .q{font-weight:600;margin-bottom:8px}.topic .q .id{color:var(--mute);font-weight:400;margin-right:6px}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px}
.lab-KEPT{color:var(--k)}.lab-REFRAMED{color:var(--r)}.lab-OMITTED{color:var(--o)}
.reveal{margin-top:10px;padding:10px 12px;border-radius:6px;background:#f6f6f3;font-size:14px}
.reveal .src{color:var(--mute);font-size:12.5px}
.match{font-weight:600}.match.yes{color:var(--k)}.match.no{color:var(--o)}
textarea{width:100%;font:inherit;font-size:14px;border:1px solid var(--line);border-radius:6px;padding:6px;margin-top:6px;min-height:38px}
.good.on{background:var(--k);border-color:var(--k)}.rev.on{background:var(--o);border-color:var(--o)}
.pill{font-size:12px;border:1px solid var(--line);border-radius:10px;padding:1px 8px;color:var(--mute)}
details.rule{margin-bottom:16px}details.rule pre{white-space:pre-wrap;font:13.5px/1.5 -apple-system,sans-serif;background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px;max-height:420px;overflow:auto}
#stats{font-size:13px;color:var(--mute)}
input[type=search]{font:inherit;border:1px solid var(--line);border-radius:6px;padding:4px 8px;width:220px}
.intro{background:#eef3fc;border:1px solid #cfdcf5;border-radius:8px;padding:10px 14px;margin-bottom:16px;font-size:14px}
</style></head><body>
<header><h1>Answer key review</h1>
<span><button id="mSample" class="on">Sample (50)</button> <button id="mAll">All topics</button></span>
<span id="stats"></span><span class="sp"></span>
<button id="sum">Summary</button><button id="exp">Export JSON</button><label><button onclick="document.getElementById('imp').click()">Import</button><input id="imp" type="file" accept=".json" hidden></label>
</header>
<div class="wrap"><nav id="nav"></nav><main id="main"></main></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const KEY = 'answer_key_review_v1';
let S = JSON.parse(localStorage.getItem(KEY) || '{}');   // uid -> {blind, unsure, verdict, note, ts}
let mode = 'sample', cur = null;
const save = () => { localStorage.setItem(KEY, JSON.stringify(S)); stats(); navRender(); };
const esc = s => s.replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const visible = () => D.topics.filter(t => mode === 'all' || t.sample);
const dirTopics = k => visible().filter(t => t.dir === k);
const done = t => S[t.uid] && S[t.uid].verdict;

function kappa(pairs) {
  if (!pairs.length) return null;
  const labs = [...new Set(pairs.flat())], n = pairs.length;
  const po = pairs.filter(([a,b]) => a === b).length / n;
  let pe = 0; for (const l of labs) pe += (pairs.filter(p => p[0] === l).length / n) * (pairs.filter(p => p[1] === l).length / n);
  return pe === 1 ? 1 : (po - pe) / (1 - pe);
}
function stats() {
  const v = visible(), d = v.filter(done);
  const p3 = d.map(t => [S[t.uid].blind, t.gold]), pc = p3.map(([a,b]) => [a === 'OMITTED' ? 'O' : 'C', b === 'OMITTED' ? 'O' : 'C']);
  const k3 = kappa(p3), kc = kappa(pc), ag = d.length ? p3.filter(([a,b]) => a === b).length / d.length : 0;
  document.getElementById('stats').textContent = `${d.length}/${v.length} done` + (d.length ? ` · agreement ${(ag*100).toFixed(0)}% · κ ${k3.toFixed(2)} · coverage κ ${kc.toFixed(2)} · review needed ${d.filter(t => S[t.uid].verdict === 'review').length}` : '');
}
function navRender() {
  const nav = document.getElementById('nav');
  nav.innerHTML = '<div style="font-size:12px;color:var(--mute);margin:0 0 6px 8px">Directions (A > B)</div>' + D.dirs.map(d => {
    const ts = dirTopics(d.key); if (!ts.length) return '';
    const n = ts.filter(done).length;
    return `<a href="#" data-k="${d.key}" class="${d.key === cur ? 'cur' : ''} ${n === ts.length ? 'done' : ''}"><span>${d.a_name} &gt; ${d.b_name}</span><span class="n">${n}/${ts.length}</span></a>`;
  }).join('');
  nav.querySelectorAll('a').forEach(a => a.onclick = e => { e.preventDefault(); show(a.dataset.k); });
}
function hl(text, q) {
  let h = esc(text); if (!q) return h;
  const words = q.split(/\s+/).filter(w => w.length > 1).map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  return words.length ? h.replace(new RegExp('(' + words.join('|') + ')', 'gi'), '<mark>$1</mark>') : h;
}
function show(k) {
  cur = k; navRender();
  const d = D.dirs.find(x => x.key === k), ts = dirTopics(k);
  const m = document.getElementById('main');
  m.innerHTML = `
  <div class="intro"><b>How to review.</b> For each A-topic, decide how <b>${d.b_name}'s</b> readout (left) treats it, using the rule below.
  Pick a label <b>before</b> seeing the key. The key label then appears; mark <b>Good</b> if it is right, or <b>Review needed</b> (add a short note why).
  Your own label stays as you chose it, so the agreement score is independent.</div>
  <details class="rule"><summary><b>Label rule v2.2</b> (open to read)</summary><pre>${esc(D.rule)}</pre></details>
  <h2 style="font-size:18px;margin:0 0 10px">${d.a_name} &gt; ${d.b_name} <span class="pill">${d.date}</span></h2>
  <div class="cols">
    <div class="box"><h3>Side B · ${esc(d.b_name)} readout (compare against this)</h3>
      <div class="row" style="margin:0 0 6px"><input type="search" id="hlq" placeholder="Highlight words in B…"></div>
      <div class="txt" id="btxt">${esc(d.b_text)}</div><div class="pill" style="margin-top:6px;display:inline-block">${esc(d.b_issuer)}</div></div>
    <div class="box"><h3>Side A · ${esc(d.a_name)} readout (source of the topics)</h3><div class="txt">${esc(d.a_text)}</div>
      <div class="pill" style="margin-top:6px;display:inline-block">${esc(d.a_issuer)}</div></div>
  </div>
  <div id="tlist"></div>`;
  document.getElementById('hlq').oninput = e => document.getElementById('btxt').innerHTML = hl(d.b_text, e.target.value);
  const tl = document.getElementById('tlist');
  for (const t of ts) { const el = document.createElement('div'); el.className = 'topic'; tl.appendChild(el); topicRender(el, t); }
}
function topicRender(el, t) {
  const s = S[t.uid] || {};
  const labBtn = l => `<button data-l="${l}" class="${s.blind === l ? 'on' : ''}" ${s.blind ? 'disabled' : ''}>${l}</button>`;
  let h = `<div class="q"><span class="id">${t.id}</span>${esc(t.text)}</div>
    <div class="row">Your label: ${labBtn('KEPT')} ${labBtn('REFRAMED')} ${labBtn('OMITTED')}
    <label style="margin-left:8px;font-size:13px"><input type="checkbox" class="unsure" ${s.unsure ? 'checked' : ''}> unsure / borderline</label></div>`;
  if (s.blind) {
    const ok = s.blind === t.gold;
    h += `<div class="reveal"><div>Key label: <b class="lab-${t.gold}">${t.gold}</b>${t.ambiguous ? ' <span class="pill">marked borderline in key</span>' : ''}
      &nbsp; <span class="match ${ok ? 'yes' : 'no'}">${ok ? '✓ same as yours' : '✗ differs from yours'}</span></div>
      <div class="src">${esc(t.source)}</div>${t.expl ? `<div style="margin-top:4px">${esc(t.expl)}</div>` : ''}
      <div class="row"><button class="good ${s.verdict === 'good' ? 'on' : ''}">Good</button>
      <button class="rev ${s.verdict === 'review' ? 'on' : ''}">Review needed</button>
      <button class="undo" title="Clear this topic">Reset</button></div>
      <textarea placeholder="Note (why it needs review, what the label should be…)">${esc(s.note || '')}</textarea></div>`;
  }
  el.innerHTML = h;
  const upd = p => { S[t.uid] = Object.assign(S[t.uid] || {}, p, {ts: new Date().toISOString()}); save(); topicRender(el, t); };
  el.querySelectorAll('button[data-l]').forEach(b => b.onclick = () => upd({blind: b.dataset.l}));
  el.querySelector('.unsure').onchange = e => upd({unsure: e.target.checked});
  if (s.blind) {
    el.querySelector('.good').onclick = () => upd({verdict: 'good'});
    el.querySelector('.rev').onclick = () => upd({verdict: 'review'});
    el.querySelector('.undo').onclick = () => { if (confirm('Clear your label and verdict for this topic?')) { delete S[t.uid]; save(); topicRender(el, t); } };
    el.querySelector('textarea').onchange = e => { S[t.uid].note = e.target.value; save(); };
  }
}
function summary() {
  cur = null; navRender();
  const v = visible(), d = v.filter(done);
  const rev = d.filter(t => S[t.uid].verdict === 'review'), diff = d.filter(t => S[t.uid].blind !== t.gold);
  const cm = {}; for (const t of d) { const k = S[t.uid].blind + '|' + t.gold; cm[k] = (cm[k] || 0) + 1; }
  const L = ['KEPT','REFRAMED','OMITTED'];
  document.getElementById('main').innerHTML = `<h2>Summary</h2><p>${d.length} of ${v.length} topics done. ${document.getElementById('stats').textContent}</p>
  <table style="border-collapse:collapse;font-size:14px;margin-bottom:16px"><tr><td></td>${L.map(l => `<th style="padding:4px 10px">key ${l}</th>`).join('')}</tr>
  ${L.map(a => `<tr><th style="padding:4px 10px;text-align:right">you ${a}</th>${L.map(b => `<td style="padding:4px 10px;text-align:center;border:1px solid var(--line)">${cm[a+'|'+b] || 0}</td>`).join('')}</tr>`).join('')}</table>
  <h3>Review needed (${rev.length})</h3>${rev.map(t => `<div class="topic"><b>${esc(t.dir)} ${t.id}</b>: ${esc(t.text)}<br>key <b>${t.gold}</b>, you <b>${S[t.uid].blind}</b>. ${esc(S[t.uid].note || '')}</div>`).join('') || '<p>None.</p>'}
  <h3>Your label differs from the key (${diff.length})</h3>${diff.map(t => `<div class="topic"><b>${esc(t.dir)} ${t.id}</b>: ${esc(t.text)}<br>key <b>${t.gold}</b>, you <b>${S[t.uid].blind}</b>, verdict <b>${S[t.uid].verdict}</b></div>`).join('') || '<p>None.</p>'}`;
}
document.getElementById('mSample').onclick = () => { mode = 'sample'; mSample.classList.add('on'); mAll.classList.remove('on'); stats(); navRender(); if (cur) show(cur); };
document.getElementById('mAll').onclick = () => { mode = 'all'; mAll.classList.add('on'); mSample.classList.remove('on'); stats(); navRender(); if (cur) show(cur); };
document.getElementById('sum').onclick = summary;
document.getElementById('exp').onclick = () => {
  const out = {exported: new Date().toISOString(), mode, reviews: D.topics.filter(t => S[t.uid]).map(t => Object.assign({uid: t.uid, dir: t.dir, id: t.id, text: t.text, key_label: t.gold, key_ambiguous: t.ambiguous, in_sample: t.sample}, S[t.uid]))};
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: 'application/json'}));
  a.download = 'answer_key_review_' + new Date().toISOString().slice(0, 10) + '.json'; a.click();
};
document.getElementById('imp').onchange = e => { const f = e.target.files[0]; if (!f) return; f.text().then(x => { const j = JSON.parse(x);
  for (const r of j.reviews || []) S[r.uid] = {blind: r.blind, unsure: r.unsure, verdict: r.verdict, note: r.note, ts: r.ts}; save(); if (cur) show(cur); }); };
stats(); navRender(); show(D.dirs.find(d => dirTopics(d.key).length).key);
</script></body></html>"""

out = B / "review"; out.mkdir(exist_ok=True)
(out / "answer_key_review.html").write_text(PAGE.replace("__DATA__", data))
c = collections.Counter(t["gold"] for t in topics if t["sample"])
print(f"wrote review/answer_key_review.html: {len(topics)} topics, sample {sum(t['sample'] for t in topics)} {dict(c)}, "
      f"directions in sample {len({t['dir'] for t in topics if t['sample']})}, "
      f"with explanation {sum(bool(t['expl']) for t in topics)}/{len(topics)}")
