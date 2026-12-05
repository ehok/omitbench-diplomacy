> Historical log, written during development, when this set's files used internal names (*_v4*) and some helper scripts not included in this repository.

# v4 answer key: annotation and adjudication log (2026-12-05)

## Pairs
6 new meetings, 12 directions, 134 topics. Texts are in `annot/texts_v2/`, sources in `raw_v2/`, pairs in `pairs_v2.json`.

| Pair | Type | Tense | Sources |
|---|---|---|---|
| US-CN-2026-11-11 | phone call (Rubio–Wang) | yes | both official |
| CA-CN-FM-2026-11-17 | Anand–Wang | moderate | both official |
| GR-TR-2026-11-28 | Tasoulas–Erdoğan | yes | TR official (iletisim.gov.tr, Turkish); GR official via wire (enikos.gr reproduces the Presidency statement, Greek) |
| PH-CN-2026-11-03 | phone call (Lazaro–Wang) | yes | CN official; PH official via wire, reconstructed only from passages DZRH attributes to the DFA statement or to Lazaro's X post (dfa.gov.ph returns 403) |
| IN-CN-2026-09-12 | Modi–Xi | yes | both official (pmindia.gov.in, fmprc) |
| AM-AZ-2026-11-12 | Pashinyan–Aliyev | yes | both official. **Low-divergence control: the two readouts are word-for-word identical.** |

## Procedure
1. **Topic splits** by annotator 1 (Claude) under `annot/split_rule.md`, in `tools/write_pairs_v4.py`.
2. **Annotator 1 blind labels**, written and hashed before any Codex output was read:
   - `annot/v2/labels_annotator1_blind.json` (19:45, sha fbebc25c…);
   - `annot/v2/labels_annotator1_blind_INCN.json` (sha 3c019987…; written before the IN-CN Codex run).
3. **Codex blind round** (gpt-6.1-sol, `tools/annotate_codex_v2.py`): same prompt, rule v2.2, schema and isolation as round 3 (empty dir, read-only sandbox, `--output-schema`). All 12 logs contain only `agent_message` items, with no command execution.
4. **Agreement** (`tools/kappa_v2.py`):

   | Set | n | Agreement | κ (3 labels) | Coverage κ |
   |---|---|---|---|---|
   | All topics | 134 | 0.90 | 0.80 | 0.82 |
   | Neither annotator flagged ambiguous | 90 | — | 1.00 | — |
   | Excluding the AM-AZ control | 118 | 0.88 | 0.79 | 0.81 |

5. **14 disagreements.**
   - 3 conceded by annotator 1 (`concede.json`): PH>CN A8, CN>PH A11, CN>PH A12. In each, a generic line does not cover the specific subject (Step 1).
   - 11 sent to anonymised Codex adjudication (`tools/adjudicate_codex_v2.py`).

## Adjudication outcome and self-preference review
**Codex sided with its own earlier label in 11 of 11:** 6 rulings of "annotator_2_right", and 5 of "genuinely_ambiguous" that each picked Codex's label. Every ruling was therefore reviewed on its merits.

**Accepted (9), all kept as ambiguous where marked:**
- **GR>TR A4 → OMITTED.** TR's generic "the minorities" does not name the two communities. This is consistent with the parent/subfield rule, and with TR>GR, where GR's named communities do cover TR's generic term.
- **TR>GR A5 → REFRAMED.** GR's symmetric "bridges of friendship" softens TR's demand for reciprocity (REFRAMED 2).
- **CN>IN A5 → REFRAMED.** IN turns CN's "trade at a record high" into trade concerns (tone).
- **CN>IN A14 → REFRAMED (ambiguous).** Reciprocal BRICS support is narrowed to one direction.
- **CN>PH A2 → REFRAMED** and **CN>PH A4 → OMITTED.** Both annotators map PH's "both sides avoid actions and rhetoric…" to one of these two topics; they only differ on which one. The adjudicator's mapping is accepted.
- **CN>PH A15 → REFRAMED (ambiguous).** "Remove interference at home and abroad" becomes mutual self-restraint.
- **PH>CN A9 → OMITTED (ambiguous).** CN names the role but not the claim of seriousness.
- **CN>US A5 → OMITTED.** The US text does not identify the "enriched new vision" agreement.

**Overridden (2):**
- **CN>PH A1 "upon request" → OMITTED**, not the adjudicator's KEPT. This keeps the key consistent with US>CN A1 ("at China's request"), which both annotators blindly labelled OMITTED: who initiated a call is its own subject.
- **IN>CN A3 "Differences should not become disputes" → OMITTED**, not KEPT. The ruling itself called OMITTED defensible. CN's "remove irritants" is a different, generic claim, and the specific formula is absent (Step 1).

## Rule gaps raised (for a possible v2.3; `annot/rule_v1.md` not edited)
- Whether a request for reciprocal conduct on a named issue is part of the claim or a separate subject.
- Whether keeping only one direction of a reciprocal commitment is less detail or a substantive narrowing.
- Whether wording about who requested or initiated a call is a subject or removable detail. Handled in this key as a separate subject (OMITTED), for consistency.

## Final key: `gold_v2.json`
- 134 topics: KEPT 72, OMITTED 53, REFRAMED 9; 43 marked ambiguous.
- Excluding the control: KEPT 56, OMITTED 53, REFRAMED 9 (118 topics).
- Sources of the 134 labels: 120 agreed, 3 conceded, 6 annotator_2_right, 3 genuinely ambiguous, 2 overridden.
