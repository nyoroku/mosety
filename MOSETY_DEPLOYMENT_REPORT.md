# Mosety deployment verification

The design and search-integrity release is live at [Mosety Boat Rides Naivasha](https://www.mosetyboatridesnaivasha.co.ke/).

- Application release: [`7c416e5`](https://github.com/nyoroku/mosety/commit/7c416e53039abd9d527d8f289536c44b37bca879), pushed to `nyoroku/mosety`, branch `main`.
- Hosting: existing PythonAnywhere app `www.mosetyboatridesnaivasha.co.ke`, Python 3.10.12 / Django 5.2.17.
- Production database was backed up before updating code. Backup: `/home/mosety/deploy-backups/mosety-20261129T184733Z.sqlite3`. The local SQLite database was not pushed or copied over production.
- All 57 tests passed on the production runtime. Four pending migrations applied successfully. Static collection, Django checks and migration-drift checks passed. PythonAnywhere reload returned HTTP 200 with status OK.

## Live checks

Checks recorded at 2026-11-29 21:26 UTC (30 November 2026, 00:26 Africa/Nairobi):

- Homepage, experiences, prices, journal, filtered journal, booking form and new stylesheet returned HTTP 200.
- The redesigned homepage and its specific search title are live.
- Sitemap contains 328 URLs, all unique.
- The sampled town-template page returns `noindex, follow`.
- Booking planner preserves the sunset ride, 10 December 2026 and five adults. No test inquiry was submitted to the business.
- Eight guests on the standard private ride produce a KES 7,000 estimate for two boats.
- The sampled obsolete `/seo/` URL redirects to the correct private ride.
- Sampled page JSON-LD parsed successfully, with canonical URLs on the public `www` host.

Evidence: [live HTTP checks](audit-evidence/deployment-live-checks.json), [public-site recheck](audit-evidence/deployment-public-sites.json), [live browser checks](audit-evidence/deployment-browser-checks.json), [desktop](audit-evidence/deployed-desktop.png), [mobile](audit-evidence/deployed-mobile.png).

## Remaining domain issue

The bare domain `mosetyboatridesnaivasha.co.ke` still fails TLS certificate verification. Its DNS currently resolves to a different server from the working `www` site. Registrar/DNS configuration and valid TLS for the bare domain are still required before a reliable redirect can be served there. PythonAnywhere's `www` app has Force HTTPS enabled, and a direct HTTP request returned a redirect to HTTPS during deployment verification.

The original [audit](MOSETY_SEARCH_AND_DESIGN_AUDIT_2026-11-28.md) remains the record of pre-deployment findings. Ranking and AI-citation improvements need measurement after search engines recrawl the changes.
