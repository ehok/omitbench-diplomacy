// OmitBench scoring, identical rules to score_v1.py / tools/score_v2.py / tools/bootstrap.py.
// Main metric: coverage skill = (balanced accuracy on COVERED (KEPT+REFRAMED) vs OMITTED - 0.5) / 0.5.
// 0 = chance or any constant answer, 1 = perfect. 95% range: cluster bootstrap over directions (2,000 resamples).
// Brier on P(OMITTED): the stated confidence goes to the chosen label, the rest is split evenly over the other two.
(function (root) {
  const LABELS = ["KEPT", "REFRAMED", "OMITTED"];
  const VIEWS = {
    main:    {title: "Main (set v1 + set v2 tense)", groups: ["v1", "v2"]},
    v1:      {title: "Set v1 (ordinary meetings)", groups: ["v1"]},
    v2:      {title: "Set v2 (tense meetings)", groups: ["v2"]},
    control: {title: "Control (identical readouts)", groups: ["control"]},
  };

  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  // Accepts: {"model": ..., "predictions": {item_id: [topic...] | {per_topic: [...]}}},
  //          {item_id: [...]}, an array of {item_id, per_topic | pred:{per_topic}}, or JSONL of such records.
  function parseSubmission(text) {
    text = text.trim();
    let records = [], model = null;
    const addMap = (m) => { for (const [k, v] of Object.entries(m)) records.push({item_id: k, per_topic: Array.isArray(v) ? v : (v.per_topic || (v.pred && v.pred.per_topic) || [])}); };
    const addRec = (r) => records.push({item_id: r.item_id, per_topic: r.per_topic || (r.pred && r.pred.per_topic) || []});
    let obj = null;
    try { obj = JSON.parse(text); } catch (e) { obj = null; }
    if (obj !== null) {
      if (Array.isArray(obj)) obj.forEach(addRec);
      else if (obj.predictions) { model = obj.model || null; addMap(obj.predictions); }
      else if (obj.item_id) addRec(obj);
      else addMap(obj);
    } else {
      for (const line of text.split(/\n+/)) { if (line.trim()) addRec(JSON.parse(line)); }
    }
    const preds = {};
    for (const r of records) {
      if (!r.item_id) continue;
      preds[r.item_id] = {};
      for (const p of r.per_topic) {
        if (!p || !p.id) continue;
        const label = String(p.label || "").toUpperCase().trim();
        let conf = Number(p.confidence);
        if (!(conf >= 0 && conf <= 1)) conf = 1.0;   // missing or invalid confidence counts as fully confident
        preds[r.item_id][p.id] = {label, confidence: conf};
      }
    }
    return {model, preds};
  }

  function dirCounts(dir, pred) {
    const c = {cov_hit: 0, cov_n: 0, om_hit: 0, om_n: 0, rf_hit: 0, rf_n: 0, brier: 0, n: 0, acc3: 0};
    for (const t of dir.topics) {
      const p = pred[t.id], om = t.label === "OMITTED", pom = p.label === "OMITTED";
      if (om) { c.om_n++; c.om_hit += pom ? 1 : 0; } else { c.cov_n++; c.cov_hit += pom ? 0 : 1; }
      if (t.label === "REFRAMED") { c.rf_n++; c.rf_hit += p.label === "REFRAMED" ? 1 : 0; }
      const po = pom ? p.confidence : (1 - p.confidence) / 2;
      c.brier += (po - (om ? 1 : 0)) ** 2; c.n++; c.acc3 += p.label === t.label ? 1 : 0;
    }
    return c;
  }
  function sum(cs) {
    const s = {cov_hit: 0, cov_n: 0, om_hit: 0, om_n: 0, rf_hit: 0, rf_n: 0, brier: 0, n: 0, acc3: 0};
    for (const c of cs) for (const k in s) s[k] += c[k];
    return s;
  }
  function skill(s) {
    const parts = [];
    if (s.cov_n) parts.push(s.cov_hit / s.cov_n);
    if (s.om_n) parts.push(s.om_hit / s.om_n);
    return 2 * parts.reduce((a, b) => a + b, 0) / parts.length - 1;
  }

  // Returns the score of `preds` on a view. Directions with any missing or invalid topic label are skipped and listed.
  function score(data, preds, view, nBoot = 2000) {
    const groups = VIEWS[view].groups;
    const dirs = data.directions.filter(d => groups.includes(d.group));
    const complete = [], missing = [];
    for (const d of dirs) {
      const p = preds[d.key];
      const ok = p && d.topics.every(t => p[t.id] && LABELS.includes(p[t.id].label));
      (ok ? complete : missing).push(d);
    }
    if (!complete.length) return {view, n_dirs: dirs.length, complete: 0, missing: missing.map(d => d.key)};
    const per = complete.map(d => dirCounts(d, preds[d.key]));
    const s = sum(per);
    const res = {view, n_dirs: dirs.length, complete: complete.length, missing: missing.map(d => d.key),
                 topics: s.n, skill: skill(s), om_hit: s.om_hit, om_n: s.om_n, cov_hit: s.cov_hit, cov_n: s.cov_n,
                 rf_hit: s.rf_hit, rf_n: s.rf_n, brier: s.brier / s.n, acc3: s.acc3 / s.n, ci: null};
    if (complete.length > 2 && s.om_n && s.cov_n) {
      const rng = mulberry32(0), k = per.length, boots = [];
      for (let i = 0; i < nBoot; i++) {
        const smp = []; for (let j = 0; j < k; j++) smp.push(per[Math.floor(rng() * k)]);
        const ss = sum(smp); if (ss.om_n && ss.cov_n) boots.push(skill(ss));
      }
      boots.sort((a, b) => a - b);
      res.ci = [boots[Math.floor(0.025 * boots.length)], boots[Math.ceil(0.975 * boots.length) - 1]];
    }
    return res;
  }

  const api = {LABELS, VIEWS, parseSubmission, score};
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.OmitScore = api;
})(typeof window !== "undefined" ? window : globalThis);
