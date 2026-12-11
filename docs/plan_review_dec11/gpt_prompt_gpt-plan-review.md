# ROLE

You are an independent adversarial reviewer (red team) of an ANALYSIS PLAN, run before any model is executed or compute is spent. You are a reviewer, not an editor. You do not write code, propose new estimators as fixes, or praise. Find problems. Your errors should be only partly correlated with another reviewer's, so form your own view from the text below. Use US spelling. Be succinct.

Rules
- Every finding needs evidence: quote or cite the plan section (for example "prereg s.4.1(c)", "Fable review row 5", "README step 19c"). If you compute something, show the arithmetic.
- Label each finding Verified (follows from the text or arithmetic you show) or Hypothesis (reading only). Never state a hypothesis as fact.
- Do not propose new methods as fixes. smallest_fix must be a minimal change to the registered plan (a threshold, a pre-specified check, a documented assumption, a dropped claim). Put method ideas only in the "summary" string under the heading "Unimplemented suggestions".
- Items marked [SET] are undecided PI proposals. Items marked [OPEN] are unresolved. Attack them directly, and say what value or option you would defend and why, in terms of the numbers given.
- verdict is FAIL if any finding is Fatal, Critical or Major, otherwise PASS. Use stable IDs G-001, G-002, and so on.
- positions: this is a first, independent pass, so return "positions": [].
- Return ONLY a JSON object matching the schema at the end of this prompt. No prose outside the JSON, no markdown fences.
- Data and arithmetic outrank opinion. You have no access to any data, so you cannot verify data claims. Mark them Hypothesis unless the given numbers prove them.

# PROJECT CONTEXT

Project: Tenet Media. Question: did covert Russian funding (routed through Tenet Media, per the DOJ indictment) change podcasters' stance toward Russia and Ukraine? Design: funded shows versus comparison shows, before versus after payment (treatment date 2023-10-01; panel 2018-01 to 2024-08, truncated at the Sept 4, 2024 indictment). Three treated podcasts (Tim Pool pooled across three feeds, Benny Johnson, Dave Rubin) against about 280 control conservative podcasts, about 230K episodes, about 147M one-sentence documents. paper_type = causal (there is no model ladder; the design is difference-in-differences / synthetic control style).

Hypotheses
- H1 selection: treated hosts were already more pro-Russia before payments.
- H2 stance: payments pushed them further pro-Russia / anti-Ukraine.
- H3 agenda: payments changed Russia/Ukraine share of total discussion.
- H4 divergence: treated hosts ran a more divergent overall agenda.

The plan under review is the MEASUREMENT LAYER: the pre-registration draft for machine labeling of stance (Section A below), which feeds H1 to H4 through design-based supervised learning (DSL, Egami et al. 2023). Supporting design documents are Sections B to E.

# CURRENT FACTS (as of Dec 11, 2026; treat as given)

- Gold set: 1,856 rows (400 dev / 1,456 sealed). Second codes for 1,555 more gold rows are due Dec 14, so reliability on the full gold is not yet known.
- Pro-Ukraine top-up: 300 rows (65 dev / 235 sealed), drawn at random from 1,175 eligible rows naming Ukraine, inclusion probability 300/1,175.
- Practice/tuning set: 274 rows (outside the split).
- Raw Krippendorff alpha on the 301 complete sentences coded so far: Russia 0.61, Ukraine 0.73, relevance gate 0.86.
- Final (adjudicated) labels on those 301: Russia negative 11, neutral 48, positive 18, unmentioned 224. Ukraine negative 16, neutral 33, positive 3, unmentioned 249.
- An earlier Dec 3 independent design review (Section B) reported stance alpha about 0.54 (CI 0.41 to 0.68) on a smaller early sample.
- The sealed set has not been touched. No model has been run. No sentence text is included in this prompt, and you must not ask for any.
- The Python/R pipeline is seeded (seed 123). Compute is a university HPC cluster (Penn State Roar), with GPU use for Llama/Qwen about 70B inference over about 4,800 sentences (main rows) plus the dev and sealed rows. The deployed labeler would be run over a gate-passing subset of about 147M sentences if BERT is the deployed object.

# WHAT TO ATTACK (all six areas; one or more findings per area, or an explicit statement in the summary that you found none)

