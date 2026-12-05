# OmitBench: Predicting What Governments Leave Out of Diplomatic Readouts

After a bilateral meeting, each government publishes its own **readout**, and the two rarely match. **OmitBench** asks a model: *given only one side's readout, how does the other side's readout treat each topic? Is it **KEPT**, **REFRAMED** or **OMITTED**?* The model never sees the other side's text, so it must rely on its knowledge of how that government communicates.

- 🌐 **Online leaderboard and scoring page:** https://omitbench.clouds.ninja/. Upload your model's predictions to get its score; everything runs in the browser.
- 🤗 **Dataset on Hugging Face:** https://huggingface.co/datasets/ehoke/omitbench-diplomacy
- 📄 **Short report:** [REPORT_SHORT.md](REPORT_SHORT.md), covering motivation, design, methodology and results.
- 📚 **Full report:** [REPORT.md](REPORT.md)
- 🔎 **Answer-key review tool:** [review/answer_key_review.html](review/answer_key_review.html). Open it locally in a browser.

## Dataset at a glance

| | v1 (ordinary meetings) | v2 (tense meetings + 1 control) | Total |
|---|---|---|---|
| Meetings | 10 (APEC Shenzhen, COP31 Antalya) | 6 (US–China, India–China, Philippines–China, Greece–Türkiye, Canada–China, Armenia–Azerbaijan control) | **16** |
| Directions (A > B) | 20 | 12 | 32 |
| **Test cases (topics)** | 243 | 134 | **377** |
| KEPT / REFRAMED / OMITTED | 112 / 6 / 125 | 72 / 9 / 53 | 184 / 15 / 178 |

- **Dates:** all meetings are from September to November 2026, after the test models' stated training cutoffs.
- **Answer key:** two blind AI annotators (Claude Opus and OpenAI gpt-6.1-sol via Codex), anonymised adjudication, and a manual spot-check by an expert.
- **Agreement:** Cohen's κ = 0.81 (v1) and 0.80 (v2).



## Results (zero-shot, 29 directions, 338 topics)

Skill = (balanced accuracy − 0.5) / 0.5 on covered vs omitted: **0 = chance or any constant answer**, 1 = perfect.

| Model | Skill | 95% range | Omissions caught (of 171) | Covered topics correct (of 167) | Brier ↓ (0.25 = uninformed) |
|---|---|---|---|---|---|
| *Uninformed: "50% omitted" for every topic* | 0.00 | | | | 0.250 |
| gpt-oss-20b | 0.04 | 0.00 to 0.10 | 12 | 162 | 0.433 |
| gpt-oss-120b | 0.04 | 0.01 to 0.07 | 6 | 167 | 0.404 |
| qwen3.8-27b | 0.08 | 0.03 to 0.15 | 22 | 159 | 0.409 |
| OpenAI gpt-6.1-sol | **0.34** | 0.24 to 0.42 | 75 | 150 | 0.247 |
| Claude Sonnet 5.5 | **0.36** | 0.26 to 0.46 | 105 | 125 | 0.226 |

The ranking uses skill only. Brier measures calibration: an uninformed "50%" forecast scores 0.25. Only Sonnet beats it, and only slightly; the open-weight models are confidently wrong.

**The two groups fail in opposite ways:**
- the open-weight models assume the two sides mirror each other, so they predict KEPT almost everywhere;
- Sonnet assumes the sides diverge even when they don't. On a control meeting with word-for-word identical readouts, it predicted omissions for 7 of 16 topics.

## Repository layout

