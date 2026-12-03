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