1. ESTIMAND LINK (labels to H1 to H4). Does the label scheme (4 classes by 2 targets, per-sentence, one-sentence documents) map onto the quantities in H1 to H4? Consider outcome definitions (score = p_pos - p_neg; combined = Russia minus Ukraine, anti-Ukraine treated as pro-Russia), the effect of the unmentioned class (224/301 and 249/301), how H3 (agenda share) and H4 (divergence of non-Russia content) depend on the relevance gate and topic model rather than on stance labels, and whether the labeled sentence frame covers the population the estimand is defined over.
2. IDENTIFICATION THREATS ARISING FROM MEASUREMENT. Differential misclassification by treated status, time or show (style, sarcasm, anaphora, host names, post-2024 model knowledge of the indictment, Whisper transcription quality by show); codebook rules that hard-code contestable constructs on the causal pathway (collusion talk as pro-Russia, stop-aid arguments as anti-Ukraine, corruption entanglement); the October 7, 2023 timing confound (the pre/post cut is six days before); few treated units; pooled feeds; whether signed-error checks in the decision rule are powered to detect differential error given the class counts above.
3. DEV / SEALED DESIGN. Dev 465 rows versus sealed 1,691 rows; the tiers and their stratification (hard_negative, nonunion_random, union, by pre/post); rare-class counts in dev (Ukraine positive was 3 of 301; Russia positive 18 of 301), whether eligibility and ranking rules can be evaluated on that many rows, whether the practice/dev/sealed separation actually prevents leakage (including the practice-tier designation, the codebook being revised during coding, and hints shown to coders but not to the LLM), whether the sealed set doubles as both the LLM test fold and the DSL correction sample, and whether one-shot sealed use survives a failure.
4. DECISION AND ACCEPT RULES. Section 4 eligibility thresholds ([SET] 0.5 recall on positive and negative classes; [SET] 0.05 signed-error gap), the macro-F1 ranking over four classes dominated by "unmentioned", the paired bootstrap tie-break (clustering, row-level versus show-level resampling), the Section 6 Alternative Annotator Test with epsilon [SET] 0.15 and the [OPEN] two-coder question, and whether the accept rule tests validity where DSL only requires efficiency. State whether each [SET] value is defensible given the counts, and what you would set instead.
5. DSL ASSUMPTIONS AND INCLUSION PROBABILITIES. Known and positive inclusion probabilities across phases (P(in 8,000) x P(Week-1 given 8,000) x P(sealed given Week-1)), zero-probability strata (pilot rows, practice rows excluded from the frame, rows excluded by union-of-topics sampling, placebo targets), weight variance in thin cells (funded by post cells, non-union random rows), top-up rows added after the original design and how their probabilities combine with the gold probabilities, whether the gold labels (adjudicated by a PI who knows the hypotheses, alpha 0.61 and 0.73 raw) are good enough to serve as DSL "truth", clustering by show, and the fact that the validated object (LLM) may differ from the deployed object (BERT).
6. COMPUTE FEASIBILITY. LLM runs of 70B-class models (two open models, a step-by-step variant, double coding, a vote) on dev then sealed; scale-up labeling of about 4,800 rows; BERT training; and a possible corpus-wide pass over about 147M sentences. Flag anything that would waste a cluster run, any run order that forces a re-run, nondeterminism (temperature 0 under batched inference), and any step whose cost is unspecified. Do not invent GPU hours; say what is unspecified.

Also flag: internal contradictions between the sections below; any claim in the plan that is not supported by the facts given; citations that look wrong (mark Hypothesis, you cannot browse).

# SCHEMA (embedded; your entire reply must be valid JSON against it)

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["verdict", "summary", "findings", "positions"],
  "properties": {
    "verdict": { "type": "string", "enum": ["PASS", "FAIL"] },
    "summary": { "type": "string" },
    "findings": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "severity", "type", "location", "issue", "evidence", "label", "smallest_fix"],
        "properties": {
          "id": { "type": "string" },
          "severity": { "type": "string", "enum": ["Fatal", "Critical", "Major", "Moderate", "Minor", "Low"] },
          "type": { "type": "string", "enum": ["mechanical", "design", "plan"] },
          "location": { "type": "string" },
          "issue": { "type": "string" },
          "evidence": { "type": "string" },
          "label": { "type": "string", "enum": ["Verified", "Hypothesis"] },
          "smallest_fix": { "type": "string" }
        }
      }
    },
    "positions": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["finding_id", "position", "reason", "evidence"],
        "properties": {
          "finding_id": { "type": "string" },
          "position": { "type": "string", "enum": ["KEEP", "WITHDRAW", "ADOPT", "DISPUTE"] },
          "reason": { "type": "string" },
          "evidence": { "type": "string" }
        }
      }
    }
  }
}

