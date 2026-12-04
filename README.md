# AI Media Intelligence Platform

Real-time AI-powered news monitoring and crisis intelligence prototype.

## Core Features

- Real-time news ingestion
- Article extraction and normalization
- Deduplication
- Semantic discovery
- Context-aware relevance detection
- LLM-powered analysis
- Sentiment analysis
- Theme detection
- Entity extraction
- Business rules
- Risk scoring
- AI-generated crisis briefs
- Real-time alerts
- SLA monitoring
- Analytics dashboard

## Run locally on Windows

Keep API access restricted to trusted operators. The API has no application-level authentication or tenant authorization.

Start the application with `.\start-media-intelligence.ps1`. The launcher waits for the API and dashboard before reporting readiness.

Opening or returning to the dashboard queues an immediate live ingestion run. Celery Beat continues polling at the configured interval (60 seconds by default), and the dashboard refreshes its data when a poll completes. Poll tasks expire after one interval if the worker is busy, preventing stale scheduled or on-open polls from accumulating behind longer-running ingestion.

To keep article polling active while the dashboard is closed, run `.\install-background-monitoring.ps1` once. It installs per-user sign-in tasks for Redis, the Celery worker, and Celery Beat; the worker and scheduler wait for Redis before starting. Use `.\check-background-monitoring.ps1` to check the tasks or `.\uninstall-background-monitoring.ps1` to remove them.

These local tasks run only while this PC is awake and the user is signed in. They do not keep collecting while the PC is shut down or asleep.
