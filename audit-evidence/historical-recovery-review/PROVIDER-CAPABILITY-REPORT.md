# Publication evidence and request budget

Google News RSS returned provider publication timestamps for date-filtered searches. Each result is filtered again against the exact UTC interval. RSS has no trustworthy total, retention guarantee or exhaustive continuation. Near the cap the adapter schedules up to five configured query variants. RSS remains partial even on an empty response. Timestamps were checked against feed metadata. Publishers were not independently audited.

GDELT's configured discovery timestamp does not verify publication. Each day records source_unavailable with index_time_only. This auxiliary source does not certify dates. NewsAPI was disabled. Its archive adapter requires explicit enablement and a positive RECOVERY_NEWSAPI_BUDGET. It supports recursive splitting, page cursors and incomplete results at caps. Its paid plan and real retention were not tested.

The initial estimate was 86 closed-day searches plus the open day before variants and retries. No dependable remaining RSS quota was exposed. The supervised run used one probe, eleven successful day searches and one timeout, spaced and stopped on error. The failed 10 December window succeeded after the retry delay. No paid archive requests were made. An additional scheduled open-day request added two articles and skipped one duplicate. Its continuation remains pending. Scheduled work continues separately. No source was treated as an exhaustive OpenAI archive.

## 13 December follow-up

The [official OpenAI feed](https://openai.com/news/rss.xml) returned 888,902 bytes with 1,459 dated entries from 11 December 2015 to 11 December 2026. The adapter filters a 30-minute public snapshot by publication interval and always returns partial. Only the exact configured feed qualifies. No source was added to tenant configuration. No licence or redistribution rights were inferred.

[NewsAPI Everything](https://newsapi.org/docs/endpoints/everything) provides publication ranges and pagination. [Plan limits](https://newsapi.org/pricing) need client verification before use. [GDELT DOC](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) supports discovery. The current adapter cannot establish original publisher timestamps. No general publisher scraping or paid subscription was enabled.

## Targeted recovery review

Rechecked [NewsAPI pagination](https://newsapi.org/docs/endpoints/everything), [commercial terms and retention](https://newsapi.org/pricing) and [GDELT DOC search](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/). No paid access or unapproved publisher feed was enabled. The OpenAI official feed remains opt-in. Neither its observed date span nor the search feeds establish exhaustive historical coverage. GDELT returned HTTP 429 during two live-only runs. A later run completed and collected 13 candidates across sources, storing five. After its own bounded retries a GDELT rate-limit warning now triggers a ten-minute shared pause. Live source locks are released after each source commits so GDELT delays do not hold Google locks.