| Path | Contents |
|---|---|
| `pairs_v1.json`, `pairs_v2.json` | meetings, sources (URL, issuer, source tier) and Side-A topics (`topics_v3`) |
| `gold_v1.json`, `gold_v2.json` | **answer keys**: per direction, per topic `label`, `ambiguous` |
| `annot/texts_v1/`, `annot/texts_v2/` | readout texts used for annotation |
| `raw_v1/`, `raw_v2/` | archived source pages (HTML and extracted text) |
| `annot/rule_v1.md`, `annot/split_rule.md` | labelling rule (v1) and topic-splitting rule |
| `annot/v1/`, `annot/v2/` | per set: annotator 1's blind labels (`labels_annotator1*.json`), the second annotator's prompts, outputs and logs (`prompts/`, `out/`, `logs/`), and adjudication rulings (`adjud/`) |
| `run_api.py` | runner for OpenAI-compatible APIs, used here for the three open-weight models via Groq; it also builds the prompts for all conditions. DeepSeek support remains from an earlier pilot. |
| `tools/predict_codex.py`, `tools/predict_claude.py` | runners for Codex and Claude via their CLIs, isolated (no tools, no web) |
| `score_v1.py`, `tools/score_v2.py`, `tools/bootstrap.py` | scoring and cluster-bootstrap error ranges |
| `runs.jsonl` | **every model run**: prompt, raw output, parsed prediction and settings. It also contains an earlier DeepSeek pilot (older topic split), which is not scored in the reports. |
| `docs/` | the static website (leaderboard, in-browser scoring, `prompts.jsonl`, `submission_example.json`); rebuild the data with `python3 tools/build_site.py` |

## Evaluate your own model

**Quickest route:** download `prompts.jsonl` from the [website](https://omitbench.clouds.ninja/), run your model on each prompt, and upload a JSON file in the format of `docs/submission_example.json`. The page scores it against the answer key, with the same rules as the Python scorers. To use the scripts instead:

1. **Build the prompts.** For example:

   ```
   python3 run_api.py --item TR-IR-2026-11-12 --a TR --dry-run
   ```

   - For set v2 meetings, add `--pairs pairs_v2.json`.
   - `--cond base` gives the control and `--cond fewshot` the same-country few-shot condition.
2. **Run your model** on each prompt. The expected output is:

   ```json
   {"per_topic": [{"id": "A1", "label": "KEPT|REFRAMED|OMITTED", "confidence": 0.8}, ...]}
   ```

3. **Append one line per direction to `runs.jsonl`** with these fields:
   - `item_id`, e.g. `"TR-IR-2026-11-12:TR>IR"`;
   - `cond`: `"full"`, `"base"` or `"fewshot"`;
   - `tag`: your run name;
   - `model`;
   - `thinking`: `false`, or `true` with non-empty `reasoning_content`;
   - `valid`: `true`;
   - `topics`: `"v3"` (internal topic-list version, the same for set v1 and set v2);
   - `pred`: the JSON above.
4. **Score:**

   ```
   python3 score_v1.py --tag YOURTAG                     # set v1
   python3 tools/bootstrap.py --tag YOURTAG              # skill with 95% ranges
   python3 tools/score_v2.py                             # set v2 (tags groq_v4 / codex_v4 / claude_v4; edit TAGS to add yours)
   ```

To run the providers directly (standard library only):

```
GROQ_API_KEY=... python3 run_api.py --provider groq --model qwen/qwen3.8-27b --item TR-IR-2026-11-12 --a TR --max-tokens 2000 --tag mytest
python3 tools/predict_codex.py TR-IR-2026-11-12 TR full     # needs the Codex CLI
python3 tools/predict_claude.py TR-IR-2026-11-12 TR full    # needs the Claude Code CLI
```

## Notes

- **Readout texts** are public statements by the respective governments, reproduced for research. All rights remain with the original publishers. Some sides come via state agencies or news outlets; each side's tier is recorded in `pairs_*.json`.
- **Excluded direction:** CN-CA-2026-11-17:CN>CA is excluded from set v1 scoring, because its first answer key was written after model outputs had been seen.
- **Name:** this project is unrelated to other projects that use the name "OmitBench".
- **Code licence:** MIT (see `LICENSE`).
