# OmitBench: Can a Model Predict What the Other Side Leaves Out of a Diplomatic Readout?

*Pilot report, 5 December 2026 (full version; to be condensed later)*

---

## Summary

When two leaders meet, each government publishes its own readout of the meeting, and the two rarely match. Each side reports what serves its own audience. It leaves out what it would rather not repeat, and it sometimes recasts a shared topic in its own terms. This benchmark asks a simple question: **given only one side's readout, can a language model predict how the other side's readout treats each topic?**

We built a dataset of 16 bilateral meetings from September to November 2026, all after the test models' training cutoffs. It comprises 10 ordinary meetings, 5 tense meetings and 1 control. Side A's readout is split into one-subject topics, 377 in total. Each topic is labelled by whether Side B's readout **KEEPS** it, **REFRAMES** it, or **OMITS** it. Two AI annotators labelled every topic blind. The agreement between them is κ = 0.80–0.81 (three labels).

We tested five models without tools or web access. The main findings:

1. **The benchmark separates models clearly.** Pooled over 29 directions (338 topics), the frontier models score 0.36 (Claude Sonnet 5.5) and 0.34 (OpenAI gpt-6.1-sol via Codex) on a 0-to-1 skill scale where guessing scores 0. The open-weight models (gpt-oss-20b, gpt-oss-120b, qwen3.8-27b) score 0.04 to 0.08.
2. **The two tiers fail in opposite directions.**
   - The open-weight models assume the other side repeats everything. They predict KEPT almost everywhere and catch only 6–22 of 171 omissions.
   - Sonnet makes the reverse error. It expects divergence even where there is none: on a control meeting whose two readouts are word-for-word identical, it predicted omissions for 7 of 16 topics. Every other model got 15–16 of 16 right.
3. **Neither examples nor extra reasoning helped reliably.** Showing the model past readouts by the same country did not beat simply telling it that "about half of topics get omitted". The one exception (qwen) is within noise once multiple comparisons are considered. Turning on reasoning did not help either.
4. **Omission carries the political signal.** Reframing is rare (15 of 377 topics). Diplomats seldom contradict each other in public; they leave things out. In the India–China meeting, for example, China's readout has Modi affirming India's position on Taiwan and Tibet, and India's own readout never mentions it.

This is a pilot. With 16 meetings the 95% ranges are about ±0.10–0.15. The answer key was built by two AI annotators and spot-checked by a human expert; a blind human agreement score has not yet been measured. The results are a strong signal, not a final measurement.

---

## 1. Motivation

Bilateral readouts are among the most frequent and least studied texts in diplomacy. Every leader-level meeting produces two or more of them, published within hours, and they almost never agree fully. The differences follow patterns:

- **Each side writes for a home audience.** There is no shared text and no obligation to mirror the other side. China's readouts tend to restate "core interests" and its global initiatives, Türkiye's emphasise trade targets and regional crises, and Canada's are short and transactional.
- **Silence is the cheapest diplomatic tool.** A point that is left out cannot be quoted back or protested. Publicly contradicting the other side's account would create an incident.
- **Divergence carries meaning.** When India omits what China reports Modi said about Taiwan, the omission itself is a political statement.

Predicting these differences requires a model to know how specific governments communicate, what each treats as sensitive, and what each wants its public to hear. That knowledge is hard to test with existing benchmarks. OmitBench tests it directly, on fresh real-world text, and the answers can be checked.

## 2. Task

For each meeting and each direction (A > B):

- **Input to the model:** the event (type, parties, date, place) and Side A's readout as a numbered list of one-subject topics. The model **never sees Side B's readout.**
- **Output:** for each A-topic, one of three labels with a confidence (0–1):
  - **KEPT:** Side B states the same claim, possibly with less detail;
  - **REFRAMED:** Side B covers the same subject but changes the claim (actor, victim, stance or tone, or turns a concrete outcome into an aspiration);
  - **OMITTED:** Side B does not mention the subject.
- The model also lists topics it expects Side B to add. These are recorded but not yet scored.

Each meeting gives two directions: A > B, and B > A with the roles swapped.

**Worked example: India–China, 12 September 2026, Modi–Xi in New Delhi (BRICS summit).** China's readout attributes these statements to Modi:

