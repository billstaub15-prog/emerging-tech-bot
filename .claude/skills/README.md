# Skills from day-trader-skill

trader-news, trader-analyst and trader-alerts are copied unchanged from
https://github.com/Jakeschincariol/day-trader-skill (commit 3d0f4ef, MIT license, see LICENSE-day-trader-skill).
They only read public data (Yahoo Finance, SEC EDGAR) and never place orders.

The SEC parts need a contact in the User-Agent: set SEC_USER_AGENT="Your Name your@email" in your environment.
Without it, the news check skips SEC filings and the earnings analyst does not run.
