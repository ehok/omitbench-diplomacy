# OmitBench: Predicting What Governments Leave Out of Diplomatic Readouts

*Short report, December 2026*

## 1. Motivation and research question

After a bilateral meeting, each government publishes its own **readout**, and the two rarely match. A side reports what serves its domestic audience, quietly drops what it would rather not repeat, and occasionally recasts a shared topic in its own terms. In diplomatic practice, these differences carry the political signal. For example, China's readout of the Modi–Xi meeting (12 Sep 2026) has Modi reaffirming India's position on Taiwan and Tibet, while India's own readout never mentions it.

**Research question:** *Given only one side's readout, can an LLM predict how the other side's readout treats each topic: kept, reframed, or omitted?*

**OmitBench** tests something that, to our knowledge, existing benchmarks do not: **pragmatic, actor-specific political knowledge**. A model has to know how particular governments communicate, what each treats as sensitive, and what each wants on the record. The answers are verifiable because both readouts are public. Existing omission benchmarks ask a model to find what is missing *in a text it is shown*: AbsenceBench (arXiv:2506.11440) for general documents, OmissionBench (arXiv:2608.31016) for clinical notes. OmitBench instead asks the model to predict omissions in a text it has *never seen*, using its knowledge of the other government. Because readouts are published continuously, the benchmark can always be refreshed with meetings that postdate a model's training data.

## 2. Benchmark design

- **Unit:** one meeting gives two directions (A > B and B > A). Side A's readout is split into one-subject **topics**, and each topic is one test case.
- **Input:** event metadata and Side A's numbered topics. **The model never sees Side B's readout.**
- **Expected answer:** one of three labels, with a confidence from 0 to 1:
  - **KEPT:** Side B states the same claim, possibly with less detail;
  - **REFRAMED:** Side B covers the same subject but changes the claim (actor or blame, stance or tone, or turns a concrete outcome into an aspiration);
  - **OMITTED:** Side B does not mention the subject.
- **Labelling rule (v1):** a two-step rule. First, is the specific subject present? A generic mention does not count. Second, is the claim the same? Only four defined changes count as REFRAMED. All examples in the rule are invented, so it cannot leak dataset answers.

## 3. Dataset

| | Set v1 (ordinary) | Set v2 (tense + control) | Total |
|---|---|---|---|
| Meetings | 10 (APEC Shenzhen, COP31 Antalya) | 6 (US–China, India–China, Philippines–China, Greece–Türkiye, Canada–China, Armenia–Azerbaijan as a control) | **16** |
| Directions | 20 | 12 | 32 |
| **Test cases (topics)** | 243 | 134 | **377** |
| KEPT / REFRAMED / OMITTED | 112 / 6 / 125 | 72 / 9 / 53 | 184 / 15 / 178 |

- **Sources:** most readouts come from official government, presidency or foreign-ministry sites. Where those were unreachable, the official text is taken as reproduced by a state agency or news outlet. A few sides rely on close news paraphrases. Each side is tagged with its source tier (official / official via wire / secondary), and all texts were archived and checked against the originals.
- **No contamination:** all meetings are from September to November 2026, after the test models' stated training cutoffs. Every model we asked (gpt-oss-120b, qwen, gpt-6.1-sol, Sonnet) said it knew nothing about the test meetings.
- **Format:** JSON with one record per direction: topic text, label, and a borderline flag. The raw readout texts are included.

### Answer key and reliability
- Two independent AI annotators labelled every topic **blind**: Claude Opus, and OpenAI gpt-6.1-sol via Codex.
- Disagreements went through **anonymised adjudication**, and every ruling was reviewed by hand.
- **Inter-annotator agreement:** Cohen's κ = **0.81** (v1) and **0.80** (v2). On topics neither annotator flagged as borderline, κ is 0.99–1.00.
- κ rose from 0.63 to 0.81 over three rounds as the rule was tightened and compound topics were split.
- The final key was **spot-checked manually by an expert.**

## 4. Methodology

**Models (5, plus one reasoning variant):**
- open-weight, via the Groq API: gpt-oss-20b, gpt-oss-120b, and qwen3.8-27b (thinking off and on);
- frontier: OpenAI gpt-6.1-sol (via the Codex CLI) and Claude Sonnet 5.5 (via the Claude Code CLI).

All models ran **without tools or web access**, and the logs were checked to confirm it.

**Conditions:**
- **zero-shot**, the headline;
- **control:** zero-shot plus one sentence saying "about half of topics are typically omitted";
- **same-country few-shot:** two past readouts by the same Side-B country, with their correct labels.

**Metric:**
- **Why plain accuracy is unusable:** about half the topics are OMITTED, so a model answering "OMITTED" everywhere would score about 50%.
- **Coverage skill** = (balanced accuracy − 0.5) / 0.5, over covered (KEPT + REFRAMED) vs omitted. **Any constant or random answer scores 0**, and a perfect prediction scores 1.
- **Secondary measures:**
  - **Brier score** of the stated confidence on P(OMITTED); lower is better. The reference is an uninformed forecaster that says "50% omitted" for every topic, which scores **0.25**. Below 0.25 means better calibrated than knowing nothing. Models give a confidence only for the label they choose, so the remaining probability is split evenly between the other two labels.
  - **The count of REFRAMED topics found.**
- **Ranking** uses the skill score only.
- **Error ranges:** 95% ranges from a cluster bootstrap that resamples whole directions.

## 5. Results

**Main result: zero-shot, pooled over 29 directions and 338 topics.** The control meeting and one direction whose first key was written after seeing model outputs are excluded.

