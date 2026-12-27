# Farrsal Automation

The calendar runs in this repository at 10:17 and 22:17 UTC (17:17 and 05:17 WIB). GitHub may delay scheduled runs. This workflow never builds or deploys the website. Only scheduled runs and explicit manual runs with dry_run disabled on the default branch can write. Push checks use no database credentials.

Set repository variable FARRSAL_CALENDAR_ENABLED=false to pause calendar scheduling and writes. Radar uses its own existing gate FARRSAL_SYNC_ENABLED=true. Do not enable Radar just to run the calendar.

The calendar requires the repository secrets TURSO_DATABASE_URL and TURSO_AUTH_TOKEN for the existing savofinance-raw database. Each write requires a valid primary snapshot and preserves the prior snapshot in slot 2. Verify the final readback before treating a migration as complete. Do not run a second writer in SavoFinance.
