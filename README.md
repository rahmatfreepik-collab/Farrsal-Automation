# Farrsal-Automation

Dedicated server-side economic calendar and market radar for Farrsal. No website build, deployment, Cloudflare access, or publishing step. This repository only collects, validates, and optionally writes economic data to Turso.

Pushes run read-only checks. Scheduled runs stay inactive until the repository variable `FARRSAL_SYNC_ENABLED` is `true`. Production credentials are only passed to database steps for enabled, default-branch scheduled or explicitly non-dry manual runs.

See [setup, verification, and rollback](tools/farrsal-calendar/README.md). Keep the existing SavoFinance calendar workflow running until this repository has passed live source tests and staging database tests. Disable the old workflow before enabling production writes here. Never commit tokens or website files.
