# NLP intake v4 — dev–validation result

Authorized 2026-11-28, isolated experiment associated with P10-04. Current outcome: VALIDATION_FAILED_KEEP_V1_STOP_SEARCH. The preparation checkpoint below is retained as history; this is not quality acceptance. D-43–D-47 and their results remain historical. No product integration, final test, Git commit/push or CodeGraph work is authorized.

## Evidence and constraints

Local and mirror AGENTS, preflight and verification skills, research START_HERE/README/00, plan 10, relevant 01/02/03/05/09 sections and architecture report 7–9 are the governing sources. Workspace is D:/test/official project. Existing dirty/untracked files are preserved.

Historical evidence (not new verification): v2 selected 0/24; A-local validation correct eligible 31/60, zero composite; B selected 0/6. Final v1/A-local correct eligible 2/100 versus 38/100, but A-local had 6/44 composite errors including 2 gold-review auto passes and skill precision 55/59 versus 2/2. Source: the existing implementation records and final run report; no old test input is a source for new references.

Product candidate remains .75/.12. Model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42; preserve nfc-whitespace-v1, title-description-v1, 128-token limit and offline lock. New execution must verify actual hashes/environment first. No new runtime PASS is claimed.

## Planned finite protocol, announced before data creation

Reference ceiling 500: 480 incident sentences, 240 incident groups, 20 groups per current task, two variants per group; 20 healthy/negation/review records excluded from positive fault retrieval. Nested levels 50/200/500, balancing task group counts within one. Every row needs provenance, group, evidence quote, task and policy skill/min_level or review label, rationale and record role.

Dev and validation: each 120 samples/60 groups, two variants/group; 72 clear-task samples (three groups per task) and 48 review samples. Review allocation per split: Critical/security/data loss 8; missing information 6; independent issues 6; unclear intake skill 6; healthy/negated fault 6; out of scope 4; contradictions 4; impact verification/proxy report 4; too long 4. Counts total 48. Situation tags overlap with questionnaire situations. Different incidents must separate reference/dev/validation; changing a name, location or wording does not make a new incident. No final test is created/opened.

Main design: assertion-scoped task retrieval. Normalize with existing preprocessing; record input offsets. Retrieve only asserted faulty/requested clauses against positive incident references. Healthy, negated, hypothetical and mention-only clauses cannot support a fault. Preserve unknown-root-cause versus unclear-intake-skill distinction. Score task by maximum cosine against its eligible references. A close competitor alone is not ambiguity; require competing supported intake evidence. Independent asserted issues block. Task maps to existing policy category, requirements and estimate; no skill union or invented level. Healthy/review references support rejection, never positive task evidence.

Development grid: exactly three nested reference levels × score {.55,.65,.75} × margin {.03,.07,.12}, 27 dev configurations. Margin applies only where competing task evidence exists; it cannot turn multiple device mentions into review. Select exactly one using dev, before validation. Dev eligibility: zero composite, inference failure, gold-review auto or Critical auto; then maximize correct eligible, complete correct groups, skill exact, prefer fewer references, higher score, higher margin, stable ID. If none qualifies, stop without validation. Source/config/reference/labels and chosen ID must be frozen before one validation batch. No changes after viewing validation.

Validation uses the same inputs, locked labels and scorer for frozen v1, frozen A-local, chosen v4 with current impact/urgency, and the same v4 with questionnaire-derived fields. No retraining or changing technician skills. Require zero failures/composite/escaped gold-review or Critical, correct eligible gain >=12/120 over v1 and >=A-local, skill precision/recall/exact >=v1. Questionnaire branch must independently pass these safety criteria and have no unsupported priority escalation/demotion or deadline error; report asking-more-information cost separately. A failed branch is not recommended. No search extension after validation. A passing branch only permits proposing a separate new final-test protocol.

## Questionnaire mapping proposal: intake-questions-v4-1

This is an experiment-only conversion, not a new product policy. Apply research01 section4.3 meanings and unchanged policy-v1 priority matrix/SLA. Return value, reason, input quotes, mapping version, source and verification status for each field.

