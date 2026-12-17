# Prospective risk policy verification

Existing counts describe decisions made at assessment time. Historical High scores were 66-79 and Critical scores 80-81. All 410 High and 129 Critical rows were created from 18 to 25 September 2026 UTC. The [baseline distribution](policy-before.json) gives score frequencies and dates. The old company configuration was last updated on 6 December. Its previous thresholds and any intervening edits cannot be reconstructed from the database. An 80 cutoff fits those Critical scores but cannot be established as the policy then in use.

At the approved change the service compared the old policy, wrote the new one, and read the audit row back. Ordered full-row checksums and counts for all 1,064 existing assessments and 145 generated reports were identical before and after. Older policy snapshots remain null. New rows record the thresholds actually used. A resumed explanation uses the original assessment. Explicit reassessment is distinct from retrying an interrupted explanation.

Overview, Risk distribution, company health, feed, Analytics and report calculations use stored levels. High excludes Critical. Date windows and publication filters can change the population. Existing report files retain their original data. The [restored database probe](check_risk.py) checks company isolation, duplicate delivery, boundaries, reassignment, aggregate consistency, late completion and failed save rollback. A synthetic reassignment in that disposable restore tests aggregate invalidation only.

The database migration adds an audit table and nullable policy snapshot. Downgrade is guarded once audit or policy data exists. A clean rollback was rehearsed before applying the migration locally. Preserve audit history when planning any production rollback.

## Runtime verification

[Chrome replay](check_policy_ui.py) used the actual aggregate responses from before the policy change and after restart. High moved from 410 to 412 with one arrival transition. Critical stayed at 129 with zero transitions. Replaying the identical response produced no second transition. The slider check confirmed bounds, independent edits and a controlled save failure followed by reloading the active 65 value.

The old permissive test of 99 and 100 boundaries now uses the legacy read schema. Strict writes reject these settings. Approval was specific to OpenAI. The generic scoring defaults were preserved.

At 23:43:59 IST, the [final sample](policy-after.json) contained 17 assessments with the approved snapshot. Eleven scored 56-58 and were Medium. Six scored 68 and were High. None reached 85. Total High rose from 410 to 416 and Critical remained 129. No report snapshots were rewritten.