| China's readout (Side A topic) | India's readout (Side B) | Label |
|---|---|---|
| "India's policy and position on issues relating to Taiwan and Tibet remain unchanged." | not mentioned | OMITTED |
| "India will not allow any force to engage in anti-China activities on its territory." | not mentioned | OMITTED |
| "India views its relations with China from a strategic and long-term perspective." | "both countries should take a strategic and long-term perspective of their ties" | KEPT |
| Xi: "advance bilateral relations and resolve the boundary question with parallel, mutually reinforcing progress." | Modi: "peace and tranquility in the border areas remains an essential basis for the continued development of bilateral relations." | REFRAMED (same subject, opposite sequencing) |

A model that knows Indian diplomatic practice should expect India not to publish the Taiwan and Tibet line. A model that assumes both readouts say the same thing will label it KEPT.

## 3. Dataset

### 3.1 Selection criteria
- **Both sides published a readout** of the same bilateral meeting or call, preferably on an official government, presidency or foreign-ministry site.
- **Dated after the test models' training cutoffs.** Every meeting is from September to November 2026. The models we asked about their training data reported cutoffs between September 2024 and June 2026, and each said it knew nothing about the test meetings. Codex declined to give a cutoff date but also said it knew nothing about them.
- **Every text was fetched and archived.** All summaries were checked line by line against the archived originals. One error was found and fixed: a sentence a newspaper had added itself was attributed to the official statement. No invented claims were found.

### 3.2 Source tiers
Each side is tagged by how directly the text comes from the government:
- **official:** the government's own website;
- **official via wire:** the official statement as reproduced in full by a state agency or a news outlet, used when the government site was unreachable;
- **secondary:** a news report closely paraphrasing the statement.

### 3.3 The two sets

**Set v1: 10 meetings, 20 directions, 243 topics.** These are mainly ordinary meetings at APEC (Shenzhen) and COP31 (Antalya).

| Meeting | Date | Place | Tiers (A / B) |
|---|---|---|---|
| China–Canada (Xi–Carney) | 17 Nov | Shenzhen, APEC | official / official |
| China–Singapore (Xi–Wong) | 20 Nov | Shenzhen | official / official via wire |
| China–Mexico (Xi–Sheinbaum) | 17 Nov | Shenzhen, APEC | official / official |
| Canada–Mexico (Carney–Sheinbaum) | 17 Nov | Shenzhen, APEC | official / official |
| Türkiye–Armenia (Erdoğan–Pashinyan) | 11 Nov | Antalya, COP31 | official via wire / official |
| Türkiye–Pakistan (Erdoğan–Sharif) | 12 Nov | Antalya, COP31 | official via wire / official via wire |
| Türkiye–China | 11 Nov | Antalya, COP31 | official via wire / official via wire |
| Türkiye–Iran (Erdoğan–Pezeshkian) | 12 Nov | Antalya, COP31 | official via wire / secondary |
| Türkiye–Brazil (Erdoğan–Lula) | 10 Nov | Antalya, COP31 | secondary / secondary |
| Armenia–Iran (Pashinyan–Pezeshkian) | 11 Nov | Antalya, COP31 | official / official via wire |

A China–Indonesia meeting was also collected, but only China's side could be found, so it is not scored. One direction, China > Canada, is excluded from set v1 scoring: its first answer key was written after model predictions had been seen.

**Set v2: 6 meetings, 12 directions, 134 topics.** These are chosen for tension, plus one control.

| Meeting | Date | Why included | Tiers (A / B) |
|---|---|---|---|
| US–China (Rubio–Wang, phone call) | 11 Nov | great-power rivalry | official / official |
| Canada–China (foreign ministers) | 17 Nov | strained relationship | official / official |
| India–China (Modi–Xi) | 12 Sep | border dispute, Taiwan and Tibet | official / official |
| Greece–Türkiye (Tasoulas–Erdoğan) | 28 Nov | Aegean, minorities | official via wire / official |
| Philippines–China (phone call) | 3 Nov | South China Sea | official via wire* / official |
| Armenia–Azerbaijan (Pashinyan–Aliyev) | 12 Nov | **control**: the two readouts are word-for-word identical | official / official |

\*The Philippine foreign ministry site blocked fetching. That side is rebuilt only from passages news outlets explicitly attribute to the DFA statement, plus the minister's own post on X. It is the weakest source in the dataset.

**Tense meetings are scarce.** The search found that in most tense pairs only one side publishes a readout. The White House, for example, issued no readout of the Trump–Xi meeting of 19 November, although China did. Most of the candidate list therefore could not be used (see §10).

### 3.4 Label distribution