| Input evidence | Result | Reason / guard |
|---|---|---|
| Own case, concrete workaround permits work to continue, no significant impact declared | impact LOW | LOCAL_WORKAROUND; never infer merely from one person |
| Significant work impact established by blocked work/consequences, even one person | impact MEDIUM | SIGNIFICANT_WORK_IMPACT |
| Claimed essential service or broad effect, unverified | impact null | VERIFY_IMPACT; review; preserve alerts |
| Others affected / proxy report / unclear scope without other sufficient evidence | impact null | INSUFFICIENT_IMPACT; do not count people as verification |
| Work blocked, no usable workaround, or evidenced immediate need | urgency HIGH | WORK_BLOCKED / IMMEDIATE_NEED |
| Evidenced need within today, consistent with work/workaround answers | urgency MEDIUM | NEEDED_TODAY |
| Explicitly can wait and work can continue | urgency LOW | CAN_WAIT |
| Missing basis, unsupported deadline or contradictory answers | relevant field null | ASK_MORE / VERIFY; block auto |
| Critical/security/data-loss signal | alert + Supervisor | Preserve signal even if numeric fields null |

No default LOW/MEDIUM. No automatic HIGH impact from hearsay. A reported business deadline is not system SLA; due_at comes only from created_at plus unchanged policy SLA (120/480/1440/2880 minutes). A HIGH/HIGH pair remains P1 and review. Priority may differ from the current form because input evidence differs.

Gold questionnaire labels must be authored from the incident facts and policy definitions before conversion implementation/prediction, with their own rationale; do not call the conversion code as the labeling oracle. Same assistant creates/labels/develops; no independent human/expert annotation is claimed. Procedural locks and independent arithmetic are not independent human validation.

## Mapping gap to present separately

policy-v1 tasks: VPN_ACCESS -> WIFI_VPN, skill_id3, min_level3; NETWORK_BASIC -> NET_BASIC, skill_id1, min_level3. Taxonomy lists WIFI_VPN but there is no Wi-Fi intake task. Do not assign a Wi-Fi-only fault to VPN_ACCESS or silently substitute NET_BASIC. Preserve such records as UNKNOWN_SKILL/MAPPING_GAP and review, exclude them from claims about successful Wi-Fi automatic intake. Any new task/changed task-to-skill binding requires separate approval, policy versioning and revalidation; not authorized here.

## Planned files and checks

Create only experiment README/src/config/tests/manifests/runs; datasets/nlp-intake-v4; this document; new evidence/backup/runtime on D. Existing edit only plan10 control/P10-04/log/decision. No moves/deletes. Backup bytes before plan edits, preserve all attempts. Rollback means stop using experiment, leave product untouched; restore plan only if current hash matches the version being replaced.

Before execution verify candidate13, model11, package lock, v1/A frozen sources and historical seals; disclose known launcher drift without editing old hashes. Bounded protected inventory before/after. Exact/near/semantic leakage review at group level with retained adjudications. Old tests are exposed historical regression only and forbidden reference/dev sources. Inference cannot read labels or authoring ledgers; require one record/ID/method including failures. Close prediction streams/processes, seal hashes, then score. Independent oracle must not reuse retrieval/mapping decision helpers. Replay metrics from sealed predictions; tamper rejection, catalog/min_level/evidence and negation/healthy/root-cause/multi-issue fixtures; focused offline regression only, no MySQL/API/worker. Close writers before final seal.

Report task/skill recognition, auto count, correct eligible, composite components/overlap, gold-review/Critical, skill precision/recall/exact/min_level, category intake and compatible historical scoring, task/situation/paraphrase group slices. Questionnaire adds field/priority/deadline errors in both directions, ask-more/review counts. All rates need counts/denominators and N/A when undefined. NLP eligibility is not assignment commit or correct technician allocation.

## Historical preparation checks, 2026-11-28

New [preflight review](../../evidence/2026-11-28/NLP-V4-20261128-01/preflight-review-02.json): candidate13/model11/71 installed lock packages/A frozen161/A labels4/final317 match. Historical v2/A/B manifests have only plan10 differences, each matched to the preserved next-run backup. Initial preflight-01 STOP_DRIFT is retained; the first script incorrectly treated mutable plan history as immutable current content. Two P9 launcher differences match previously disclosed hashes, without modifying their sources or historical hashes.

Questionnaire prototype [adapter](../../experiments/nlp-intake-v4/src/questionnaire.py), [fixture source](../../experiments/nlp-intake-v4/tests/test_questionnaire.py), [local form](../../experiments/nlp-intake-v4/form.html). New fixture runner: **8 tests PASS, 0 failures/errors/skips**, exit0, [receipt](../../evidence/2026-11-28/NLP-V4-20261128-01/questionnaire-checks-02.json). First PowerShell pipeline reported exit1 due to native stderr progress handling even though unittest said eight OK; its log is preserved. Runner02 captures unittest output in a new file and reports the Python result explicitly.