```

Field notes. severity is one of Fatal, Critical, Major, Moderate, Minor, Low. type: "mechanical" (arithmetic or internal inconsistency), "design" (identification or measurement design), "plan" (procedure, decision rule, compute). label is Verified or Hypothesis. location is the section reference. verdict is FAIL if any finding is Fatal, Critical or Major.

# SECTION A. PLAN UNDER REVIEW: docs/preregistration_llm_labeling_DRAFT.md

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

# SECTION B. Independent design review of Dec 3, 2026 (context, already seen by the PI): docs/review_fable_design_dec03.md

# Independent design review (Fable agent), Dec 3, 2026

## Executive summary

1. The architecture is right (probability-sampled gold, sealed fold, pinned LLM, DSL), but this is not yet the strongest feasible design. I would call it a major revision.
2. The binding weakness is the gold. Stance alpha of about 0.5 is below any conventional floor, and DSL corrects toward the gold, errors included.
3. DSL's design conditions are asserted, not shown. Inclusion is a three-phase product, frame exclusions have probability zero, and funded-by-post cells will be thin.
4. The accept rule is miscalibrated. Its bar falls as human coding gets worse, and it tests validity where DSL only needs efficiency.
5. Identification is the largest unaddressed risk. There are few treated shows, and the 2023-10-01 cut sits six days before October 7.

## A. Scores

| Dimension | Score | Justification |
|---|---|---|
| Measurement validity | 5 | Two rules hard-code contestable construct choices (Russiagate as pro-Russia, stop-aid as anti-Ukraine) that sit on the causal pathway of interest. Barring neighbours from supplying the target drops anaphoric stance ("he", "they"), and that loss varies with speaking style across shows. Whisper segmentation, played clips and guest speech are unaddressed. |
| Gold-set quality | 4 | The gate is usable (0.82), but stance is not (0.54, CI 0.41-0.68, against Krippendorff's 0.667 floor). Adjudication helps, but one PI who knows the hypotheses adjudicates, and "audits" anchor on the existing decision and do not measure reliability. |
| LLM-validation design | 5 | Sealed fold, pre-registration and withholding hints from the LLM are good. The accept rule compares incommensurable quantities and treats non-rejection as "no difference". The validated object (the LLM) is not the deployed object (RoBERTa). |
| Inference validity | 5 | DSL is the right tool, and it explicitly allows stratified sampling with known, positive probabilities. Those probabilities are not yet documented across phases, positivity fails for pilot rows, and clustering is unmentioned. |
| Reproducibility | 7 | Pinned open weights, logged outputs, a locked seed and pre-registered variants are above field norm. Temperature 0 is not bitwise deterministic under vLLM batching, and API reference models can be retired. |
| Feasibility and speed | 7 | About 518 rows per RA in 11 days is realistic. The PI adjudication load (likely 300-450 disagreements) is the bottleneck, given he stopped at 207 of 1,762. |

## B. Flaws, ranked

| # | Flaw | Failure scenario | Fix |
|---|---|---|---|
| 1 (i) | The gold is not gold. DSL treats audit labels as truth. | RAs under-code sarcastic pro-Russia lines, and DSL "corrects" an accurate LLM toward them. Non-differential multi-class error attenuates H2 and H4. A 2026 preprint (Chew & Williams) reports DSL with noisy majority-vote labels stays heavily biased with zero coverage in its simulations. | Add a calibration session before the 1,555 go out. Have the coauthor independently re-adjudicate, blind to the PI's decision, a random 200-300 gate-positive rows. Report alpha of the adjudicated product and use it in a noisy-label sensitivity analysis. |
| 2 (iv) | DSL conditions are unverified. | Inclusion is P(in 8,000) x P(Week-1 given 8,000) x P(sealed given Week-1). If Week-1 rows were not a random subset, the probability is unknown. Pilot rows have probability zero. Random non-union rows carry huge weights, so one human-LLM disagreement there swamps the variance. | Document each phase. Either redefine the population as the corpus minus pilot rows, or sample and code a pilot stratum. Simulate the DSL standard error for the funded-by-post coefficient before coding ends. Add a top-up sample stratified by show and period, which DSL permits. |
| 3 (x) | Identification is ignored. | Russia/Ukraine share falls for every show after October 7, so H3 reads as a null or a sign flip. With about six funded hosts, sentence-level standard errors are fictional. Funded content may sit on Tenet's channel and not the hosts' own shows. | Use show-specific contract dates in an event study. Use randomization inference over shows (Conley & Taber logic). Control for Israel-Gaza agenda share. Treat post-indictment (September 2024 on) as a separate regime. Cluster by show. |
| 4 (ii) | Hint asymmetry. | A missing hint becomes a cue for "unmentioned" in non-union rows (11% hinted), exactly where weights are largest. Alpha between a hinted and an unhinted coder estimates the reliability of neither process. | Randomize hints on or off by row within the second coding, at zero cost. Estimate the hint effect by stratum. Blind the adjudicator to hint status, show and date. |
| 5 (v) | Accept rule. | A lower CI bound of 0.41 is a bar that gets easier as humans get noisier or the double-coded sample gets smaller. LLM-versus-adjudicated alpha is not comparable to human-versus-human alpha. "No error difference by show" passes through low power. | Use the Alternative Annotator Test (Calderon et al. 2025) or leave-one-out human-versus-gold comparisons. Set absolute floors and equivalence margins. Reframe the gate as efficiency (projected DSL standard error), since DSL is valid under arbitrarily biased surrogates. |
| 6 (iii) | Sealed-fold reuse. | Reuse is legitimate in principle, because selection happens on dev. It breaks if prompts are revised after a failed sealed test, or if RoBERTa trains on sealed rows (in-sample predictions on labeled units then differ from those on unlabeled units). | Pre-register a one-shot test and the fallback. Exclude sealed rows from all classifier training, or cross-fit. |
| 7 (ix) | RoBERTa trained on LLM labels. | The LLM passes, the distilled model drifts on rare stance classes, and nobody tests it. | Run every accept metric on the final deployed predictions. Better, label the corpus directly with the open-weight LLM if throughput allows, and drop a layer. |
| 8 (vi) | 400 dev rows. | Rare classes yield perhaps 20-40 pro-Russia rows, so six configurations are statistically indistinguishable, and the few-shot examples eat the same fold. | Use the excluded pilot rows for prompt iteration and few-shot examples. Pre-specify the tie-break (open weights, variant A). Selection noise costs efficiency, not validity. |
| 9 (vii) | Qwen bias. | The evidence is real but weak for this case. Buyl et al. (2026) find creator and prompt language shape evaluations of political figures, but place Qwen as the most internationally oriented Chinese model. The larger overlooked risk is that models trained after September 2024 know who was indicted. | Adopt the signed-error criterion with an equivalence margin. Mask host and show names. Test error by funded status. |
| 10 (viii) | Step-by-step prompting. | Sprague et al. (2025) find chain-of-thought gains concentrated in math and symbolic tasks. Turpin et al. (2023) show stated rationales can be unfaithful, so "rule cited" is not an audit trail. | Keep both variants, since they are cheap. Do not interpret cited rules. Halterman & Keith found zero-shot codebook compliance weak and supervised instruction tuning substantially better (shown on 7-12B open-weight models), so consider fine-tuning on dev as a third arm. |

## C. Three changes within two weeks

1. **Make the gold defensible.** Randomize hints, run the blind independent re-adjudication, and code Russiagate and aid/money devices as separate flags so every result is reported with and without them.
2. **Make DSL demonstrably valid.** Write the inclusion-probability audit, add the pilot stratum and the show-by-period top-up, exclude sealed rows from training, validate the deployed classifier, and cluster by show.
3. **Replace the accept rule and pre-register identification.** Use the alt-test plus absolute floors and a projected-standard-error gate. Pre-register the event study, randomization inference and October 7 controls.

## D. Likely referee objections

1. **"Your gold standard has alpha 0.5."** Pre-empt this by reporting the reliability of the adjudicated labels from independent re-adjudication, the hint experiment, and a noisy-gold sensitivity analysis.
2. **"The codebook builds in the finding."** Pre-empt this with flag-level decompositions, a segment-level (multi-sentence) robustness recode, and the placebo targets as falsification.
3. **"Measurement precision does not buy identification with six treated shows."** Pre-empt this with randomization inference, show-specific timing, comparison-show selection rules fixed in advance, and explicit handling of October 7 and the 2024 aid debate.

## E. Key citations

Checked by web search this session:
- Egami, Hinck, Stewart & Wei (2023). "Using Imperfect Surrogates for Downstream Inference: Design-based Supervised Learning for Social Science Applications of Large Language Models." NeurIPS 36.
- Halterman & Keith (2025). "Codebook LLMs: Evaluating LLMs as Measurement Tools for Political Science Concepts." Political Analysis, DOI 10.1017/pan.2025.10017. I read only the abstract, so I cannot confirm what it says about the restructured format's gains.
- Calderon, Reichart & Dror (2025). "The Alternative Annotator Test for LLM-as-a-Judge." ACL 2025.
- Sprague et al. (2025). "To CoT or not to CoT? Chain-of-thought helps mainly on math and symbolic reasoning." ICLR 2025.
- Buyl et al. (2026). "Large language models reflect the ideology of their creators." DOI 10.1038/s44387-025-00048-0. The journal is my inference from the DOI (npj Artificial Intelligence).
- Chew & Williams (2026). "Design-Based Supervised Learning with Noisy Human Labels." arXiv 2607.15455. This is a preprint.

Cited from memory and not re-verified today:
- Krippendorff (2004), Content Analysis, 2nd ed. (the 0.667 and 0.80 thresholds).
- Mikhaylov, Laver & Benoit (2012), "Coder Reliability and Misclassification in the Human Coding of Party Manifestos," Political Analysis.
- Barberá et al. (2021), "Automated Text Classification of News Articles: A Practical Guide," Political Analysis.
- Knox, Lucas & Cho (2022), "Testing Causal Theories with Learned Proxies," Annual Review of Political Science.
- TeBlunthuis, Hase & Chan (2024), "Misclassification in Automated Content Analysis Causes Bias in Regression," Communication Methods and Measures.
- Conley & Taber (2011), "Inference with 'Difference in Differences' with a Small Number of Policy Changes," Review of Economics and Statistics.
- Turpin et al. (2023), "Language Models Don't Always Say What They Think," NeurIPS.
- Angelopoulos et al. (2023), "Prediction-powered inference," Science.

Two claims above are my own derivation and not from a cited source. The first is the point in row 6 that training on sealed rows breaks DSL. The second is the October 7 timing confound.

Sources:
- [Egami et al., NeurIPS 2023](https://proceedings.neurips.cc/paper_files/paper/2023/hash/d862f7f5445255090de13b825b880d59-Abstract.html)
- [Egami et al., arXiv full text](https://arxiv.org/html/2306.04746v3)
- [Halterman & Keith, arXiv](https://arxiv.org/abs/2407.10747v2)
- [Calderon et al., ACL Anthology](https://aclanthology.org/2025.acl-long.782)
- [Sprague et al., ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/ead542f13a38179d1b55b88610f959a1-Abstract-Conference.html)
- [Buyl et al., PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12779552/)
- [Chew & Williams, arXiv](https://arxiv.org/abs/2607.15455)

# SECTION C. Gold split lock: docs/gold_split_lock.md

# Gold split lock (step 22), Dec 3, 2026

- File: `coder_review/_admin/gold_split_v1.csv` (Dropbox). 1,856 gold rows: 400 dev, 1,456 sealed.
- sha256: `b6895b2e358bb87f7dec3210e7d59e94e82085dc0f5c950eb163eb60d43089f4`
- Cells (stratum x period, cut 2023-10-01), dev / sealed: hard_negative post 18/67, pre 22/78; nonunion_random post 105/383, pre 98/356; union post 33/119, pre 124/453.
- Rule: no model, prompt or person designing the LLM labeler looks at sealed rows before the single pre-registered test run. Sealed rows = LLM test fold + DSL human sample. `p_sealed` per row gives the inclusion probability within cell.
- Labels on dev rows as of Dec 3: Jared-coded 41, student-pair 22, Week-1 student code only 337 (second codes due Dec 14).

# SECTION D. Coding hints reference (coders see hints; the LLM does not): docs/coding_hints_reference.md

# Coding hints: quick reference (use with codebook v2.6)

Each row in your file has a **hints** column with short codes, for example `NAMED-RU (putin) | QUESTION`. The words in parentheses are what triggered the hint. A hint only says that a keyword appeared and which codebook rule to check. **It never tells you what code to give.** Hints come from simple keyword matching, so they are often false alarms (a word can be a transcription error, a name, or a different meaning). First decide whether the rule's conditions actually apply in this sentence; only then apply the codebook. The codebook always wins. If a hint is wrong, ignore it and say why in notes.

All examples below are made up for illustration.

| Hint code | What triggered it | Rule to check (v2.6) | Made-up example |
|---|---|---|---|
| **NAMED-RU / NAMED-UA** | Russia/Ukraine (or Putin, Zelensky, Kyiv, Crimea...) appears in this sentence. | Rule A. Check that the word really refers to the country, its government or people. If it does, the target is named and the floor is `neutral`, never `unmentioned`. Exception: a label-use whose referent is not the country (s.1c), or a transcription error. | "So what do you make of the Putin situation?" names Russia. |
| **RU-NEIGHBORS-ONLY / UA-NEIGHBORS-ONLY** | The target appears in the previous or next sentence but not in this one. | Rule A (v2.6). Neighbors help you understand the sentence but never supply the target. Check whether this sentence itself names or clearly implies the target. | Previous sentence mentions Russia; this one says "And the weather was great that week." Russia is unmentioned here. |
| **IMPLIED** | "the war", "the invasion", "special military operation", "counteroffensive", "aid package", "$60 billion", nukes. | Rule A trigger list. Check whether a reasonable listener could read it only as the Russia-Ukraine war. If yes, code from the implication, set confidence `med`, and write the trigger in notes. If it could mean another war, it does not count. | "The war is going to end with a deal at the border" (in a Ukraine segment) can count; "the war on drugs" never does. |
| **COLLUSION** | collusion, Russiagate, hoax, the Russia investigation, Mueller, Steele, dossier, interference. | s.1d. First check: is this actually a reference to the 2016 Russia collusion story? If yes, s.1d applies (see the codebook for the code, confidence and the required "collusion" note, and its exception). If the word is used another way ("radio interference", "a hoax phone call"), it is a false alarm. | "They spent two years on the collusion story" is a collusion reference; "there was interference on the line" is not. |
| **PLACE** | Chernobyl, Wagner (not "Wagner Group"), Russian roulette, Soviet-style. | v2.6 place-name rule. Check whether the word is only a place, idiom or name. If so, it does not name the target. The Wagner Group (the military company) does count as Russia; Wagner the composer does not. | "That's like playing Russian roulette with your savings" does not name Russia. |
| **SOVIET** | "Soviet ..." without "Soviet Union". | Rule A, historical. Check whether the Soviet Union is the actor. Only then does it count as Russia. "Soviet-era" or "Soviet-style" as an adjective does not count. | "They still drive Soviet-era trucks" does not name Russia. |
| **QUESTION** | The sentence ends in a question mark. | Rule D. Check for strong valued language or a s.1b device. Without one, a question is `neutral` on any named target. Sounding sarcastic is not enough. | "Is Ukraine going to join NATO next year?" is neutral on Ukraine. |
| **AID/MONEY** | Money or aid words in a sentence about Ukraine or the war. | s.1b. Check whether this sentence itself makes a stop-aid / money-pit argument. If yes, the device applies (see the codebook). A plain factual report of aid is not a device. | "We should stop sending them another dime" can be a device; "Congress approved the aid bill on Tuesday" is a fact. |
| **CORRUPTION** | Burisma, Hunter, corrupt, bribe, launder near Ukraine. | s.1c. Check whether the sentence actually ties Ukraine to corruption. If yes, the corruption-entanglement rule applies (see the codebook and the required note). A name alone ("Hunter") or a denial ("Ukraine is not corrupt") does not trigger it. | "The whole Ukraine deal was about kickbacks" ties Ukraine to corruption; "Hunter was at the game" does not. |
| **TOPIC-ONLY** | NATO, sanctions, elections, SWIFT, the UN, with no target named. | Rule A (v2.6). Check whether Russia or Ukraine is named or clearly implied. A topic alone does not imply a target. | "Sanctions never work anyway" names no target. |
| **TERRITORY** | Crimea, Donbas, Kyiv, Kharkiv, Mariupol... | These name Ukraine, so the floor is `neutral`. Rule C: plain territorial facts (who holds or takes land) are `neutral`. Check for a justification or valued language before coding a stance. | "Shelling continued near Kharkiv" is neutral. |
| **PRE-2014?** | Soviet, Cold War, a year before 2014, Georgia + war/invade... | s.2. Check whether the sentence is about events before February 2014. If yes, set `historical` = 1. Stance is still coded. | "Back in 1989 when the wall came down..." is historical. |

A blank hints cell means no keyword fired. It does not mean the sentence is off-topic.

**Always check, with or without a hint**
1. Code each target on its own. Anti-Russia is not pro-Ukraine, and pro-Ukraine is not anti-Russia.
2. Code the stance, not the tone. Criticizing Biden or the media is not a stance on Russia or Ukraine.
3. Use `uncodable` only for non-English or garbled text. Off-topic sentences are `unmentioned`.
4. Notes are required when a device fires, when you code from an implied trigger, and for sarcasm.

# SECTION E. README: measurement and hypotheses paragraphs, and the 3_human_coding pipeline table (plus the 4_classify header rows)

2024-08, truncated at the Sept 4 2024 indictment.

## Measurement (important — this is stance, not sentiment)

The analyses use **human + machine stance labeling on the Russia/Ukraine topics**, not an
off-the-shelf sentiment model:

1. **Topics.** BERTopic locates the Russia/Ukraine topics BY KEYWORD. Topic IDs change on every refit, so the old hardcoded {78, 79} no longer applies. Documents are built at 1, 3, and 5 sentences (main = 1-sentence; 3/5 = appendix).
2. **Human coding.** From 8,000 sampled one-sentence documents (union of Russia/Ukraine topic
   sentences, hard negatives, pre/post non-union draws, 1,000 placebo-entity sentences), the
   1,856 Week-1 sentences are the **gold set**: each double-coded (student pairs, or Jared + a
   student), adjudicated by Jared, codebook v2.6. Gold is split into 400 development and 1,456
   sealed rows (19c). Design decisions and open issues: `docs/review_fable_design_dec03.md`.
   Other rows are on hold.
3. **Machine labeling (plan as of Dec 3, 2026).** An LLM reading codebook v2.6 codes the
   sentences (open-weight models preferred; Claude API as reference). It is tuned on the 400
   development rows only and validated once on the 1,456 sealed rows under a pre-registered
   accept rule. The corpus is then labeled by that LLM directly, or by a classifier that must
   pass the same accept rule (steps 20–23). Estimates use design-based supervised learning
   (DSL; Egami et al. 2023) with the sealed human gold as the random labeled sample. Contestable
   codebook rules (e.g., collusion, stop-aid) are switched on and off and the models re-estimated.
   Human-label error propagation (step 34) and permutation tests stay as robustness checks.

Outcomes per target: `score` = p_pos − p_neg, `pos` = positive rate, `net` = (pos − neg)
ordinal. **Combined** = Russia − Ukraine (anti-Ukraine ≈ pro-Russia). The earlier generic
**sentiment** pass is deprecated and not used anywhere in the current pipeline.

## Hypotheses
- **H1** — treated hosts were already more pro-Russia *before* the payments (selection).
- **H2** — the payments pushed them further pro-Russia / anti-Ukraine (treatment).
- **H3** — the payments changed the *agenda* (Russia's share of total discussion).
- **H4** — treated hosts ran a more *divergent overall agenda* (divisive non-Russia content).


Run order in 3_human_coding: 10 → 16, then 19a → 19d (Dec 3 gold design) and 19f → 19g (pro-Ukraine top-up), then 17 and 18, which are
re-run every time new codes arrive, then 19e. Steps 10–14 accept `REPRO_OUT`, `REPRO_IN` and
| **3_human_coding** | | | |
| 10 | `10_draw_union_sample.py` | Draw 4,000 union-of-topics sentences (seed 123) | done Aug 13; re-run matches |
| 11 | `11_draw_nonunion_sample.py` | Draw non-union strata (pre/post) + hard negatives + practice set (seed 123) | done Sep 15; re-run matches |
| 12 | `12_build_disney_pool.py` | Disney placebo pool (seed 123) | done Sep 15; re-run matches |
| 13 | `13_assign_coders.py` | Original coder assignment: three pair-parts, each coder's workload shuffled (seed 123 + coder letter). Week-1 files = first 667 rows of each workload (verified) | done Sep 15; superseded by 15; re-run matches |
| 14 | `14_assign_placebo.py` | Placebo assignment | done Sep 16; superseded by 15; re-run matches |
| 15 | `15_rebuild_reduced_design.py` | Reduced 8,000-sentence design; every sentence = Jared + 1 student. Test: `tests/test_15_rebuild_reduced_design.py` | done (Nov 23); audited Nov 23 |
| 16 | `16_release_reduced_design.py` | One-time release of 15's files to coder Dropbox folders | done (Nov 30 schedule) |
| — | `admin/carryover_old_partial.py` | One-time admin step after 16: copies a student's codes from an old week_02 coded offline into their new files (rows still assigned to them), flags v2.6 rechecks; refuses if the student has started. Test: `tests/test_carryover_extra_pairs.py` | applied Nov 23 |
| 17 | `17_build_adjudication.py` | Raw codes from every file (master v3, `_on_hold/`, gold files, Josh offline, Jared SUPP); auto-accepts agreements; blind A/B adjudication sheet (dev rows first); set/fold per unit; Jon's blind 200-unit sample from all final gold units when complete. Test: `tests/test_17_18_adjudication_icr.py` (v2 layout; v3 verified on real data) | updated Dec 3; GPT audit D pending |
| 18 | `18_icr_report.py` | Nominal Krippendorff's α from raw codes (bootstrap 95% CI), by target, stratum and pair; per-class agreement; gate α; gold and supp_dev reported separately | updated Dec 3; GPT audit D pending |
| — | `admin/coding_hints.py` | Deterministic keyword hints that name a codebook rule, never a code (used by 19a). Reference list: `docs/coding_hints_reference.md` (v2 installed Dec 3) | done Dec 3 |
| 19a | `19a_build_gold_second_coding.py` | Gold set = Week-1 rows. Gives each of the 1,555 single-coded batch-A rows Jared did not code to a different student (never the Week-1 coder or holder), balanced, files shuffled; writes master v3 + staged gold files with hints. Test: `tests/test_19a_gold_second_coding.py` | done Dec 3; GPT audit E fixed; re-run reproduces released files exactly |
| 19b | `19b_release_gold.py` | One-time release of 19a's files (moves week_02-05 to `_on_hold/`); plan log, exclusive creates, `--resume`. Test: `tests/test_19b_release_gold.py` | done Dec 3 |
| 19c | `19c_lock_gold_split.py` | Locks 400 dev / 1,456 sealed rows of the 1,856 gold rows (stratum × period, seed 123); sealed = LLM test fold + DSL human sample; `p_sealed` per row. Checksum in `docs/gold_split_lock.md`. Test: `tests/test_19c_lock_gold_split.py` | done Dec 3; re-run reproduces the split byte for byte |
| 19d | `19d_ingest_josh_supp.py` | Josh's offline week_02 coding + 94 carried rows → 274-row supplementary development set (outside the split; never sealed or DSL); Jared's blind double-coding file. Test: `tests/test_19d_ingest_josh_supp.py` | done Dec 3 |
| 19f | `19f_draw_ua_topup.py` | Pro-Ukraine top-up (v2, Dec 9): 300 rows drawn at random (seed 123) from the 1,175 non-gold main design rows that name Ukraine (NAMED-UA rule), excluding the 274 supp_dev tuning rows and rows already coded in a student file (v1 of Dec 4 included 25 supp_dev rows; superseded, never released); known inclusion probability 300/1,175 for DSL; split 65 dev / 235 sealed by stratum × period. Writes `_admin/ua_topup_v2.csv`, `ua_topup_pool_v2.csv`, `.sha256`. Release to coders is a separate step. Test: `tests/test_19f_draw_ua_topup.py` | v2 drawn Dec 9 |
| 19g | `19g_build_ua_topup_files.py` | Coder files for the 300 top-up rows into a STAGING folder: each row to the two students who are not its `student_new` (~100 per pair, ~200 per student), hints on, shuffled; `assignment_master_v4.csv` (phase `topup`). Steps 17/18 read v4 and the `topup_ua_01` files once released; top-up units are adjudicated with gold, kept out of Jon's sample and reported as a separate ICR scope. Release into coder_materials is a separate approved step. Test: `tests/test_19g_build_ua_topup_files.py` | staged Dec 9 (due date provisional) |
| 19e | `19e_lock_gold.py` | Freeze adjudicated gold set + confusion matrices | planned |
| — | `admin/naive_prepost_check.py` | Exploratory naive pre/post + DiD on gold labels, per target and combined side (writes nothing; unweighted, not an estimate) | Dec 4 |
| **4_classify** | | | |

# END. Return only the JSON object.