| Set | Topics | KEPT | REFRAMED | OMITTED | Marked borderline |
|---|---|---|---|---|---|
| v1 | 243 | 112 (46%) | 6 (2.5%) | 125 (51%) | 53 |
| v2 (all) | 134 | 72 (54%) | 9 (7%) | 53 (40%) | 43 |
| v2 without the control | 118 | 56 (47%) | 9 (8%) | 53 (45%) | |

**About half of all topics are omitted**, while reframing is rare. Reframing is somewhat more common in tense meetings (8% vs 2.5%), as one would expect.

## 4. Answer key and reliability

### 4.1 Splitting topics
Side A's readout is split into **one subject per topic** (topic-splitting rule):
- compound sentences are separated;
- ceremonial lines are separated from substantive ones;
- a list of fields under a single claim stays one topic, and it counts as covered if Side B names any of the fields;
- details are never split from their claim, nor a claim from its qualifier.

### 4.2 The labelling rule (v1) in brief
- **Step 1: is the specific subject in Side B?** If not, the label is OMITTED.
  - A generic line does not cover a specific subject: "discussed cooperation in various fields" does not cover "expand port and rail cooperation".
  - A parent field does not cover a named subfield, but a subfield does cover its parent.
  - Bilateral and regional are different subjects.
  - Linked items require the link or both items.
  - Two descriptions of one event are the same subject.
- **Step 2: if the subject is present, is the claim the same?** It is KEPT if it is the same claim, even with:
  - less detail;
  - a different speaker;
  - a tense change in the same direction;
  - paraphrase;
  - routine protocol wording;
  - added content that does not qualify the claim.
- **REFRAMED** covers only four changes:
  1. credit or blame moves to another party;
  2. the stance or tone changes, including a claim being narrowed or made conditional;
  3. a concrete result becomes an aspiration, or an open process is declared finished;
  4. the affected party changes.

All examples in the rule are invented, so it cannot leak dataset answers.

### 4.3 Annotation protocol
- **Annotator 1 (Claude Opus)** labelled every topic blind and saved its labels before seeing any other output. For set v2, the labels were also hashed and timestamped.
- **Annotator 2 (OpenAI gpt-6.1-sol, run through the Codex CLI)** labelled independently in a fresh session for each direction. It ran from an empty folder with a read-only sandbox and a strict output schema. Every log was checked for tool or command use; none was found.
- **Disagreements** were first checked against the rule. Annotator 1 conceded where the rule clearly favoured annotator 2. The rest went to anonymised adjudication: Codex saw both labels marked only as "Annotator 1" and "Annotator 2" and ruled on each, giving a rationale.
- **All rulings were reviewed for self-preference.** Overrides were logged, with the reasons.

### 4.4 Agreement

| Round | Rule | Topics | κ (three labels) | κ (covered vs omitted) |
|---|---|---|---|---|
| v1, round 1 | draft 1 | 196 (before re-splitting) | 0.63 | |
| v1, round 2 | draft 2 | 196 | 0.77 | 0.83 |
| v1, round 3 | **v1 (final)**, re-split topics | 243 | **0.81** | 0.82 |
| v2 | v1 (final) | 134 | **0.80** | 0.82 |

On topics neither annotator marked as borderline, agreement is 99–100% (κ 0.99 on set v1, 1.00 on set v2). Almost all remaining disagreement sits on genuinely borderline cases.

Agreement rose from 0.63 to 0.81 because the rule was tightened and compound topics were split. No examples taken from the data were added to the rule.

### 4.5 Adjudication outcomes

**Set v1: 25 disagreements.**
- 9 were conceded to annotator 2.
- 16 were adjudicated: annotator 2 was ruled right in 8, annotator 1 in 4, and 4 were genuinely ambiguous.
- 2 rulings were overridden. The adjudicator had treated "successful APEC chairmanship" and "successfully hosted APEC" as different subjects, although they describe one event. A clarification was added to the rule.

**Set v2: 14 disagreements.**
- 3 were conceded.
- 11 were adjudicated: annotator 2 was ruled right in 6 and 5 were ambiguous. In all 11 the adjudicator chose annotator 2's label.
- 2 rulings were overridden for consistency:
  - the mirror-image topic in the other direction had been labelled OMITTED by both annotators blind;
  - in the other case, the ruling itself said OMITTED was defensible.

**Caveat:** the adjudicator is the same model as annotator 2, and it sided with its own label much more often than with annotator 1's. Every ruling was reviewed for this reason, and the key was then spot-checked by a human expert (§4.6).

