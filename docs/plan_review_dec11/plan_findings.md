# Plan review findings: labeling pre-registration (Dec 11, 2026)

Sources: Claude red-team (`review/plan_claude.md`, C-#) and GPT plan review (`review/gpt_plan_review.json`, G-###), run blind to each other. Both verdicts amount to "revise plan first" (GPT: FAIL).
Status after merge, before debate. Decision column is for Jared only.

## Agreed (both models raised it)

| ID | Issue | Claude | GPT | Decision |
|---|---|---|---|---|
| A1 | BERT variants selected on the dev rows BERT trains on (in-sample selection) | C-6 Major | G-001 Critical | Dec 11 Jared: option (a). Train BERT variants without dev, select on dev, freeze settings, refit the winner including dev, run the sealed test once on that exact refit model. |
| A2 | DSL inclusion probabilities are only conditional; full sampling chain (corpus -> 8k -> Week 1 -> gold -> sealed; top-up path; pi = 0 exclusions) undocumented | C-4 Major | G-002 Critical | Dec 11 Jared: treat as minor. Disclose in the appendix that an earlier summer 2026 round used a prior codebook and its sentences were excluded from the new draws (pi = 0); no with/without check required. Old codes are not used (only post-redesign coding by Emily, Josh, Pam, Jared). Probability audit of the remaining chain still pending. |
| A3 | Estimand undefined: H3/H4 not covered by stance labels; H1/H2 denominators (predicted mentions, 5-mention filter, mention vs conditional stance) not frozen | C-3 Major | G-003, G-004 Major | Dec 11 Jared: not settled by design. (1) Stance outcome variants (combined pro-Russia/anti-Ukraine scale, proportion, ratio, or targets separately) all go in the appendix; main choice not critical. (2) H3 = not discussing Russia/Ukraine, drawn from the labels (mention gate). H4 = several content-difference measures, hardest. (3) Mention-rate issue footnoted in the manuscript; many approaches in the appendix. Open: fix the main spec before seeing results or show all variants as a specification curve. |
| A4 | Signed-error rule ill-defined (4 classes, denominator, treated-post vs all others, no uncertainty, penalizes a true effect) | C-5 Major | G-005 Major | Dec 11 Jared: deferred; all variants at the end. Default applied: removed from the model-selection gate, kept as an end-stage diagnostic (Jared may restore it as a gate). |
| A5 | Rare-class floors and macro-F1 ranking unstable (about 4 Ukraine-positive dev rows); ties, candidate order, no-eligible branch undefined; unweighted dev metrics | C-7 Major | G-006 Major, G-011 Moderate | Dec 11 Jared: option (a). Floors are a screen applied only when dev has a minimum class count (about 15; revisit after Dec 14 counts), else 'insufficient support'; fixed full tie-break order; if no candidate passes, stop and report. |
| A6 | AAT / gold reliability: relative bar, two-coder limits, no consequence for low Jon alpha; Jon excludes top-up; epsilon 0.15 unsupported. GPT recommends AAT option (c) | C-8, C-11 Major | G-008 Major | Dec 11: AAT option (a), two coders only (coding load). No pre-registered consequence for a low Jon alpha. Epsilon 0.15 kept as a loose guideline. |
| A7 | Sealed hygiene: fallback decided after sealed failure; PI both adjudicates sealed rows and designs prompts; roles and freeze dates not defined | C-9 Major | G-009 Major, G-012 Moderate | Dec 11: PI exposure to sealed rows (item 2) judged not an issue; no action. Fallback: existing plan stands (sealed used once, reported as-is); add one line to pre-reg and a git tag at freeze. No other action. |
| A8 | Contestable construct rules: switches cannot reach the corpus with 4-class outputs; codebook-defined index must be stated as such | C-10 Major | G-007 Major | Dec 11: option (d). Drop the rule-switch specification curve (cannot reach the corpus with 4-class outputs). State the measure is codebook-defined; justify rules in appendix. Edit pre-reg section 7. |
| A9 | No compute / reproducibility plan (model revisions, quantization, throughput, token limits, caching) | C-14 Major | G-013 Moderate | Dec 11: approved. In January LLM scripts: pin HF commit hashes + library versions in config; record quantization; greedy decoding, seed 123; cache raw outputs keyed by prompt hash; ~1,000-sentence Roar throughput test before full runs. |
| A10 | Uncodable, refusals and malformed outputs have no outcome handling (Claude also: gate vs single 4-class model conflict) | C-13 Major | G-014 Moderate | Dec 11: approved. Refusals and malformed outputs count as wrong on dev (report rates per model); one stricter-format retry; corpus fallback = runner-up label, counted. Human-uncodable rows excluded from scoring and DSL, count reported. No separate gate model; gate metrics derived from 4-class "unmentioned". |
| A11 | Citation inconsistencies (Halterman and Keith 2025 vs 2026; stale docs) | C-19 Minor | G-015 Minor | Dec 11: housekeeping; fix when pre-reg is updated. |

## Single-source: Claude only

| ID | Issue | Severity | Decision |
|---|---|---|---|
| S1 | Gold not blind to treatment: coders, adjudicator and Jon see show and date; only the LLM is masked. Expectation bias in treated-post gold passes into H2 via DSL | Fatal | Dec 11 Jared: acknowledge as a problem; no masking going forward and no blind-recode test; disclose in the appendix. |
| S2 | Too few treated-post gold rows (about 8 stance-bearing per target) to test or correct differential error | Major | Dec 11: verified. Gold funded-post = 46 rows (9 dev, 37 sealed) + 6 top-up; expected stance-bearing ~8 Russia, ~5 Ukraine (+~3 top-up). Decision (a): draw ~80 funded-post keyword sentences with known inclusion probabilities, ~20/80 dev/sealed, fold into the unreleased UA top-up (380 rows, one round). DEFERRED to end of findings list. Build as a numbered draw script (19h) mirroring 19f v2: seed 123, same exclusions plus ua_topup_v2 rows, saved pool + draw + sha256, recorded inclusion probabilities, synthetic test, 19g extended to stage both, GPT audit before release. |
| S3 | No clustering / primary spec / permutation scheme with 3 treated units and many outcomes x designs x switches | Major | Dec 11: approved (a). Permutation over placebo show triplets as primary inference; clustered SEs secondary. Triplets drawn once (seed 123), saved + hashed; ri2::conduct_ri with fixed permutation matrix; same fixest formula; synthetic null/effect test; numbered pipeline script; GPT audit before results. |
| S4 | Step-by-step base model chosen adaptively; Claude API retirement risk; post-2024 models may know the indictment | Minor | Dec 11: approved all three. Step-by-step variant runs on both bases (two candidates); archive Claude raw outputs, disclose, open-weights wins ties (Jared: general preference for open-weight models); show name and date excluded from prompts. |
| S5 | Practice tier "excluded pilot rows" unspecified; Week-1 blanks dropped non-randomly | Minor | Dec 11: drop "excluded pilot rows" (practice = Josh's 274 only). Week-1 blanks (~50): have students double-code them under v2.6 so gold returns to the full seeded random Week-1 subset; fold into the deferred top-up round. Verify exact count and fold assignment first. DEFERRED to end with S2. |
| S6 | 301 complete sentences may not represent the 1,555 student-student codes | Minor (hypothesis) | Dec 11: approved. After Dec 14 ingest, recompute alpha and class counts by pair type; revisit A5 minimum class count. Jared: hard task, adjudication covers disagreements. |
| S7 | Paired bootstrap ignores episode/show clustering (overlaps G-011) | Minor | Dec 11: ignored. Dev has 400 episodes for 400 rows (one sentence each), 126 shows, max 22 rows; selection is on point estimates. |

## Single-source: GPT only

| ID | Issue | Severity | Note | Decision |
|---|---|---|---|---|
| S8 | October 7 shock six days after the Oct 1 cut; feed composition; show-specific measurement error could be read as a funding effect | Major (Hypothesis) | Jared ruled Oct 7 out of scope on Dec 3; the measurement-diagnostics part may still stand | Dec 11: approved. Appendix table of labeler error (F1 + signed error) per funded unit (Tim Pool network, Rubin, Benny) vs comparison, pre/post, on sealed gold + top-up; relies on S2 funded-post rows. |
| S9 | Practice-tier designation before model runs does not by itself establish independence from human labels | Moderate (part of G-012) | Dec 11: approved. One-sentence appendix disclosure that practice-tier labels reflect Jared's reading; no other action. | |

## Debate
Round 1 pending: Claude red-team responds to G-findings; GPT responds to C-findings (paste file). Positions KEEP / WITHDRAW / ADOPT / DISPUTE with evidence.


## Code review (code_review_dec11.md) decisions

Dec 11: Jared approved fixing all 11 items as one bundle with the deferred top-up work (S2 funded-post draw, S5 Week-1 blanks), then one GPT audit before release. Item 8: Jon gets opaque ids (jon_001...) with a private key.
