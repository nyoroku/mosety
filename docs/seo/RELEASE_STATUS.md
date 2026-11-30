# Mosety SEO growth release status · 30 November 2026

The application release went live on 30 November 2026 after verification against a disposable copy of the production database. See [production release evidence](PRODUCTION_RELEASE.md). The approved keyword map assigns general boat rides to the homepage, prices to /prices/, bookings to the relevant tour and planning questions to the relevant guides. The business evidence listed in OWNER_APPROVALS.md is still required for the private drafts.

## Phase acceptance

| Phase | Verified in this release | Remaining gate |
|---|---|---|
| 0 · Discovery | Read PRD v1.1 and the repository. Baseline passed 57 tests. Crawled 399 public URLs and 1,381 local URLs, including held destination pages and configured aliases. Recorded 13 Nova pages and a supplemental route register. Both transient public fetch errors returned 200 on retry. | Equivalent 90-day GSC, backlinks, conversion and real-user performance data unavailable. |
| 1 · Technical SEO | Seven advertised sitemap groups serve 328 unique canonical URLs. All 328 returned 200, had nonempty metadata and parsed JSON-LD. Verified anonymous HTML, noindex behaviour, direct application-level hostname handling and HTMX cache isolation. | Apex TLS, production edge redirect and crawler verification still require hosting/DNS access. Unreferenced legacy assets require separate production inventory before removal. |
| 2 · Search architecture | Keyword ownership approved. Home, prices, tour, planning, directions and hotel paths connected. Staging crawl found zero broken links or unreachable sitemap pages; maximum link depth fell from 20 to four. Existing paths kept. | Search Console comparison before consolidating overlapping live articles or legacy pricing pages. |
| 3 · Commercial conversion | Rift Gold design and existing tours retained. Added dynamic ride answers, dated rate selection, a no-JS calculator, separate fees, hotel enquiry and clearer confirmation language. Eight-person mobile enquiries saved with and without HTMX, kept attribution and offered WhatsApp continuation. | Dated rates, booking policy and factual sign-off before publishing the draft content. |
| 4 · AEO, GEO and entity | Twenty decision-oriented answers rendered as HTML with matching FAQ schema, plus shared identity, canonical references and editor-controlled sources/reviews. Evaluation sheet includes 32 queries per platform. | Confirm NAP, location and policy evidence. External platform mention and factual-accuracy runs remain unmeasured. |
| 5 · Articles and travel guides | Inventoried 261 articles and guides. Prepared 40 original, URL-mapped manuscripts and a consolidated hotel guide with ten property or area entries. Private queue created and tested for idempotence and draft visibility. | Named review, genuine firsthand observations where claimed, photography rights, and sign-off on five proposed journal paths. Existing library overlaps require individual review. |
| 6 · Activities | Staged 20 candidate briefs and linked seven existing matches. Admin preview, approval stages, gallery, filtered CSV/JSON, copy buttons and UTM links work. A synthetic record passed export and was excluded after its price changed. | Zero actual records currently pass readiness. Confirm product operations, rates, supply and rights, and fold near-identical candidates into options where appropriate. |
| 7 · Local authority | Staged directions, hotel logistics enquiry and review permission controls. Documented GBP verification and independent distribution process. | Check the pin/arrivals in person, verify listings and obtain reviews/permission from actual guests and partners. |
| 8 · Release and observability | Staff audit runs, saved snapshots, sitemap/link/readiness/overlap commands, privacy-aware event definitions, browser and rollback evidence. All 76 tests passed with Django 6.0.1 and 5.2.17. | Production release and initial checks are recorded in PRODUCTION_RELEASE.md. The 30/60/90-day reporting remains open. |

## Evidence and changed components

