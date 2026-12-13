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

Use the loopback development profile only on a trusted machine. Protected environments require OIDC company and role grants. See [client configuration](audit-evidence/final-production-review/CLIENT-CONFIGURATION-REQUIREMENTS.md).

Back up PostgreSQL and run `..\.venv\Scripts\python.exe -m alembic upgrade head` from `backend`. Start the application with `.\start-media-intelligence.ps1`. The launcher starts separate live, archive collection and article processing workers. Restart older combined workers during upgrade.

The API and worker startup hooks enqueue recovery. Beat polls live sources every minute by default and checks the historical calendar every 30 seconds by default. The dashboard polls scoped status while visible. Opening the browser does not start a new collection.

For background monitoring, `.\install-background-monitoring.ps1` registers per-user sign-in tasks for Redis, all three workers and Beat. Reinstall existing tasks to pick up the queue split. Inspect tasks with `.\check-background-monitoring.ps1` or unregister them with `.\uninstall-background-monitoring.ps1`.

See [calendar settings and recovery](audit-evidence/historical-recovery-review/INGESTION-ARCHITECTURE.md) and [verification limits](audit-evidence/historical-recovery-review/FINAL-IMPLEMENTATION-RESULTS.md).


These local tasks run only while this PC is awake and the user is signed in. They do not keep collecting while the PC is shut down or asleep.
