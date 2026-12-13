# OpenAI threshold calibration, 13 December 2026

The approved policy is Medium 40, High 65 and Critical 85 for future assessments. It replaced 98/99/100 at 16:06:58 IST. No other company or scoring weights were changed.

Priority has values 20, 50 and 80, urgency 25, 50, 75 and 100, confidence 0 to 1. The weighted sum uses 0.4 times priority plus 0.4 times urgency plus 20 times confidence. Minimum = 8 + 10 + 0 = 18. Maximum = 32 + 40 + 20 = 92. The regression test enumerates all priority and urgency combinations with confidence in hundredths and reaches every integer from 18 through 92. This follows from the existing bounded priority scale. No evidence justified changing the weights or renormalizing scores.

## Approval comparison

An initial read of 1,054 assessments yielded these prospective distributions if applied to all records. These are projections only.

| Thresholds | Low | Medium | High | Critical |
|---|---:|---:|---:|---:|
| 40/65/80 recommended | 0 | 288 | 587 | 179 |
| 40/65/85 approved | 0 | 288 | 766 | 0 |

A product announcement scored 56, a regulatory item 68 and security reporting 78 to 81. A legal story also scored 80. Score alone does not prove event severity. The approved setting reserves Critical for stronger evidence than any sampled score. For example high priority and critical urgency need at least 0.65 confidence to reach 85. Revisit precision with labeled examples before client acceptance.

Two more rows arrived before the [baseline export](policy-before.json). At 1,056 records, the approved cutoffs would have put 289 in Medium and 767 in High. No historical reclassification was performed.

New configuration writes require three ordered, bounded integers. Legacy settings remain readable and an out-of-range policy shows a warning alongside a separate unsaved proposal. Protected writes require an authorized editor or admin for the company. A transaction records actor, old and new values and time. The controlled local update uses an operator approval marker because no production identity provider was connected.