- [Baseline audit](BASELINE_AUDIT.md), [Nova benchmarks](NOVA_BENCHMARK.md), [public URL crawl](URL_INVENTORY.csv), [route patterns](ROUTE_REGISTER.csv), [supplemental routes](supplemental-routes.csv), [crawler policy](crawler-policy.json), and [brand evidence](brand-scan.json).
- [Keyword mapping](KEYWORD_MAPPING.csv), [article comparison](ARTICLE_INVENTORY.csv), [editorial policy](EDITORIAL_POLICY.md), and [ten hotel-area entries](HOTEL_AREA_GUIDES.md). Manuscripts are in editorial/A01.md through editorial/A40.md.
- [Twenty activity records](activities.json), [owner export guide](GOOGLE_ACTIVITIES.md), [local and analytics measurement](MEASUREMENT_AND_LOCAL_AUTHORITY.md), and [the AEO query set](AEO_EVALUATION.csv).
- [Automated verification](verification.json), [staged inventory](staging-inventory.csv), [viewport and keyboard checks](browser-checks.json), [booking browser evidence](booking-browser-checks.json), [mobile screenshot](staging-mobile.png), and [rollback rehearsal](rollback-rehearsal.json).

Technical changes live in boats/settings.py and urls.py, seo/http.py, seo/middleware.py, seo/site_maps.py, seo/sitemaps.py, seo/utils.py and resources/views.py. The main journey uses the existing pages, tours, bookings and accommodation apps, with changes to shared pricing, templates, booking forms and availability messages. Content approval uses content/editorial.py and the existing journal model and admin. Activities live under tours/listings.py and listing_admin.py. Staff audit snapshots use seo/health.py. The release adds 11 migrations across accommodation, bookings, content, core, seo and tours. Full filenames and measured statuses are in rollback-rehearsal.json. No business rows were changed by the schema rehearsal.

## Reproduce on an isolated database

Set MOSETY_DATABASE_PATH to a private backup file. Use the site’s normal environment and preserve its media permissions.

```text
python manage.py migrate --noinput
python manage.py stage_editorial --apply
python manage.py stage_activity_candidates --apply
python manage.py test --verbosity 1
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py validate_sitemaps
python scripts/inventory_growth.py docs/seo/staging-inventory.csv
python manage.py check_internal_links docs/seo/staging-inventory.csv
python manage.py seo_audit docs/seo/staging-inventory.csv --strict
python manage.py check_tour_readiness
python manage.py export_google_activities --format json
python scripts/verify_growth_rollback.py
```

The staging commands are idempotent and skip existing editor changes. The SQLite rehearsal migrated a disposable online backup forwards and backwards. The same original columns and values were verified across 26 business tables and SQLite returned integrity_check=ok. Keep the pre-existing local db.sqlite3 change out of the release. The browser checks used 390 px and 1440 px with JavaScript on and 390 px with JavaScript off. The throttled mobile homepage sample measured LCP at 1.608 s and CLS at 0.00036. Real-user p75 metrics, including INP, require field data.

## Production gate and rollback

Confirm the release SHA, actual WSGI settings, private Django secret, DEBUG=False and host allowlist. Confirm whether the proxy overwrites X-Forwarded-Proto before enabling MOSETY_TRUST_HTTPS_PROXY. Compare results for www HTTPS, HTTP www, apex HTTPS and a path with attribution across the redirect. The current public apex returns a TLS error, while HTTP www returns 302 to HTTPS. An upstream redirect policy and valid certificate are required for a single permanent redirect.

On approval, take the online SQLite and media backup and verify it before migrating. Run the checks using production’s runtime, collect static assets, reload, and repeat anonymous route, booking, crawler and sitemap checks. Use the verified SHA or previous checkout for code rollback. Review new content, activity and enquiry rows before considering a migration reversal. Restoring a database copy requires reconciling enquiries received since its timestamp.

If the site fails smoke tests after release, stop publication of new content and roll back the application first. Additive fields can remain in place while reconciling any data saved after launch. Keep the DNS, analytics and sitemap submissions under the same release log. The approved production release and verification are recorded in PRODUCTION_RELEASE.md.
