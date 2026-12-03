# Gold split lock (step 22), Dec 3, 2026

- File: `coder_review/_admin/gold_split_v1.csv` (Dropbox). 1,856 gold rows: 400 dev, 1,456 sealed.
- sha256: `b6895b2e358bb87f7dec3210e7d59e94e82085dc0f5c950eb163eb60d43089f4`
- Cells (stratum x period, cut 2023-10-01), dev / sealed: hard_negative post 18/67, pre 22/78; nonunion_random post 105/383, pre 98/356; union post 33/119, pre 124/453.
- Rule: no model, prompt or person designing the LLM labeler looks at sealed rows before the single pre-registered test run. Sealed rows = LLM test fold + DSL human sample. `p_sealed` per row gives the inclusion probability within cell.
- Labels on dev rows as of Dec 3: Jared-coded 41, student-pair 22, Week-1 student code only 337 (second codes due Dec 14).
