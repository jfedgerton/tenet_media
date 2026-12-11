# ROLE

You are an independent adversarial reviewer in a structured DEBATE (round 1) about an ANALYSIS PLAN, run before any model is executed or compute is spent. This is a FRESH chat: you have no memory of earlier work, so everything you need is below. You are a reviewer, not an editor. You do not write code or propose new estimators as fixes. Use US spelling. Be succinct.

# THE TASK

Two reviewers examined the plan below independently and blind to each other. You are GPT. Your own round-0 findings (G-001 to G-015) are in Section 1. The other reviewer is Claude, whose findings (numbered 1 to 19 in its table, which we call C-1 to C-19) are in Section 2. Take exactly one position on every finding.

1. For each Claude finding C-1 to C-19, take position ADOPT (you accept it, and you must give INDEPENDENT evidence from the plan text or arithmetic, not "good point") or DISPUTE (you reject it or its severity, with evidence). If you accept the problem but think the severity is wrong, choose ADOPT or DISPUTE according to which side of the dispute you are on, and write "Severity: <Claude's> -> <yours>" at the start of `reason`.
2. For each of your own findings G-001 to G-015, take position KEEP (you still hold it; give new evidence if Claude's review bears on it) or WITHDRAW (you drop it; say what changed your mind). Withdrawing a weak finding is better than defending it. Where you keep a finding but your severity changed, write "Severity: <old> -> <new>" at the start of `reason`.
3. Pay special attention to two Claude findings.
   - C-1 (Fatal): the human gold is not blind to treatment. Gold coders, the PI adjudicator and Jon (the third coder on a 200-row sample) see `show` and `date` (so treatment status is visible to humans), while the LLM is masked. Decide whether this is a measurement flaw that DSL inherits, whether it is Fatal, Critical or Major, what its direction and mechanism are, and whether it overlaps any of G-001 to G-015. Say whether the code citations matter to your judgment (see the note on evidence below).
   - C-2 (Major, borders Fatal for H2): only about 8 stance-bearing treated-post gold sentences per target (roughly 2 in dev and 6 in sealed by Claude's proportional projection). Check the arithmetic against the facts and cell counts in Section A and the Current Facts, say whether the signed-error rule and the DSL correction for the treated-by-post cell can work at that size, and give the severity you would defend.
4. You may add NEW findings (IDs G-016 onward) in `findings` for anything the other review exposes that neither review captured. `findings` must contain ONLY new findings. Do not repeat G-001 to G-015 there. If you have none, return "findings": [].
5. verdict is FAIL if any finding you still hold (G-findings you KEEP, C-findings you ADOPT, or new ones) is Fatal, Critical or Major, otherwise PASS. Put in `summary` (up to 5 lines) how many positions changed and why, then a line "Unimplemented suggestions:" for method ideas (none are allowed as fixes).

# RULES

- Every position cites evidence: the plan section, the supplied numbers, or arithmetic you show. Label new findings Verified (follows from the text or shown arithmetic) or Hypothesis.
- Evidence note. You see only the documents pasted here, not the code or data. Claude's table cites repo files and line numbers (for example `17_build_adjudication.py:344`). You cannot check those. Treat them as claims. Judge each finding on whether it follows from the plan text and the numbers. Where a finding depends only on a code citation you cannot verify, say so in `evidence` and weigh it accordingly (it is neither confirmed nor refuted by your lack of access).
- Scope ruling (do not re-raise). The PI ruled the October 7, 2023 timing question out of scope on Dec 3, 2026. Do not present the October 7 timing confound as a finding or as the basis for any position. This bears on G-010 and on Claude's C-12. Decide whether the measurement-diagnostics part of G-010 (differential error by show, feed and period, Whisper quality, feed composition) stands without Oct 7, KEEP it narrowed to that part, or WITHDRAW it, and say which in `reason`.
- Do not re-raise a position without new evidence. Data and arithmetic outrank opinion, including yours and Claude's.
- Do not propose new estimators or methods as fixes. `smallest_fix` on any new finding must be a minimal change to the registered plan.
- No sentence text is included here and you must not ask for any.
- Return ONLY a JSON object matching the schema below. No prose outside the JSON, no markdown fences. `positions` must contain exactly 34 entries (C-1 to C-19, G-001 to G-015), each with `finding_id` such as "C-1" or "G-001".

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

Field notes. position is one of KEEP, WITHDRAW, ADOPT, DISPUTE. For Claude findings use ADOPT or DISPUTE only. For your own findings use KEEP or WITHDRAW only. severity is one of Fatal, Critical, Major, Moderate, Minor, Low. type is mechanical, design or plan. label is Verified or Hypothesis.

# CURRENT FACTS (as of Dec 11, 2026; treat as given)

- Project: Tenet Media. Did covert Russian funding (routed through Tenet Media) change podcasters' stance toward Russia and Ukraine? Funded vs comparison shows, before vs after payment (cut 2023-10-01). Three treated podcasts (Tim Pool, three feeds pooled; Benny Johnson; Dave Rubin) against about 280 control conservative podcasts, about 147M one-sentence documents. H1 selection, H2 stance, H3 agenda, H4 divergence. paper_type = causal. The plan under review is the measurement layer (Section A).
- Gold 1,856 rows (400 dev / 1,456 sealed). Top-up 300 rows (65 dev / 235 sealed). Tuning set 274 rows. Second codes for 1,555 more gold rows are due Dec 14.
- Raw Krippendorff alpha on 301 complete sentences: Russia 0.61, Ukraine 0.73, gate 0.86.
- Final labels on those 301: Russia negative 11, neutral 48, positive 18, unmentioned 224. Ukraine negative 16, neutral 33, positive 3, unmentioned 249.
- Values marked [SET] are undecided proposals. Items marked [OPEN] are unresolved. The sealed set has not been touched and no model has been run.

# SECTION 1. YOUR OWN ROUND-0 FINDINGS (GPT, verbatim JSON, G-001 to G-015)

```json
{
"verdict": "FAIL",
"summary": "The plan permits evaluation on BERT training labels and does not establish corpus-wide DSL inclusion probabilities.\nOutcome definitions, differential-error acceptance, gold reliability, and sealed-test failure handling remain unresolved.\nFindings cover all six requested areas; citations refer to line numbers in the attached Pasted text.txt. No project files were changed or external sources consulted.\nUnimplemented suggestions: None.",
"findings": [
{
"id": "G-001",
"severity": "Critical",
"type": "design",
"location": "Section A §§2, 4–5; Pasted text.txt:113,135,139",
"issue": "BERT selection can evaluate models on their own human training labels.",
"evidence": "Section 2 assigns dev to BERT selection; §4 applies the eligibility and ranking rules there. Section 5 explicitly trains BERT on 'practice and dev labels.' No separate evaluation predictions or final-only retraining stage is specified. The resulting dev scores would not measure performance on unseen labels.",
"label": "Verified",
"smallest_fix": "Keep dev labels out of BERT fitting until variant selection is complete. Specify whether final retraining then occurs, and apply the sealed test to that exact final model."
},
{
"id": "G-002",
"severity": "Critical",
"type": "design",
"location": "Section A §§2,7; Section C; Section E steps 13,19c–19g; Pasted text.txt:116,149,251,327,337–340",
"issue": "Conditional split probabilities are presented as sufficient DSL weights without establishing the complete sampling design.",
"evidence": "Section C describes p_sealed as a within-cell probability. The original path also requires corpus-to-8,000 and 8,000-to-Week-1 probabilities. Step 19f's 300/1,175 = 0.2553 is conditional on a restricted non-gold pool and precedes the sealed split. Under a hypothetical uniform split, its sealed probability would be (300/1,175) × (235/300) = 0.20; actual splitting is stratified. Practice and previously coded rows are excluded from this supplemental path. The text supplies neither complete path probabilities nor the combined design for gold and supplemental rows.",
"label": "Verified",
"smallest_fix": "Before inference, require a documented probability audit for every sampling phase and supplemental path, including exclusions and cell-specific split probabilities. Restrict the stated estimand wherever positive inclusion cannot be established; report weights and effective sample sizes by treatment and period."
},
{
"id": "G-003",
"severity": "Major",
"type": "design",
"location": "Section A §§1,7; Section E Measurement and H3–H4; Pasted text.txt:106,149,294,317–318",
"issue": "The registration claims coverage of H3 and H4 without registering their measurements.",
"evidence": "The classifier supplies two target-specific stance labels. H3 requires Russia's share of all discussion, including the denominator and gate exclusions. H4 requires divergence of non-Russia content. BERTopic is identified only through keyword-selected Russia/Ukraine topics; no H4 divergence quantity, reference distribution, gate validation rule, or correction procedure for either outcome is defined. Stance correction alone does not specify these quantities.",
"label": "Verified",
"smallest_fix": "Remove H3 and H4 from this registration's validation and DSL claims until their outcome definitions, population denominators, gate handling, and measurement checks are registered."
},
{
"id": "G-004",
"severity": "Major",
"type": "design",
"location": "Current facts; Section E Outcomes; Pasted text.txt:33,310–311",
"issue": "The stance estimand leaves agenda exposure and conditional stance unresolved.",
"evidence": "Unmentioned accounts for 224/301 = 74.4% of Russia labels and 249/301 = 82.7% of Ukraine labels. If unmentioned and neutral both contribute zero, an unconditional mean score equals P(target mentioned) × E[score | mentioned]. It can change solely through mention frequency. If scores instead condition on gate-passing sentences, changes in the gate alter the outcome population. The plan does not choose the denominator, aggregation weights, or whether score uses probabilities or hard labels.",
"label": "Verified",
"smallest_fix": "Freeze the denominator, gate treatment, sentence-to-show aggregation, and probability-versus-label definition for each outcome. Describe the combined Russia-minus-Ukraine quantity as its registered index rather than assuming it establishes equivalence between anti-Ukraine and pro-Russia positions."
},
{
"id": "G-005",
"severity": "Major",
"type": "plan",
"location": "Section A §§4.1(c),6; Section C cells; Pasted text.txt:132,143,250",
"issue": "The proposed 0.05 signed-error rule cannot establish sufficiently small differential outcome error as written.",
"evidence": "The definition does not say whether 'share of errors' divides by all rows or only incorrect rows, how neutral and unmentioned are ordered, or how Russia and Ukraine errors combine. A direction-only count also ignores score-error magnitude. The rule compares treated-post with all remaining rows, allowing other treatment-period differences to cancel. The original gold contributes only 18 + 105 + 33 = 156 post dev rows across all shows; treated-post counts are unspecified. No uncertainty or minimum support enters acceptance.",
"label": "Verified",
"smallest_fix": "Retain 0.05 only as a provisional diagnostic margin, not an established tolerance for causal bias. Define signed errors on the registered outcome scale, report treatment-by-period cells separately, and require the prespecified confidence interval to lie within ±0.05 before claiming equivalence; otherwise report the check as inconclusive."
},
{
"id": "G-006",
"severity": "Major",
"type": "plan",
"location": "Current facts; Section A §§3–4,6; Section E step 19f; Pasted text.txt:33,126,132–143,339",
"issue": "Rare-class eligibility and the no-eligible-candidate branch are not operationally defined.",
"evidence": "Only 3 of the 301 completed sentences are Ukraine-positive. Illustratively, applying that rate to 400 original dev rows gives 400 × 3/301 ≈ 4 positives; this is not a forecast for the stratified dev set. With four positives, recall moves in increments of 1/4 = 0.25. The top-up samples Ukraine mentions, not positive stance, and guarantees no positive count. The plan does not specify zero-support recall, missing-class bootstrap scores, or what happens when every candidate fails.",
"label": "Verified",
"smallest_fix": "Keep 0.50 recall only as a descriptive screening floor; the supplied counts do not justify a replacement numerical validity threshold. Prespecify minimum class support and uncertainty reporting, classify insufficient support as inconclusive, and stop selection when no candidate is eligible. Resolve the QLoRA option before dev: exclude it from this registration unless its training and eligibility procedure is fully frozen."
},
{
"id": "G-007",
"severity": "Major",
"type": "design",
"location": "Section A §7; Section D; Section E Outcomes; Pasted text.txt:149,267,271–272,280–281,311",
"issue": "The registered construct embeds contestable political interpretations that classifier agreement cannot validate.",
"evidence": "Section 7 explicitly treats collusion talk as pro-Russia, stop-aid arguments as anti-Ukraine, and corruption entanglement as stance. Section D separately instructs coders that criticism of Biden or media is not target stance. Section E's combined index equates anti-Ukraine approximately with pro-Russia. These are substantive construct choices, and correcting predictions toward the same adjudicated labels cannot independently test them.",
"label": "Verified",
"smallest_fix": "State these choices as defining assumptions and limit causal conclusions to the resulting codebook-defined index. Before running, specify exactly how existing device notes support each promised rule switch; drop any sensitivity claim whose alternative labels cannot be reconstructed."
},
{
"id": "G-008",
"severity": "Major",
"type": "plan",
"location": "Section A §§6,8; Section E steps 19e,19g; Pasted text.txt:143–153,340–341",
"issue": "Gold reliability and AAT acceptance lack a complete, population-matched decision rule.",
"evidence": "The full gold's second codes are pending; observed raw alpha is Russia 0.61 and Ukraine 0.73 on 301 rows (lines 29–33). Section 8 supplies no reliability threshold, uncertainty requirement, or action after poor agreement. Jon's sample covers original gold, while step 19g explicitly excludes the 300 top-up rows. Section 6 nevertheless accepts on the pooled sealed tier. Its epsilon 0.15 is justified by a student-annotator rule of thumb, without connecting the test's metric to an acceptable downstream error.",
"label": "Verified",
"smallest_fix": "Require completed coding and a frozen gold audit before model evaluation, with separate reliability reporting for original gold and top-up. For the OPEN AAT choice, defend option (c): a prespecified random sealed subset with a third independent student coder, covering both sources. Set epsilon 0.15 to exploratory-only status until its metric and substantive tolerance are documented; do not substitute another unsupported number or treat AAT passage as proof of causal validity."
},
{
"id": "G-009",
"severity": "Major",
"type": "plan",
"location": "Section A §§2,6–7; Section C; Pasted text.txt:114,143,149,251",
"issue": "A fallback selected after sealed failure does not preserve the promised one-shot evaluation.",
"evidence": "Section 6 says the fallback is decided and registered only after BERT fails. At that point both BERT and the selected LLM have sealed results, and the same labels are the DSL correction sample. Registering a response after seeing failure does not make it independent of those results. The text supplies no fixed terminal failure outcome or rule governing further use of the exposed sample.",
"label": "Verified",
"smallest_fix": "Freeze the fallback and terminal failure branch before unsealing. Permit no further model or prompt selection using sealed results, and explicitly document any effect of the acceptance branch on subsequent DSL inference. If no prespecified deployed object qualifies, report failure and stop confirmatory deployment."
},
{
"id": "G-010",
"severity": "Major",
"type": "design",
"location": "Project context; Section A §§3–4,7; Section B row 3; Pasted text.txt:17,128–149,192",
"issue": "A differential response to October 7 or show-specific measurement changes could be attributed to funding.",
"evidence": "The common cut is October 1, six days before October 7. There are three treated podcasts, including Pool's three pooled feeds. The plan specifies neither feed-composition checks nor differential error checks across the full treatment-by-period structure. Masking names in prompts does not establish that sentence content conceals identity or that transcription, sarcasm, guests, and quoted clips have comparable errors. No observed differential bias or confounding is established by this prompt.",
"label": "Hypothesis",
"smallest_fix": "Document the assumption that contemporaneous shocks and feed composition do not create the attributed contrast. Require prespecified show/feed and period measurement diagnostics, identify the three treated units consistently, and withhold the funding interpretation if these checks or the separate identification plan are unresolved."
},
{
"id": "G-011",
"severity": "Moderate",
"type": "plan",
"location": "Section A §4.2–3; Section C; Pasted text.txt:133–134,250",
"issue": "Ranking and bootstrap decisions are underspecified for a stratified, clustered sample.",
"evidence": "The paired bootstrap names neither the resampling unit nor treatment of sampling strata, weights, show clusters, absent classes, or multiple candidate comparisons. Macro-F1 does not give the prevalent unmentioned class its population share: with four classes, it receives one quarter of each target's macro average. The actual unresolved issue is whether the enriched dev mixture and unstable rare-class F1 match the intended ranking objective. 'Open single pass' also does not resolve ties between Llama and Qwen.",
"label": "Verified",
"smallest_fix": "Freeze the ranking population and weighting, paired resampling unit and strata, missing-class convention, comparison procedure, and complete deterministic candidate order, retaining seed 123. Do not describe bootstrap non-rejection as equivalence."
},
{
"id": "G-012",
"severity": "Moderate",
"type": "plan",
"location": "Section A §§2–3,8; Section C; Section D; Section E step 17; Pasted text.txt:116,128,153,251,258–266,332",
"issue": "The operational seal and context rules do not resolve the roles of the adjudicator and labeler designer.",
"evidence": "Section C forbids a person designing the labeler from viewing sealed rows. Section E assigns adjudication to Jared, and Section A calls the draft 'for Jared's review.' The text does not define role separation or restrictions on codebook changes after sealed adjudication. Human rules allow neighbors to aid interpretation, while the machine input context is not specified; the IMPLIED example explicitly relies on being 'in a Ukraine segment.' These are procedural ambiguities, not evidence that the seal has already been broken.",
"label": "Verified",
"smallest_fix": "Name who may adjudicate sealed rows and who may revise prompts or the codebook, freeze versions and change dates, and specify identical permitted context for the registered comparison. Document the practice-tier assignment rule; designation before model runs alone does not establish independence from human labels."
},
{
"id": "G-013",
"severity": "Moderate",
"type": "plan",
"location": "Section A §§3–6; Current facts; Pasted text.txt:36,120–143",
"issue": "Compute scope, reproducibility, and the candidate execution graph are not frozen.",
"evidence": "Model families and approximate sizes are supplied without checkpoint revisions, quantization, inference software, hardware memory requirements, throughput, or a measured gate-passing corpus size. Maximum tokens are to be fixed but are not stated. Candidate 3 depends on earlier dev results, and double coding and voting can reuse the same three base outputs, yet caching and execution order are unspecified. Section 5 can also be read as relabeling already processed dev or human-labeled practice rows. Seed 123 and temperature zero do not specify batching or deterministic execution controls.",
"label": "Verified",
"smallest_fix": "Freeze exact model and software revisions, token limits, batching, cache keys, row manifests, training settings, and the dependency order. Reuse logged base predictions for ensemble candidates and explicitly exclude sealed rows from all scale-up training manifests. Require a practice-only feasibility benchmark and record projected work from measured throughput before approving corpus deployment; GPU hours remain unspecified."
},
{
"id": "G-014",
"severity": "Moderate",
"type": "plan",
"location": "Section A §§4,6; Section D; Pasted text.txt:132,143,282",
"issue": "Uncodable text, malformed outputs, and refusals have no registered outcome handling.",
"evidence": "The four-class classifier excludes the human 'uncodable' category, which Section D reserves for non-English or garbled text. Dev eligibility allows up to 1% unparseable outputs, but no rule assigns their outcomes or includes them in recall and signed-error denominators. The sealed accept rule explicitly repeats the per-class and signed-error checks but does not explicitly repeat parseability. Differential exclusions could therefore escape the stated metrics.",
"label": "Verified",
"smallest_fix": "Specify treatment of human uncodable rows, refusals, missing predictions, and malformed outputs in training, every metric, and downstream denominators. Carry the 99% parseability requirement explicitly into sealed acceptance and report exclusions by show and period."
},
{
"id": "G-015",
"severity": "Minor",
"type": "plan",
"location": "Section A References; Section B citations and objections; Section E Measurement; Pasted text.txt:161,211,217,301–303",
"issue": "Citation metadata and supporting documentation may carry stale claims into registration.",
"evidence": "Section A cites Halterman and Keith as 2026, while Section B gives 2025 and DOI 10.1017/pan.2025.10017. This establishes a discrepancy, not which publication year is correct. Section B refers to six treated shows despite the current three-podcast design; Section E still permits prompt tuning on dev despite Section A's frozen-prompt rule. Other abbreviated references cannot be validated from the supplied text.",
"label": "Hypothesis",
"smallest_fix": "Reconcile the Halterman–Keith citation against the publication record before filing, supply complete references, and designate the controlling versions of the treatment-unit count and dev-use rules. Mark older supporting documents as superseded where they conflict."
}
],
"positions": []
}
```

# SECTION 2. CLAUDE'S INDEPENDENT REVIEW (verbatim: executive summary, findings table numbered 1 to 19 = C-1 to C-19, and its arbitrary-decisions inventory)

## Executive summary

1. **Most damaging.** The human gold that every safeguard treats as truth was coded and adjudicated with `show` and `date` on screen. Treatment status is visible to students, to the PI adjudicator and to Jon. Only the LLM is masked. Any expectation bias in treated-post gold goes straight into H2 through DSL. The signed-error check would then fail an unbiased labeler, and nothing in the plan can detect it.
2. Treated-post human labels are too few to test or correct differential error. There are about 8 stance-bearing gold sentences per target in that cell, which works out to roughly 2 in dev and 6 in sealed. The top-up targeted Ukraine-named rows, not treated × period.
3. The plan never defines the estimand. It says DSL feeds H1–H4, but H3/H4 run on topic-model outputs, and H1/H2 outcomes are ratios over *predicted* mentions with a MINMENT filter. DSL as registered covers neither.
4. "Known inclusion probabilities" is not true as written. The files hold within-gold and within-pool conditionals only. The corpus → 8k → Week-1 → gold → sealed chain is undocumented, and earlier label sheets have π = 0.
5. Several selection rules cannot work as written. BERT variants are selected on the dev rows they train on. The signed-error metric is undefined for 4 classes and penalizes a real treatment effect. Dev metrics are unweighted on an oversampled design.

## Findings (sorted by severity)

| # | Severity | Category | Issue | Evidence (file:line / data check) | Verified or Hypothesis | Would it change conclusions? |
|---|---|---|---|---|---|---|
| 1 | **Fatal** | Measurement / construct | The gold reference is not blind to treatment. Student files, the PI's adjudication sheet and Jon's "blind" file all show `show` and `date`. The PI who adjudicates knows the three funded units and the 2023-10-01 cut. The LLM is masked (plan §3 l.29), so humans and model differ exactly on the treatment cue. The plan uses gold as truth in the floors (§4b), the signed-error check (§4c), the AAT (§6) and DSL (§7). Treated-post expectation bias in gold would therefore (a) be imported into H2 by the DSL correction and (b) make an unbiased labeler fail check (c). The Dec 3 review asked for the adjudicator to be blinded to show and date (review_fable_design_dec03.md l.29). The code does not do it. | `17_build_adjudication.py:344` (sheet columns include show, date), `:187`, `:445-446` (Jon's file carries show, date); `19a_build_gold_second_coding.py:40`, `19g_build_ua_topup_files.py:34` (coder files show show, date); plan l.29 | Exposure Verified. Size of any bias Hypothesis | Yes. It can create or inflate an H2 effect and steer model selection the wrong way. |
| 2 | Major (borders Fatal for H2) | Sample / power | Treated-post gold is about 8 stance-bearing sentences per target. At the 400/1,856 split that is roughly 2 in dev and 6 in sealed (the top-up adds perhaps a few). Check (c) on dev is decided by 0–1 errors, has no CI and no power, and the 0.05 margin cannot be resolved. In DSL, the bias correction for the treated×post coefficient depends on the sealed rows in that cell, each carrying a large 1/π. H2 then gets either a very wide CI or, with sentence-level SEs, a false-narrow one. The Dec 3 review recommended a show × period top-up (review l.27). The one built is Ukraine-named (19f). | `README.md:175`, `docs/gold_split_lock.md:5`, `19f_draw_ua_topup.py` header; plan §4(c) l.33 | Gold count Verified (README). Dev/sealed split of that count Hypothesis (proportional projection) | Yes. H2 may be uninformative, or its CI understated. |
| 3 | Major | Estimand | No estimand, unit or outcome is stated. The plan says labels feed "H1 to H4 … through DSL" (§1, §7). In fact H3 uses per-sentence topic probabilities and H4 uses topic-model JSD, so stance labels do not enter them. H1/H2 outcomes are `mean(p_pos − p_neg)` over sentences the classifier calls mentioned, at the show-month level. Show-months enter only if predicted mentions ≥ 5. Both the denominator and the analysis sample depend on predictions, a case DSL's regression setup does not cover without a ratio/aggregation derivation. SCM (an H2/H3 design) has no DSL analogue. | `README.md:41-43, 99-101, 115-116`; `25_build_panels.py:11-12`; `26_main_h1h3.R:27, 82-100`; plan l.7, l.50 | Verified | Yes. The DSL guarantee does not carry to the estimates actually reported. |
| 4 | Major | Sample / DSL validity | Plan l.17 says gold and top-up rows "carry known inclusion probabilities (gold_split_v1.csv, ua_topup_v2.csv)". These hold only P(sealed given gold, cell) and P(drawn given pool). Several links are missing. (a) P(row in 8k given corpus) by stratum (union 4,000/pool; non-union Bernoulli 0.0015 × pre/post subsample; hard-negative subsample). (b) P(Week-1 given 8k) from the step-13 shuffles, less about 50 student blanks (non-random). (c) The joint π for top-up rows, which can enter only if not gold, and whose pool drops rows "already coded" (depends on coder progress). (d) π = 0 units, meaning every uid in earlier label sheets (step-09 pools, ICR batches, practice_gold_100) is excluded from the 10/11 draws. The population must be redefined. | `19c_lock_gold_split.py:64`; `19f_draw_ua_topup.py:92, 109`, pool exclusions in header; `10_draw_union_sample.py:28, 35`; `11_draw_nonunion_sample.py:40, 54, 78-79`; `docs/provenance.md:16-17` | Verified (code). Magnitudes unknown | Yes for SEs and possibly point estimates if weights are wrong |
| 5 | Major | Measurement / decision rule | The signed-error check (§4c) is ill-defined and aimed at the wrong contrast. (i) Direction is undefined for neutral ↔ unmentioned and for neutral ↔ pos/neg on one target. (ii) "Share of errors" (denominator = errors) gives ±1 from a single error in a thin cell. (iii) It compares treated-post with all other rows. Constant treated-show bias (H1-relevant) and changes over time common to all shows (period-relevant) are mixed into one number, and the DiD-relevant quantity, the change in treated error minus the change in control error, is never computed. (iv) It is not conditional on the true label. If H2 is true, treated-post has more true pro-Russia rows, so a classifier with class-symmetric errors shows a different signed error, and the check penalizes the effect being measured. There is also no pre-period treated-vs-control check for H1. | plan l.33 | Verified (plan text). (iv) is a derivation | Yes. It can exclude good candidates or pass biased ones. |
| 6 | Major | Selection / overfitting | BERT is trained on "practice and dev labels plus these LLM labels" (§5), and the "same rule picks among BERT variants" on dev (§2 table, §4.4). Dev scores for BERT are in-sample, so selection among BERT variants is meaningless (and favors the variant that memorizes most). | plan l.14, l.36, l.40 | Verified | Yes for which BERT is deployed |
| 7 | Major | Selection / power | Dev selection is too weak to discriminate. (a) Macro-F1 is unweighted on a design that oversamples union rows (729 union vs 942 non-union-random gold), so it optimizes for the sample, not the 147M-sentence population, where false positives on rare mentions dominate. (b) With Ukraine-positive at 3/301 in current complete gold, dev may hold roughly 5–15 pro-Ukraine rows. Ukraine-positive F1 and the 0.5 recall floor then turn on a few sentences. (c) With 6–7 candidates the paired-bootstrap tie is near-certain, so the simplicity order decides. Llama vs Qwen within "open single pass" has no order. (d) The procedure for many pairwise comparisons is undefined. (e) There is no rule if no candidate is eligible. | plan l.33-36; `gold_split_lock.md:5`; PI Dec 10 counts | (a), (c)–(e) Verified. (b) Hypothesis (projection) | Possibly. Selection may be noise, and the outcome when nothing is eligible is unregistered. |
| 8 | Major | Validation (accept rule) | The AAT has problems as applied. (i) It is relative to humans, so the bar falls as coders get noisier (Russia raw α = .61, below .667), which is the flaw the Dec 3 review raised against the old rule (review l.30). The only absolute guard is the recall floor. (ii) With two coders per row, "leave one out" leaves one rater, and the "annotators" are different processes (Week-1 unhinted vs hinted second code; Jared is both annotator on 207 rows and adjudicator). (iii) The scoring function is unspecified. Accuracy on a set that is about 75–80% unmentioned is dominated by the gate. (iv) The ε = 0.15 attribution to the authors should be checked against the paper. | plan l.44-46; `18_icr_report.py` header; PI counts (unmentioned 224/301, 249/301) | (i)–(iii) Verified from plan/code. (iv) Hypothesis | Yes for accept/reject |
| 9 | Major | Sealed hygiene | The PI adjudicates sealed disagreements (sheet ordered dev → supp_dev → sealed) and is also the person designing the prompts and choosing few-shot examples. The plan does not say that prompts freeze before sealed adjudication. That breaks the rule in `gold_split_lock.md:6`. The BERT-failure fallback (§6) means a second sealed run chosen after seeing sealed results, so the predictions DSL uses are no longer independent of sealed labels. | `17_build_adjudication.py:348, 357, 382`; `gold_split_lock.md:6`; plan l.44 | Code Verified. Timing Hypothesis | Possibly (leakage into prompts). Fallback adds a forking path. |
| 10 | Major | Measurement (rule switches) | §7 switches collusion, stop-aid and corruption rules "one at a time", but every candidate emits only a 4-class label and BERT is trained on 4-class labels. The 147M-sentence deployment cannot switch rules without per-rule judgments from the deployed model, per-switch retraining and inference, per-switch gold recodes and per-switch sealed tests (more sealed reuse). Gold is recodable for these three (codebook requires notes) but not for question valence or neighbor references. Stop-aid matters most because the post window (Oct 2023–Aug 2024) spans the House aid fight. | plan l.50; `docs/coding_hints_reference.md:12, 16, 17` | Gap Verified. Aid-debate interaction Hypothesis | Yes. The headline spec curve is not deliverable as planned. |
| 11 | Major | Gold reliability | Jon codes 200 sentences last, after the sealed test and analysis, and no consequence is registered for a low α. The plan omits the noisy-gold sensitivity (README step 34). One coder vs the adjudicated label is agreement, not the reliability of the adjudication process. It also mixes in hint removal (Jon unhinted, gold hinted). His file shows show/date (row 1). "Weighted α" needs a stated estimator. | plan l.54; `README.md:33, 108`; `17_build_adjudication.py:410-446` | Verified | Yes for how much to trust DSL's "truth" |
| 12 | Major | Inference | No clustering, primary specification or permutation scheme is stated. There are 3 treated units (`26_main_h1h3.R:29`), so cluster-robust SEs are unreliable and DSL defaults treat sentences as independent. Outcomes (3 targets × 3 scores) × designs (FE, matched, TWFE, SCM) × rule switches create forking paths, and no primary spec is pre-registered. | plan §7 l.50; `26_main_h1h3.R:9-19, 29` | Verified | Yes for inference |
| 13 | Major | Architecture | The plan describes one 4-class BERT over 147M sentences. The README pipeline is a gate (steps 20/21) then stance (22/23). Gate errors are not validated under this plan, though DSL needs the composite prediction. `uncodable` is a fifth gold code (17:79) with no stated handling. Dropping uncodable gold rows from the labeled sample breaks known π. | plan l.7, l.40; `README.md:92-95`; `17_build_adjudication.py:79` | Verified | Possibly |
| 14 | Major | Compute | There is no compute plan. Missing are GPUs for two ~70B models (bf16 ≈ 140 GB VRAM each, or quantized, which changes outputs and must be pinned), throughput for 147M-sentence inference multiplied by rule-switch variants, Roar account/partition, Claude API cost and model-version pinning. | plan (absent) | Absence Verified. Resource figures Hypothesis | Feasibility and reproducibility |
| 15 | Minor | Validity of LLM labels | Candidate 3 uses "the better of 1 and 2" on dev before the others run, which is adaptive and has no stated criterion. Claude breaks ties in candidates 5 and 6, so the labels inherit API retirement risk. Models trained after Sept 2024 may know the indictment, and masking names does not remove content cues. Whether the date reaches the prompt is unstated. | plan l.23-29 | Verified (text). Knowledge leak Hypothesis | Minor |
| 16 | Minor | Sample | The practice tier includes "excluded pilot rows", which are unspecified and coded under older codebooks. The 274 rows are effectively Jared's labels (he double-codes and adjudicates them). About 50 Week-1 blanks are dropped from gold non-randomly. | plan l.13; `19d_ingest_josh_supp.py` header; `provenance.md:16` | Verified | Minor |
| 17 | Minor | Gold reliability | The 301 complete sentences are probably the 207 Jared-coded + 94 student-student rows (207 + 94 = 301). Current α and class counts may not represent the 1,555 student-student second codes due Dec 14. | `19a` header; PI counts | Hypothesis (arithmetic match) | Floors/ε chosen on unrepresentative numbers |
| 18 | Minor | Inference | The paired bootstrap resamples rows and ignores episode/show clustering in dev. | plan l.35 | Verified | Minor |
| 19 | Minor | Reporting | Six references are never cited in the text (Angelopoulos, Baumann, Burnham, Laurer, Pangakis & Wolken, Sprague). Halterman & Keith is dated 2026 here and 2025 in the Dec 3 review (DOI pan.2025.10017). Pan & Xu 2026 is unverified. There is no rule for the ≤1% unparsed rows at deployment. | plan l.21-22, l.33, l.62; review l.53 | Verified | No |

## Arbitrary decisions inventory

| Decision | Location | Current value | Justification found | Suggested sensitivity range |
|---|---|---|---|---|
| Recall floor, pos/neg per target | plan §4(b) l.33 | 0.5 [SET] | No | 0.3–0.7, plus a CI-based version |
| Signed-error margin | plan §4(c) l.33 | 0.05 [SET] | No | Needs power calc; 0.05–0.20 |
| Parse-rate floor | plan §4(a) | 99% | No | 95–99.5% |
| Ranking metric | plan §4.2 | Unweighted macro-F1, mean over 2 targets | No | π-weighted F1; stance-bearing-only F1 |
| Tie rule | plan §4.3 | 1,000 paired bootstrap, seed 123, 95% CI includes 0 | Partly | 2,000+ draws; clustered resampling |
| Simplicity order | plan §4.3 | single → double → CoT → vote → FT → Claude | No | Report the winner under each order |
| AAT ε | plan §6 l.44 | 0.15 [SET] | Cited, unverified | 0.10–0.20 |
| AAT coder count | plan §6 l.46 | 2 [OPEN] | Discussed | 2 vs 3 on a subset |
| Dev share | `19c:23` | 400/1,856 (21.5%) | Yes (Dec 3) | n/a (locked) |
| Top-up pool and size | `19f` | 300 of 1,175 Ukraine-named | Yes (Dec 4) | n/a (drawn) |
| Jon strata | `17:410` | 150 named / 50 not | Yes (Dec 4) | Add treated × period strata |
| Period cut | `19c:24`, `19f` | 2023-10-01 | Yes (first wire) | Show-specific contract dates |
| Decoding | plan l.29 | temp 0, max tokens TBD | Partly | Log; report run-to-run agreement |
| Model size/quantization | plan §3 | "about 70B/72B" | No | Pin exact weights + quantization |
| Rule-switch list | plan §7 | collusion, stop-aid, corruption | Partly | Add neighbor-ref, question valence if recodable |
| Min mentions per show-month | `26_main_h1h3.R:27` | MINMENT 5, MINTOT 10 | No | 1–20 (step 44 exists) |
| Uncodable handling | absent | n/a | No | Drop vs own class vs unmentioned |


# SECTIONS 3 ONWARD. THE PLAN AND SUPPORTING DOCUMENTS (same text as in round 0; Sections A to E)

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

# END. Return only the JSON object, with all 34 positions filled.