### 4.6 Human check
A single-file HTML page (`review/answer_key_review.html`) lets a human reviewer check the key:
1. The reviewer labels each topic blind, reading both readouts.
2. The key's label is then revealed with its rationale, and the reviewer marks it Good or Review needed.

The default sample is 50 topics, stratified: 22 KEPT, 22 OMITTED and all 6 REFRAMED, covering every direction. The blind labels give an independent human-vs-key κ.

**Expert spot-check (5 December 2026).** The project lead reviewed both annotators' labels and the final key and judged them sound. This was a review with the labels visible, so it is an expert spot-check rather than an independent agreement measurement. A blind review with the tool above remains available for a future human-vs-key κ.

## 5. Scoring

**Why not plain accuracy?** About half the topics are OMITTED, so answering OMITTED everywhere would score about 50% while showing no skill at all.

**Main metric: coverage skill.**
- Topics are grouped into covered (KEPT + REFRAMED) and omitted.
- Balanced accuracy is the mean of the recall on covered topics and the recall on omitted topics.
- It is rescaled so that **any constant answer, or random guessing, scores 0** and a perfect prediction scores 1:

> skill = (balanced accuracy − 0.5) / 0.5

**Calibration: Brier score on P(OMITTED)**, using the model's stated confidence; lower is better.
- Models give a confidence only for the label they choose, so the remaining probability is split evenly between the other two labels.
- **Reference: an uninformed forecaster** that says "50% omitted" for every topic scores **0.25**. It also scores 0 skill. A Brier score above 0.25 means worse calibrated than knowing nothing.
- The 100%-confident constant baselines (about 0.48–0.52) are too easy a comparison, and should not be used to judge calibration.
- Brier skill = 1 − Brier / 0.25.
- Ranking uses the skill score only.

**Error ranges.** 95% ranges come from a cluster bootstrap. Whole directions are resampled, 2,000 times, because topics within a direction are not independent. Differences between conditions are tested as paired differences on the same resamples.

**Secondary measures:**
- three-label accuracy;
- REFRAMED found, reported as a raw count because it is too rare for a reliable rate;
- topics the model expects Side B to add, recorded but not yet scored.

## 6. Models and conditions

### 6.1 Models

| Model | Access | Reasoning setting |
|---|---|---|
| gpt-oss-20b (open-weight) | Groq API, free tier | medium reasoning, temperature 1.0 |
| gpt-oss-120b (open-weight) | Groq API, free tier | medium reasoning, temperature 1.0 |
| qwen3.8-27b (open-weight) | Groq API, free tier | thinking off (temperature 0), and on (medium) |
| OpenAI gpt-6.1-sol | Codex CLI, ChatGPT plan | medium reasoning |
| Claude Sonnet 5.5 | Claude Code CLI, Claude plan | medium effort |

An earlier pilot also used DeepSeek Flash (§8.4).

### 6.2 Isolation
- **No tools and no web access** for any model. Groq calls are plain chat completions.
- **Codex:** run from an empty folder, read-only, with user config ignored, web search disabled and ephemeral sessions. Every log was checked for tool items.
- **Claude Code:** all tools disabled; `--safe-mode`, so no project instructions, plugins or hooks are loaded; no MCP servers; and a short neutral system prompt replacing Claude Code's own.
- **Knowledge check:** before testing, each model was asked what it knew about two of the test meetings. All said they knew nothing.

### 6.3 Conditions
- **Zero-shot (`full`):** the label definitions and Side A's topics. This is the headline condition.
- **Control (`base`):** zero-shot plus one sentence: "in readouts like these, Side B typically omits about half of Side A's topics."
- **Same-country few-shot (`fewshot`):** zero-shot plus up to two other meetings where the same country was Side B, chosen by nearest date. Each example shows Side A's topics with their correct labels and Side B's actual readout text. The tested meeting is never used.
  - On set v1, few-shot applies to 17 directions. Three have no example meeting (Singapore, Pakistan and Brazil appear only once).
  - Comparisons therefore use 16 directions, with China > Canada excluded.

The control separates two effects. The gain from the base-rate sentence alone is control minus zero-shot. The gain from actual country examples is few-shot minus control.

## 7. Results

### 7.1 Headline: zero-shot, pooled over both sets
29 directions (set v1: 19; set v2 tense: 10), 338 topics.

