# Runtime findings before changes

On 13 December at 15:25 IST the local OpenAI API returned 2,897 total, 985 triaged, 410 high and 129 critical. PostgreSQL had 122 low, 324 medium, 410 high and 129 critical. The latest 33 assessments by ID were all low. The prior screenshot had 983 triages. No synthetic increment is warranted. Totals include legacy triage associations. The processing outbox tracks only recovery admissions.

The shared invalidation key used whole-second collection, triage and poll timestamps. Risk can commit later without changing that key. Alert delivery controls do not define classification. The score classifier tests critical before high.

The saved OpenAI thresholds were 98, 99 and 100. The formula weights priority at 40%, urgency at 40% and confidence at 20%. The maxima are 80, 100 and 100 respectively. Therefore the highest attainable score is 92. No new assessment can enter even Medium under this configuration. Historical assessments preserve their classifications. A warning now explains the limit. No tenant thresholds were changed.
