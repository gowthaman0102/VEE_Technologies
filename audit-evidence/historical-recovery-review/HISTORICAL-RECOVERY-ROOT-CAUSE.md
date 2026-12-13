# Why the previous progress stopped

The legacy checkpoints described a mutable work list. Google News had 12 of 22 windows and GDELT had 3 of 28. Summing those counters produced 15/50, or 30%. Their last coverage hints were 4 December at 10:28 UTC and 23 November at 08:00 UTC. Both had recorded HTTP 429 errors. The latest source timestamp concealed older gaps. The live API also returned placeholder processing counts.

Initial planning used recent articles and a limited lookback. New windows could displace old work. Exhausted retries or warnings could leave the work list without proving success. Live polling updated checkpoint hints independently of historical completeness. Unscoped collection used the first active company, and a global provider ID constraint could suppress another company's association.

At inspection the newest OpenAI publication was 12 December 2026 at 14:14:43 UTC. The reported 6 December maximum had already changed. Of 86 closed days from 18 September through 12 December, 62 had no company-owned articles. The empty ranges were 25-27 September, 1-12 and 17-31 October, 1-22 and 24-29 November, and 7-10 December. The other 24 days still required verification.

## 13 December follow-up at 15:25 IST

Only PostgreSQL was initially running. Starting Redis showed no queued archive work. Chrome still showed 0/86 and an active December 12 date because the summary counted expired in_progress leases. Google had 11 partial closed days and 75 unresolved. The old five-minute check allowed one page per source per tick and shared its queue with slow model jobs. Claims incremented attempts before worker execution. At baseline 361 recovered articles included 343 pending extraction, ten embedded without triage and eight finished. Pointer tracking returned early outside a local spotlight.