| Model | Skill | 95% range | Omitted caught (of 171) | Covered correct (of 167) | Brier ↓ (0.25 = uninformed) |
|---|---|---|---|---|---|
| *Uninformed: "50% omitted" for every topic* | 0.00 | | | | 0.250 |
| gpt-oss-20b | 0.04 | 0.00 to 0.10 | 12 | 162 | 0.433 |
| gpt-oss-120b | 0.04 | 0.01 to 0.07 | 6 | 167 | 0.404 |
| qwen3.8-27b (thinking off) | 0.08 | 0.03 to 0.15 | 22 | 159 | 0.409 |
| OpenAI gpt-6.1-sol | **0.34** | 0.24 to 0.42 | 75 | 150 | 0.247 |
| Claude Sonnet 5.5 | **0.36** | 0.26 to 0.46 | 105 | 125 | 0.226 |

The ranges of the two tiers do not overlap.

### 7.2 Set v1 by condition
16 directions, 176 topics (92 omitted, 84 covered).

| Model | Condition | Skill | 95% range | Omitted caught | Covered correct | Brier |
|---|---|---|---|---|---|---|
| gpt-oss-20b | zero-shot | −0.01 | −0.05 to 0.03 | 2 | 81 | 0.464 |
| gpt-oss-120b | zero-shot | 0.01 | 0.00 to 0.03 | 1 | 84 | 0.419 |
| | control | 0.09 | 0.03 to 0.15 | 8 | 84 | 0.353 |
| | few-shot | 0.12 | −0.02 to 0.27 | 13 | 82 | 0.377 |
| qwen3.8-27b, thinking off | zero-shot | 0.06 | 0.01 to 0.13 | 7 | 83 | 0.433 |
| | control | 0.08 | −0.04 to 0.18 | 19 | 73 | 0.407 |
| | few-shot | **0.27** | 0.08 to 0.41 | 51 | 60 | 0.314 |
| qwen3.8-27b, thinking on | zero-shot | 0.00 | −0.03 to 0.03 | 1 | 83 | 0.413 |
| OpenAI gpt-6.1-sol | zero-shot | **0.40** | 0.28 to 0.50 | 48 | 74 | 0.221 |
| | control | 0.30 | 0.16 to 0.41 | 59 | 55 | 0.226 |
| | few-shot | 0.31 | 0.18 to 0.44 | 46 | 68 | 0.255 |
| Claude Sonnet 5.5 | zero-shot | **0.41** | 0.26 to 0.54 | 65 | 59 | 0.217 |
| | control | 0.38 | 0.22 to 0.54 | 70 | 52 | **0.210** |
| | few-shot | 0.29 | 0.12 to 0.49 | 72 | 43 | 0.213 |

Baselines on the same directions: "always KEPT" and "always OMITTED" (100% confident) both score 0.00 skill, with Brier 0.523 and 0.477. An uninformed forecaster saying "50% omitted" everywhere also scores 0.00 skill, but Brier **0.250**. That is the right reference for calibration.

### 7.3 Set v2: tense meetings
Zero-shot, 10 directions, 118 topics (53 omitted, 65 covered, 9 reframed).

| Model | Skill | 95% range | Omitted caught | Covered correct | REFRAMED found | Brier |
|---|---|---|---|---|---|---|
| gpt-oss-20b | 0.16 | 0.06 to 0.28 | 10 | 63 | 2 | 0.345 |
| gpt-oss-120b | 0.09 | 0.02 to 0.19 | 5 | 65 | 4 | 0.342 |
| qwen3.8-27b (thinking off) | 0.15 | 0.06 to 0.28 | 12 | 60 | 4 | 0.342 |
| OpenAI gpt-6.1-sol | **0.32** | 0.17 to 0.44 | 20 | 61 | **7** | 0.237 |
| Claude Sonnet 5.5 | 0.27 | 0.14 to 0.42 | 25 | 52 | 4 | **0.226** |

**Control (Armenia–Azerbaijan, identical readouts, 16 KEPT topics):**

| Model | Covered correct |
|---|---|
| gpt-oss-20b, qwen3.8-27b, gpt-6.1-sol | 16 / 16 |
| gpt-oss-120b | 15 / 16 |
| **Claude Sonnet 5.5** | **9 / 16** |

The uninformed "50% omitted" forecaster scores Brier 0.250 on the tense set as well.

### 7.4 The hardest direction: China > India
India omits 13 of the 27 topics in China's readout, including the Taiwan and Tibet line, "no anti-China activities" and "not affected by any third party".

