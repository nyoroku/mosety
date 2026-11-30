# Release order and acceptance gates

1. Baseline. Read PRD v1.1, run existing tests, inspect public pages and collect the repository and public inventories.
2. Correct indexability, canonical markup, public/staff separation, pricing consistency and partial response behaviour. Check sitemap XML and anonymous HTML before any content release.
3. Review keyword ownership and previous article intent. Approve target URLs before consolidation. Retain all existing URLs during this release.
4. Stage commercial copy and direct answers in the existing Rift Gold templates. Confirm prices, fees, contacts, meeting point, policies, sources and media rights with the operator.
5. Review each article or hotel-area draft in context. Assign a real reviewer and approval date. Merge into the selected existing page or publish a distinct approved guide. Crawl after each batch.
6. Review candidate activities against real operational evidence. Approve logistics, safety, fees, supplier contracts, cancellation terms and gallery rights before changing listing status. The owner handles external submission.
7. Verify GBP and directions, collect genuine attributable reviews, reconcile third-party listings.
8. Test on a staging database copy, validate bookings and analytics, obtain explicit release approval, then release and monitor at 30/60/90 days.

Before release use SQLite online backup and preserve media. Keep backup outside the checkout, confirm integrity_check=ok on a restored copy, record the release SHA, apply migrations, collect static assets, run system checks, reload and recrawl. Roll back templates/code by restoring prior release. Export any newly edited workflow data before reversing additive migrations. Do not restore over new enquiries: pause writes and reconcile post-backup transactions with the owner first.