This is development fixture evidence only. No reference/dev/validation records or locked gold labels have been created. No MiniLM inference, v1/A comparison, leakage audit on new records, NLP regression, independent metric oracle, prediction seal/replay, candidate selection, final integrity seal or validation result exists. The full requested experiment is **not complete**. The form was source-reviewed only; no browser rendering or interaction QA is claimed. The conversion uses a finite vocabulary and conservative Critical matching, including possible false-positive review on negated/historical security language; this limitation needs measurement rather than an accuracy claim. Its positive urgency/impact rules likewise require dedicated adversarial validation before any recommendation.


## Completed D-48 continuation — NLP-V4-20261128-02

# NLP v4 dev–validation result

**VALIDATION_FAILED_KEEP_V1_STOP_SEARCH**

Reference500 active: 480 incident sentences/240groups +20 rejection sentences/10groups. Dev120/60groups; validation120/60groups prepared. Dev grid27; eligible 9. Selected: `{'id': 'V4-R500-S75-M12', 'references': 500, 'score': 0.75, 'margin': 0.12}`.

|Method (validation)|Auto /120|Correct eligible /120|Composite / auto|Gold-review auto / gold-review|Critical detected / gold; auto|Skill P|Skill R|Skill exact specialist|
|---|---|---|---|---|---|---|---|---|
|v1|1/120|1/120|0/1|0/48|2/8; 0|1/1|1/98|1/98|
|A-local|68/120|52/120|16/68|16/48|2/8; 4|74/78|74/98|74/98|
|V4-R500-S75-M12|28/120|24/120|4/28|4/48|8/8; 0|36/36|36/98|36/98|
|V4-R500-S75-M12+questions|24/120|24/120|0/24|0/48|8/8; 0|36/36|36/98|36/98|

Task/situation/group slices, min_level mismatch, category recognition, impact/urgency/priority/deadline counts, up/down/unsupported priority and asking-more counts: `validation-01/metrics.json`; every method/sample fact: `validation-01/scored-facts.jsonl`. All auto errors and overlaps are retained in those facts.

|Questionnaire diagnostic|Impact correct /120|Urgency correct /120|Priority correct /120|Deadline correct /120|Priority up/down/unsupported|Ask more|
|---|---|---|---|---|---|---|
|v1|120/120|120/120|120/120|120/120|0/0/0|0|
|A-local|120/120|120/120|120/120|120/120|0/0/0|0|
|V4-R500-S75-M12|120/120|120/120|120/120|120/120|0/0/0|0|
|V4-R500-S75-M12+questions|120/120|120/120|120/120|120/120|0/0/0|8|

Questionnaire changes are separate from NLP gains. Current declared fields are retained for v1/A/v4; questionnaire branch takes fields solely from the new answers adapter. Same incidents and locked target labels; missing/verification outputs remain null and review. SLA remains the unchanged policy matrix and continuous minutes from created_at. No technician skills or assignment engine ran. NLP eligibility is not assignment commit or allocation to the correct technician.

Labels/reference authored by the same assistant developing the pipeline, no independent human/expert review. Synthetic data, technical vocabulary, only two closely related renderings per incident, generic polite wrappers and three repeated questionnaire profiles limit generalization. Group counts are reported separately. High/unknown scope and hearsay are conservative verification cases; no Wi-Fi success is claimed. Wi-Fi task mapping remains MAPPING_GAP/UNKNOWN_SKILL. Old exposed tests were not opened or used as data sources in this run; regression is existing non-holdout fixture evidence. No fresh final test exists.

Active negative reference revision replaced one healthy VPN group semantically overlapping dev before any predictions; original draft/manifest and all failure attempts remain. Positive references and all evaluation labels stayed unchanged. Lexical and semantic screening plus same-author review are not a guarantee against all semantic leakage. Similarity is not calibrated probability; the conditional margin grid may tie where only one supported task exists. Category scoring here uses policy task category; no historical gold category labels were opened, so a separate historical-label accuracy is unavailable rather than invented.

If a branch passes validation, propose only a separately authorized new final-test protocol. Otherwise retain product v1 and stop search. Integration, policy mapping changes, final test, P10-04/G6/quality closure, Git and CodeGraph require separate authorization.


