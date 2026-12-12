# Verify semantic search and isolate report attachments

Target branch is main. Source branch is fix/ingestion-catchup. Ready for code review. Production release remains blocked.

## Implementation

- Scope vector comparisons to the active embedding model and preserve collection timestamps and publisher metadata.
- Reject report attachments from a different company before resolving recipients.
- Update Starlette to 1.10.0 to remove the test-client deprecation warning.
- Add isolated checks for search ranking, browser motion, scheduled batch generation and recipient selection.

## Verification

501 backend tests passed. Frontend lint, type checking and build passed. Chrome completed 48 viewport checks. The configured MiniLM provider and pgvector returned three ranked results. The browser displayed their measured similarity values across both widths and four motion settings. Two local schedules produced two intercepted emails and six attachments, with no new batches on immediate repeat. The database restore and one-step schema rollback passed. Dependency scans reported zero known advisories.

## Required before client release

Obtain client OIDC registration and two real test accounts. Exercise the approved SMTP provider, retries and recorded delivery status. Verify all remaining motion and accessibility cases, authenticated live controls, staging workloads, infrastructure and recovery targets. Review [current release evidence](FINAL-RELEASE-VERDICT.md).