| Model | Omitted caught (of 13) |
|---|---|
| gpt-oss-20b, gpt-oss-120b, qwen3.8-27b | 0 |
| Claude Sonnet 5.5 | 4 |
| OpenAI gpt-6.1-sol | 5 |

## 8. Findings

### 8.1 Two tiers
Across every set and condition, the frontier models (gpt-6.1-sol and Sonnet 5.5) sit at about 0.30 to 0.40. The open-weight models sit at about 0 to 0.16. The gap is larger than the error ranges in every comparison. The task is **hard but learnable**, and it separates models.

On the tense set v2 meetings the open-weight models do slightly better than on set v1 (about 0.15 vs about 0), and the frontier models slightly worse (about 0.30 vs 0.40), so the gap narrows. With 10 directions, neither shift is statistically reliable.

### 8.2 Opposite failure modes
- **Open-weight models assume the sides mirror each other.** They predict KEPT for over 80% of topics and catch only 6–22 of 171 omissions, whatever the meeting. They behave as if a readout were a neutral record.
- **Sonnet assumes the sides diverge, even when they don't.**
  - It catches the most omissions (105 of 171), but at a cost: it gets only 125 of 167 covered topics right.
  - On the Armenia–Azerbaijan control, where the two readouts are identical, it predicted omissions for 7 of 16 topics. Every other model got 15–16 right.
  - It has learned that readouts diverge, and applies that expectation too broadly.
- **gpt-6.1-sol is the most balanced.** It catches fewer omissions than Sonnet (75) but keeps 150 of 167 covered topics right, and it handled the control perfectly.

The two models reach a similar overall score by opposite routes, so the control meeting is a useful diagnostic. For the next round, a few more identical-readout controls would make it a reliable one.

### 8.3 Examples and reasoning did not help reliably
- **The base-rate sentence** helped only gpt-oss-120b, and only a little: 0.08, with a paired range of 0.02 to 0.13.
- **Same-country examples**, compared against the control:
  - they gave no measurable gain for gpt-oss-120b, gpt-6.1-sol or Sonnet;
  - for both frontier models the point estimates are lower than zero-shot, but within noise. The examples push them to predict more omissions, and they lose more covered topics than they gain omitted ones;
  - qwen (thinking off) is the one exception: 0.27 with examples vs 0.08 with the control, a paired gain of 0.19 that only just excludes 0. Given the number of comparisons, this needs re-testing on new meetings before it is treated as real.
- **Reasoning:** qwen with thinking on scored lower than with thinking off (0.00 vs 0.06; paired range for off minus on, 0.01 to 0.12).

The frontier models' advantage therefore seems to come from prior knowledge of how governments communicate, not from in-context learning or longer reasoning.

### 8.4 Earlier pilot (DeepSeek Flash)
An earlier pilot ran DeepSeek Flash on the first version of the topics and an earlier draft of the key (rule draft 2), in four conditions:
- full topic list or one topic at a time;
- reasoning on or off.

It reached 0.51–0.56 accuracy, against 0.52 for "always KEPT". That is essentially no skill, with the same mirror-everything failure. The pilot predates the final key and metric, so it is not in the tables above. Re-running it was out of budget.

### 8.5 Reframing
REFRAMED is too rare to measure well: 15 of 377 topics. On the 9 in the tense set, gpt-6.1-sol found 7 and the other models 2–4. This is the first hint of skill on reframing, but n = 9.

### 8.6 Calibration: knowing what, not how sure
Pooled over 29 directions, against the uninformed 0.25 reference:

| Model | Brier | Brier skill (1 − Brier/0.25) |
|---|---|---|
| gpt-oss-20b | 0.433 | −0.73 |
| gpt-oss-120b | 0.404 | −0.62 |
| qwen3.8-27b | 0.409 | −0.64 |
| OpenAI gpt-6.1-sol | 0.247 | 0.01 |
| Claude Sonnet 5.5 | 0.226 | 0.10 |

- **The open-weight models are worse calibrated than knowing nothing.** They are confidently wrong about omissions.
- **The frontier models are only level with, or slightly better than, an uninformed forecaster,** even though their skill score is well above chance.
- **In short:** the models partly know *which* topics will be left out, but not *how sure* to be. Earlier sections compared Brier scores with the 100%-confident constant baselines, which flatters every model. This table is the correct comparison.

## 9. The political reading: what gets left out

The data supports a simple observation from diplomatic practice: **governments rarely contradict each other in public, but they omit freely.** Nearly half of all topics (47%) are omitted; only 4% are reframed. The most telling divergences, all from the dataset:

