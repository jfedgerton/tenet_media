# Pre-registration draft: machine labeling of stance (Tenet Media project)

DRAFT of Dec 9, 2026, for Jared's review. Values marked **[SET]** are decisions for the PI before anything is run on the dev set. Items marked **[OPEN]** need a decision or a check. Nothing in this document has been run.

## 1. Goal

The deployed classifier labels Russia and Ukraine stance (positive, neutral, negative, unmentioned) in about 147M podcast sentences. Its labels feed the H1 to H4 estimates through design-based supervised learning (DSL). The goal is the highest-quality deployed classifier, judged on human gold labels it never saw.

## 2. Data tiers

| Tier | Rows | Use | Never used for |
|---|---|---|---|
| Practice (tuning) | 274 supplementary rows (Josh + Jared, adjudicated) plus excluded pilot rows | Writing and revising prompts, choosing few-shot examples, reading errors | Any reported result |
| Dev | 465 rows (400 gold dev + 65 top-up dev) | One run of every candidate after prompts are frozen, selection of the winner, selection among BERT variants | Prompt edits after the selection run |
| Sealed | 1,691 rows (1,456 gold sealed + 235 top-up sealed) | One run of the chosen LLM, one run of the chosen BERT, and the DSL correction sample | Prompts, few-shot examples, training, any decision before the final run |

The practice tier was designated after human coding and before any model was run, so the designation could not respond to model performance. Gold and top-up rows carry known inclusion probabilities (gold_split_v1.csv, ua_topup_v2.csv) for DSL weighting.

## 3. Candidates (each runs once on dev, prompts frozen beforehand)

1. Llama, about 70B, single pass, codebook in the Halterman and Keith (2026) format.
2. Qwen, about 72B, single pass, same format, with a censorship check (refusal and response-length rates on the dev rows, Pan and Xu 2026).
3. The better of 1 and 2 in a step-by-step variant (target named, then rule or device, then stance).
4. Claude, single pass (reference).
5. LLM double coding. Llama and Qwen code independently. Agreement gives the label and Claude breaks ties.
6. All-model vote. Majority of Llama, Qwen and Claude, with Claude breaking three-way ties.
7. **[OPEN]** QLoRA fine-tuned 7 to 8B model, trained on the practice tier only (cross-fitted), as a fallback.

The LLM never sees the coder hints. Host and show names are masked in prompts. Decoding settings (temperature 0, maximum tokens, output schema) are fixed before the dev run and every raw output is logged.

## 4. Decision rule (applied on dev, fixed before scores are seen)

1. Eligibility. A candidate must (a) return a parseable label for at least 99 percent of rows, (b) reach recall of at least **[SET, proposed 0.5]** on the positive and negative classes for each target, and (c) show a signed error in treated shows after payment that differs from all other rows by no more than **[SET, proposed 0.05]**. Signed error is the share of errors in the pro-Russia direction (Russia too positive or Ukraine too negative) minus the share in the pro-Ukraine direction.
2. Ranking. Among eligible candidates, the highest macro-F1, averaged over the Russia and Ukraine four-class tasks, wins.
3. Ties. A paired bootstrap of the macro-F1 difference (1,000 resamples, seed 123) decides. If its 95 percent interval includes zero, the simpler candidate wins, in the order open single pass, open double coding, step-by-step, all-model vote, fine-tuned, Claude.
4. The same rule picks among BERT variants (base model, human labels only versus human plus LLM labels).

## 5. Scale-up

The winning LLM procedure labels the remaining rows of the 8,000-sentence sample (about 4,800 main rows, of which the 274 practice rows already have human labels). A Hugging Face RoBERTa or BERT model (seed 123) is trained on the practice and dev labels plus these LLM labels. Sealed rows never enter training.

## 6. Accept rule (sealed tier, one run each)

The chosen LLM and the chosen BERT each run once on the sealed tier. BERT is accepted if it passes (a) the Alternative Annotator Test (Calderon, Reichart and Dror 2025) with epsilon **[SET, proposed 0.15, the authors' rule of thumb for trained student annotators]**, (b) the per-class floors of section 4, and (c) the signed-error check of section 4. The LLM result is reported next to it. If BERT fails, the paper reports the failure and the fallback is decided and registered before any further sealed run.

**[OPEN] AAT reliability with two coders.** The authors' implementation runs with at least two human annotators on 50 to 100 items, but they call two annotators less reliable and recommend three (alttest README). Every gold row has two independent coders, so the test can run as designed. A third independent coder exists only for Jon Green's 200 sentences. Options are (a) run the AAT on all sealed rows with two coders and report it as such, (b) also run it on Jon's 200 sentences as a three-coder check, which would move his coding before the sealed test, or (c) add a third student code on a random subset of sealed rows.

## 7. Estimation and robustness

DSL (Egami et al. 2023) corrects BERT's labels with the sealed gold rows, weighted by their inclusion probabilities, for H1 to H4. Contestable codebook rules (collusion talk as pro-Russia, stop-aid arguments as anti-Ukraine, corruption entanglement) are switched one at a time and the estimates are shown as a specification curve. Robustness adds permutation tests and deliberate measurement error injected in treated shows after payment to find where the results break.

## 8. Gold reliability

Jon Green codes 200 gold sentences last, without hints and blind to adjudications, drawn by keyword stratum (150 that name Russia or Ukraine, 50 that name neither) with recorded inclusion probabilities. Alpha between his codes and the adjudicated labels, weighted back to the gold mix, is the gold reliability figure.

## 9. Not covered

The placebo targets (big tech, China, Supreme Court, Disney) have no labeling plan yet and are outside this registration.

## References (check every citation before filing)

Angelopoulos et al. 2023, Science. Baumann et al. 2025, arXiv. Burnham 2025, PSRM. Calderon, Reichart and Dror 2025, ACL. Egami, Hinck, Stewart and Wei 2023, NeurIPS. Halterman and Keith 2026, Political Analysis. Laurer et al. 2024, Political Analysis. Pan and Xu 2026, PNAS Nexus. Pangakis and Wolken 2024, NLP+CSS. Sprague et al. 2025, ICLR.
