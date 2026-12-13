# Risk results

The local scoped API at 15:51 IST showed 3,034 articles, 1,032 processed, 410 High and 129 Critical. Database counts were 169 Low, 324 Medium, 410 High and 129 Critical. All 47 assessments since the 985 baseline were Low with maximum score 80. The saved threshold warning explains why. High and Critical are separate buckets.

[Restore check](check_risk.py) generated a historical article only on a disposable copy. A timeout scheduled retry, duplicate and foreign deliveries stopped, and the failure left risk unchanged. The fixture applied scores 39, 40, 60, 80 and 70 at default cutoffs. The Overview counts and Risk distribution agreed at each step. Reclassification moved one record between buckets, duplicates did not increment totals, another company remained unchanged and the scoped risk version advanced every time. This checks persistence and aggregation separately from model inference. The real database received no fixtures.