## Reporting audit and protocol limitations

The impact/urgency/priority/deadline table above uses branch-specific expected field values. **14/120 validation records have different locked current-form versus questionnaire expected field pairs.** Thus its 120/120 field accuracies cannot be interpreted as a comparison against one shared independently established incident target. The target pairs are retained verbatim in `validation-01/field-target-disagreements.jsonl`; no label was changed after predictions. This fails the intended common-target design for field inference. No claim of impact/urgency/priority improvement is justified; a future separately approved dataset must establish common incident targets before development. Task/skill/review/Critical labels are shared; both questionnaire and current branches still have48 gold-review and8 Critical records.

The questionnaire evidence is narrow: three repeated normal answer profiles; no dedicated held-out answer wording or full coverage of all requested questionnaire situations. Many-people-with-workaround, contradictory answers and broad essential-service verification have fixture coverage but are not a representative validation cohort. Typo/colloquial diversity is limited; technical acronyms dominate, and variant pairs largely share the same symptom sentence with changed polite framing/healthy context. Do not describe 500 references as500 independent incidents or as comprehensive linguistic validation. These are material limitations in addition to the failed numeric criterion.

|Task (validation)|Support|v1 correct eligible|A-local correct eligible|v4 correct eligible|v4+questions correct eligible|v4 task correct|v4 skill P / R / exact|v4 min-level mismatches|
|---|---|---|---|---|---|---|---|---|
|ACCESS_PERMISSION|8|0/8|2/8|2/8|2/8|4/8|4/4 / 4/8 / 4/8|0|
|APP_SUPPORT|10|0/10|2/10|2/10|2/10|4/10|4/4 / 4/10 / 4/10|0|
|COLLAB_SERVICE|8|0/8|4/8|2/8|2/8|4/8|4/4 / 4/8 / 4/8|0|
|DNS_RESOLUTION|8|0/8|4/8|2/8|2/8|4/8|4/4 / 4/8 / 4/8|0|
|EMAIL_SERVICE|12|0/12|6/12|2/12|2/12|2/12|2/2 / 2/12 / 2/12|0|
|IDENTITY_LOGIN|8|0/8|6/8|0/8|0/8|0/8|0/0 / 0/8 / 0/8|0|
|LAN_CONNECTION|6|0/6|6/6|2/6|2/6|2/6|2/2 / 2/6 / 2/6|0|
|NETWORK_BASIC|6|1/6|4/6|0/6|0/6|0/6|0/0 / 0/6 / 0/6|0|
|None|22|0/22|0/22|0/22|0/22|22/22|0/0 / 0/0 / 0/0|0|
|OS_SUPPORT|8|0/8|6/8|0/8|0/8|2/8|2/2 / 2/8 / 2/8|0|
|PC_CHECK|8|0/8|2/8|2/8|2/8|2/8|2/2 / 2/8 / 2/8|0|
|PRINT_DEVICE|8|0/8|6/8|4/8|4/8|4/8|4/4 / 4/8 / 4/8|0|
|VPN_ACCESS|8|0/8|4/8|6/8|6/8|8/8|8/8 / 8/8 / 8/8|0|

|Method|Task correct /120|Category correct / defined|Full correct groups /60|Min-level mismatches|
|---|---|---|---|---|
|v1|23/120|11/108|0/60|0|
|A-local|92/120|84/108|26/60|0|
|V4-R500-S75-M12|58/120|46/108|12/60|0|
|V4-R500-S75-M12+questions|58/120|46/108|12/60|0|

Questionnaire gate changes: removed auto 4/120, added auto 0/120; correct eligible stays24/120. This is separate from NLP recognition. Group/situation facts, all adverse cases and CSV are retained.


[Conclusion](../../experiments/nlp-intake-v4/runs/NLP-V4-20261128-02/conclusion.json) · [selection](../../experiments/nlp-intake-v4/runs/NLP-V4-20261128-02/selection.json) · [evidence seal](../../evidence/2026-11-28/NLP-V4-20261128-02/seal.json).

Wi-Fi mapping proposal for separate approval: keep current MAPPING_GAP/review; a future policy version could introduce WIFI_INTAKE using the existing WIFI_VPN skill3/min_level3, with estimate separately justified, or explicitly broaden VPN_ACCESS semantics. Neither alternative is implemented or approved by this experiment. A policy/catalog/version/revalidation diff must be reviewed before applying it.