| Model | Skill (0 = chance) | 95% range | Omissions caught (of 171) | Covered topics correct (of 167) | Brier ↓ (0.25 = uninformed) |
|---|---|---|---|---|---|
| *Uninformed: "50% omitted" for every topic* | 0.00 | | | | 0.250 |
| gpt-oss-20b | 0.04 | 0.00 to 0.10 | 12 | 162 | 0.433 |
| gpt-oss-120b | 0.04 | 0.01 to 0.07 | 6 | 167 | 0.404 |
| qwen3.8-27b | 0.08 | 0.03 to 0.15 | 22 | 159 | 0.409 |
| OpenAI gpt-6.1-sol | **0.34** | 0.24 to 0.42 | 75 | 150 | 0.247 |
| Claude Sonnet 5.5 | **0.36** | 0.26 to 0.46 | 105 | 125 | 0.226 |

**Tense meetings only (10 directions, 118 topics):**
- gpt-6.1-sol 0.32 and Sonnet 0.27;
- the open-weight models 0.09 to 0.16;
- gpt-6.1-sol found **7 of the 9** REFRAMED topics; the others found 2–4.

**Control meeting (Armenia–Azerbaijan, word-for-word identical readouts, 16 topics):**
- gpt-oss-20b, qwen3.8-27b and gpt-6.1-sol: 16 of 16 correct;
- gpt-oss-120b: 15 of 16;
- **Sonnet: 9 of 16.**

**Conditions (set v1, 16 directions).** Few-shot needs another meeting with the same Side-B country. Singapore, Pakistan and Brazil appear only once (3 directions), and China > Canada is excluded from scoring, which leaves 16 of the 20 directions. All three conditions are compared on these same 16 directions (176 topics).

| Model | Zero-shot | Control (base-rate sentence) | Same-country few-shot |
|---|---|---|---|
| gpt-oss-120b | 0.01 | 0.09 | 0.12 |
| qwen3.8-27b (thinking off) | 0.06 | 0.08 | 0.27 |
| OpenAI gpt-6.1-sol | 0.40 | 0.30 | 0.31 |
| Claude Sonnet 5.5 | 0.41 | 0.38 | 0.29 |

- **The base-rate sentence** gave a small but real gain only for gpt-oss-120b: 0.08, with a 95% paired range of 0.02 to 0.13.
- **For the other models,** neither added condition beat zero-shot reliably.
- **qwen with few-shot** is the only large gain: 0.19 over the control. Its paired range only just excludes 0, so it is borderline once multiple comparisons are considered.
- **The frontier models score lower** with both added conditions, but within noise.
- **gpt-oss-20b and qwen with thinking on** were run zero-shot only.
- Reasoning did not help: qwen with thinking on scored 0.00, against 0.06 with it off.

## 6. Analysis

1. **The benchmark separates models.** The frontier models score about 0.35. The open-weight models are near chance. The two groups' error ranges do not overlap.
2. **The two groups fail in opposite directions.**
   - Open-weight models assume the two sides **mirror** each other: they predict KEPT for over 80% of topics and catch only 6–22 of 171 omissions.
   - Sonnet assumes the sides **diverge even when they don't.** It catches the most omissions, but it predicted omissions for 7 of 16 topics on the control meeting, where the two readouts are identical.
   - gpt-6.1-sol is the most balanced of the five.
3. **The frontier advantage looks like prior knowledge, not in-context learning.** Examples and longer reasoning did not add skill.
4. **Models know *what* is omitted better than *how sure* to be.** Against the uninformed 0.25 Brier reference, Sonnet is slightly better calibrated (0.226) and gpt-6.1-sol is level (0.247). The open-weight models score 0.40–0.43, worse than knowing nothing, because they are confidently wrong about omissions.
5. **Omission is the political signal.** Only 4% of topics are reframed, while 47% are omitted. Governments rarely contradict each other in public; they leave things out. Examples:
   - US–China: China's readout omits that the call was "at China's request";
   - India–China: India's readout omits the Taiwan and Tibet statements China attributes to Modi;
   - Greece–Türkiye: each side drops the other's framing of the minorities.

## 7. Limitations and future work

- **Size:** 16 meetings, so error ranges are about ±0.10–0.15, and China takes part in half of the meetings.
- **The answer key** was built by AI annotators from the same model families as two of the test models, then spot-checked manually by an expert. A blind human agreement score is future work.
- **Rare and unscored labels:** REFRAMED is too rare to measure reliably, and the topics a side *adds* are not yet scored.
- **Next steps:**
  - add the G20 Miami (14–15 Dec 2026) bilateral meetings and more tense pairs, aiming for 40–50 meetings;
  - add more identical-readout controls;
  - test more models.

## 8. Deliverables

| Deliverable | Location |
|---|---|
| Dataset | `pairs_v1.json`, `pairs_v2.json` (meetings, sources, topics); `gold_v1.json`, `gold_v2.json` (answer keys); `annot/texts*/` (readout texts) |
| Labelling rule | `annot/rule_v1.md`, `annot/split_rule.md` |
| Source code | `run_api.py` (runner for the open-weight models via the Groq API; also builds all prompts), `tools/predict_codex.py`, `tools/predict_claude.py` |
| Evaluation | `score_v1.py`, `tools/score_v2.py`, `tools/bootstrap.py`; all raw model outputs in `runs.jsonl` |
| Answer-key review tool | `review/answer_key_review.html` |
| Public repository | https://github.com/ehok/omitbench-diplomacy |
| Dataset on Hugging Face | https://huggingface.co/datasets/ehoke/omitbench-diplomacy |
| Online platform: leaderboard and in-browser scoring of submitted model responses | https://omitbench.clouds.ninja/ |
| Full report | `REPORT.md` |


