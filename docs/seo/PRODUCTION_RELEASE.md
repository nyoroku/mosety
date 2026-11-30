# Mosety SEO growth production release

Deployed 30 November 2026, Africa/Nairobi, to [Mosety Boat Rides Naivasha](https://www.mosetyboatridesnaivasha.co.ke/). The PythonAnywhere application checkout uses [release 6f789cc](https://github.com/nyoroku/mosety/commit/6f789cc044903766e50ace611162d85730736f54).

The code release was followed by the owner-approved [editorial and price publication](PUBLICATION_AND_PRICE_BENCHMARK.md). The record below describes the initial code release.

## Deployment verification

- Created a verified SQLite online backup at `/home/mosety/deploy-backups/mosety-seo-growth-20261130T150303Z.sqlite3` before migrating. All 76 tests passed on Python 3.10 and Django 5.2.17 against an isolated staging database. All 11 migrations applied successfully on production, database integrity was `ok`, migration drift was empty, and the application reloaded successfully.
- Configured a private Django signing key on the host, disabled debug and enabled secure session and CSRF cookies. The key change clears old sessions. The hosting edge continues handling HTTPS for www, and the application can redirect direct requests for the apex after DNS and TLS are ready.
- The post-release public web crawl covered 404 URLs. The aggregate sitemap and seven groups agree on **328 canonical URLs**. The production SEO audit verified zero broken internal links, unreachable sitemap pages, missing or duplicate metadata, schema errors or request errors. A timestamped audit run is available in Django admin. Live commercial and planning routes returned HTTP 200 with a single preferred canonical and valid JSON-LD. The held town-template page stayed out of the sitemap and returns noindex.
- The live booking form preserved a preselected tour for eight adults. The existing listed private rate produced a two-boat estimate, and an invalid party size returned HTTP 400. Production smoke tests used anonymous read-only requests. Real submission and WhatsApp flow were exercised with synthetic enquiries in a disposable database.
- The private editor queue holds 40 core drafts plus the single consolidated ten-entry accommodation guide. The private catalogue holds 20 activity candidates. The Google Activities export is empty. Existing published rates remain in the catalogue and calculator. The new direct-answer placements show an exact price only when the underlying rate has an approval record.
- Fifteen browser checks passed at desktop and mobile widths, including the mobile layout without JavaScript and keyboard activation of its menu. The throttled mobile homepage sample recorded LCP of 2.976 s and CLS of 0. Field Core Web Vitals remain unavailable.
- The public static mapping supplies the mobile WebP bytes and the browser decodes them. The PythonAnywhere static response for that image has no Content-Type header. The other sampled script and font types were correct.

[Live crawl](production-inventory.csv) · [Audit summary](production-health.json) · [Server deployment evidence](production-deployment-state.json) · [Public smoke checks](production-smoke-checks.json) · [Browser checks](production-browser/checks.json) · [Mobile screenshot](production-browser/mobile.png)

## Remaining gates

The bare hostname still points to a different server and fails TLS certificate verification. The www hostname is live, and HTTP www redirects to HTTPS with the original path and query. The apex requires access to the DNS provider and a valid certificate at the server responsible for its redirect. [PythonAnywhere HTTPS guidance](https://help.pythonanywhere.com/pages/ForcingHTTPS)

Dated rates, actual pickup and operating arrangements, named editorial review, and media rights are still required before publishing the private records. Ranking, Search Console indexing, business listing eligibility, AI mentions and real-user performance are still unverified. [Owner approval register](OWNER_APPROVALS.md) · [Measurement plan](MEASUREMENT_AND_LOCAL_AUTHORITY.md)

## Rollback

Previous application revision `7c416e53039abd9d527d8f289536c44b37bca879`. Revert the application checkout and reload through PythonAnywhere if a confirmed production regression requires rollback. Keep the private signing key and debug configuration. The new tables and fields can stay in place during code rollback. Restore the SQLite backup only after checking and reconciling any records written after the backup. No uploaded media was changed by this release. [Schema rollback rehearsal](rollback-rehearsal.json)