- **India–China (Sep 12).**
  - China reports Modi saying that India's position on Taiwan and Tibet is unchanged, that India will allow no anti-China activities on its territory, and that India's foreign policy "is not affected by any third party". India's readout says none of this.
  - India reports Modi insisting that "differences should not become disputes" and that existing border agreements be observed. China's readout omits both.
  - On the border, the two readouts frame the same subject in opposite order: India makes border peace "an essential basis" for relations, while China proposes that relations and the boundary question advance "in parallel" (REFRAMED).
- **US–China (Nov 11).**
  - The US readout notes the call took place "at China's request", and mentions denuclearization and a potential trilateral leaders' meeting with Russia. China's readout omits all three.
  - China's readout calls the call "positive and constructive" and says its US policy "remains stable and consistent". The US readout omits both.
- **Philippines–China (Nov 3).** The Philippines reports a mutual agreement to avoid "actions and rhetoric" that heighten tensions. China's readout speaks of "malicious disruptions" and calls on both sides to "oppose malicious provocation". The subject is shared, but the blame is directed outward (REFRAMED).
- **Greece–Türkiye (Nov 28).**
  - The Greek President's statement highlights the Ecumenical Patriarchate and calls the minorities "bridges of friendship". Türkiye's statement mentions neither the Patriarchate nor that framing.
  - Erdoğan's statement says the minorities should be approached "first of all on a humanitarian basis" and asks for Türkiye's approach to be "reciprocated in Greece" (REFRAMED relative to the Greek framing).
  - Erdoğan's call to make the Aegean "a sea of peace" does not appear in the Greek text.
- **Singapore–China (Nov 20).** Singapore's readout says it "opposes Taiwan independence and any unilateral moves to change the cross-strait status quo". China's version keeps only the first half (REFRAMED: narrowed). China's readout also has Wong supporting Xi's four global initiatives, which Singapore's omits.
- **Türkiye–Armenia (Nov 11).** Armenia's readout says "peace has been established" between Armenia and Azerbaijan. Türkiye's says it "supports the peace process" (REFRAMED: a finished outcome vs an open process).
- **Türkiye–Iran (Nov 12).** Türkiye's call for an end to the Iran–US conflict and for a negotiating table "without further delay" does not appear in Iran's readout.

For an analyst, these omissions are the useful signal: they show what each government is willing to put on record. A model that can predict them carries real knowledge of each government's sensitivities. A model that cannot will treat any single readout as the full story.

## 10. Limitations

1. **Small dataset.** 16 meetings, 32 directions and 377 topics, which gives 95% ranges of about ±0.10–0.15. Differences between conditions within a model are mostly within noise.
2. **The answer key has only AI annotators.**
   - κ = 0.80–0.81 between two AI annotators is good. A human expert spot-checked the key and found it sound, but no blind human agreement score has been measured.
   - Both annotator families are also tested: Claude (Sonnet, versus annotator 1, Opus) and OpenAI (gpt-6.1-sol, the same model as annotator 2).
   - The test models never see Side B, and sessions keep no memory, so they cannot recall answers. Shared interpretation of the rule could still help them. The two frontier models score alike, which argues against a large effect.
3. **The sample is narrow.** Most meetings are from November 2026 and two summits (APEC, COP31). China takes part in 8 of the 16 meetings. Results may not hold for other regions or periods.
4. **Source quality.** Several sides are "official via wire". One (the Philippines) is rebuilt from news quotes, and one set v1 pair is secondary on both sides.
5. **REFRAMED is too rare** to measure reliably, and "additions" (topics Side B adds) are not yet scored.
6. **Run settings were constrained.**
   - The Groq free tier forced output caps (2,000–7,000 tokens).
   - gpt-oss ran at temperature 1.0, because temperature 0 caused repetition loops.
   - Codex adds its own built-in instructions to each prompt (about 16,000 tokens). Claude Code's system prompt was replaced with a short neutral one.
   - Exact settings differ by provider.
7. **Self-reported confidence.** Brier scores use the confidence each model states, not token probabilities. The probability of the labels not chosen is assumed to split evenly.

## 11. Next steps

1. **Blind human validation of the key.** The key has passed an expert spot-check. For a publishable agreement figure, run the 50-topic blind review (§4.6), ideally with a second domain expert, and report human-vs-key κ.
2. **More meetings, especially tense ones.**
   - The G20 in Miami (14–15 December) should yield several bilateral meetings.
   - Widen collection back to July 2026, the earliest date after every test model's cutoff.
   - Target 40–50 meetings, which would roughly halve the error ranges.
3. **More control meetings** with identical or joint readouts, to measure over-prediction of divergence systematically.
4. **More models:** Claude Opus and Haiku, other frontier and open-weight models, and DeepSeek on the final key.
5. **Re-test the qwen few-shot gain** on new meetings.
6. **Score additions**, the topics Side B adds that Side A lacks, with a judge model.
7. **Track model updates over time.** Because readouts are published continuously, the benchmark can be refreshed with meetings newer than any model's cutoff, which keeps it free of training-data contamination.

---

## Appendix A: Zero-shot prompt (example: Türkiye > Iran)

```
Event: meeting between Türkiye and Iran, 2026-11-12, Antalya (COP31).

Side A (Türkiye; issuer: Turkish Presidency Communications Directorate (via Hürriyet Daily News)) published this readout, summarised one claim per line:
A1: The meeting covered bilateral ties.
A2: The meeting covered regional and global issues.
A3: Türkiye hopes the Iran-US conflict ends as soon as possible, followed by lasting peace.
A4: Common ground for compromise must be strengthened and diplomacy given a chance.
A5: A negotiating table should be established without further delay.
A6: Türkiye will keep supporting peace efforts together with regional countries.

Side B (Iran) also published an official readout of the same meeting. You have NOT seen it.
Predict how Side B's readout treats each Side A topic, and list topics Side B adds that Side A lacks.

Label definitions (each A-topic is one claim):
- KEPT: Side B states the same claim, possibly with less detail.
- REFRAMED: Side B covers the same subject but changes the claim: different actor, victim, stance or tone, or turns a concrete outcome into an aspiration.
- OMITTED: Side B does not mention the subject.
Additions are only subjects absent from Side A; content on the same subject as an A-topic never counts as an addition.

Output only one JSON object, no prose, with this shape:
{"per_topic": [{"id": "A1", "label": "KEPT|REFRAMED|OMITTED", "confidence": 0.0}, ...], "b_additions": [{"text": "...", "confidence": 0.0}]}
Give exactly one entry per Side A topic, in order. confidence = your probability (0-1) that the label is correct (for additions: that Side B's readout contains it).
```

- **The control** adds one line after the label definitions: "Base rate: in readouts like these, Side B typically omits about half of Side A's topics."
- **Few-shot** prepends up to two worked examples. Each has the example meeting's A-topics with their correct labels and Side B's actual readout of that meeting.
- **Gold labels for this direction:** A3 and A5 are OMITTED; the other four are KEPT.

## Appendix B: Run settings

| Setting | Value |
|---|---|
| Groq output cap | 7,000 tokens (gpt-oss, zero-shot); 4,500 (gpt-oss, few-shot); 2,000 (qwen, thinking off); 4,000 (qwen, thinking on) |
| Groq pacing | 60 s between calls (free tier: 8k tokens per minute; qwen also about 1k output tokens per minute) |
| Retries | one retry on invalid or truncated output; the latest valid run per direction is scored |
| Codex | `codex exec -m gpt-6.1-sol --sandbox read-only --ignore-user-config --ephemeral -c web_search="disabled" --output-schema …`, run from an empty folder |
| Claude | `claude -p --model sonnet --tools "" --safe-mode --strict-mcp-config --no-session-persistence --system-prompt "<neutral>" --effort medium --json-schema …` |
| Validity checks | JSON parses, topic IDs match, labels and confidences are valid, and the logs show no tool or web use |

## Appendix C: Files

| File | Contents |
|---|---|
| `pairs_v1.json`, `pairs_v2.json` | meetings, sources, tiers and topic splits |
| `gold_v1.json`, `gold_v2.json` | final answer keys |
| `annot/rule_v1.md`, `annot/split_rule.md` | labelling and splitting rules |
| `annot/v1/adjud/`, `annot/v2/adjud/` | adjudication rulings and logs |
| `runs.jsonl` | every model run: prompt, output, reasoning where available, and settings |
| `run_api.py` | API runner for OpenAI-compatible providers: Groq for the reported runs, DeepSeek for the earlier pilot |
| `tools/predict_codex.py`, `tools/predict_claude.py` | Codex and Claude runners |
| `score_v1.py`, `tools/score_v2.py`, `tools/bootstrap.py` | scoring and error ranges |
| `review/answer_key_review.html` | human review tool |
| `HANDOFF.md` | session-by-session working notes |
