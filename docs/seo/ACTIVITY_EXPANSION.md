# Mosety activity expansion

The supplementary PRD owns M08 through M20. The parent PRD still governs SEO, admin export and the original seven products. The implementation extends the existing Django catalogue, price tiers, gallery and enquiry flow. It keeps the Rift Gold components and existing public tour URLs.

## Inventory and benchmark

Baseline on 4 December 2026 was seven active tours, eleven existing rate rows and 79 passing tests. The earlier publication release had 20 private listing records, seven linked to established products. The implementation recognises **20 in-scope records**: the seven original products and 13 expansion briefs. Twelve briefs reuse the matching legacy listing IDs. M13 gets `mosety-m13` because the parent birding listing `mosety-t10` already represents one of the original seven. The separate Nairobi-origin `mosety-t20` record retains its ID and history outside this batch. The standalone count stays at seven until actual operations are approved. [Record and overlap map](ACTIVITY_EXPANSION_MAPPING.csv) · [Baseline publication evidence](publication-live-checks.json)

GetYourGuide put duration and pickup alongside the experience summary, distinguished optional activities and fees inside its itinerary, and separated highlights from the full description. Viator gave meeting and pickup separate sections alongside timings, restrictions, inclusions and cancellation. Mosety keeps those decisions easy to find using its existing gallery and rate cards, shows approved totals as the minimum payable, and requests a date instead of implying live inventory. [GetYourGuide example](https://www.getyourguide.com/nairobi-l267/day-trip-hell-s-gate-bike-ride-lake-naivasha-boat-ride-t464743/) · [Viator example](https://www.viator.com/tours/Nairobi/Day-tour-to-Hells-Gate-Lake-Naivasha-and-Crescent-Island-Walk/d5280-67431P73)

## Stage and review

1. Take a SQLite online backup and verify `PRAGMA integrity_check`. Run migrations on a copy with `MOSETY_DATABASE_PATH` pointing at that copy. Run normal checks before any release.
2. Run `python manage.py stage_activity_expansion` for a read-only plan. Run with `--apply` to stage the internal briefs. Reapplying preserves existing owner edits and IDs. Current permissions, tariffs, access and provider details require their own approvals.
3. Open **Tours → Activity listings** in Django admin. Filter on the candidate key and open **Private activity brief** for the original copy, ordered itinerary, inclusions, exclusions, draft rate, FAQs, search metadata and gallery brief. All amounts in this preview are internal proposals except where an existing price tier has been reconciled against a dated source. M09, M10 and M13 reuse their parent tours. M08, M14 and M17 also have overlap to resolve before a standalone page.
4. For a genuinely different activity, record the approved scope and create an inactive tour through **Prepare an inactive tour**. Confirm location, actual timings, fleet and vehicle limits, guest restrictions, accessibility, cancellation, itinerary and the mandatory fees before setting it live. Link real photos in the tour gallery with rights, alt text, captions and an approved cover. The seed adds gallery briefs and publishes zero photos or rates.
5. When an existing option is a better fit, leave the candidate attached as a variant and use the parent tour’s option link. For priced offers, rate selection pins the exact option through the existing enquiry form. The server checks date, eligible visitor type, time, pickup, child ages, extras and capacity where configured. It records the calculated base, separately charged compulsory fees, optional extras and total with the option and attribution. A duplicate request key reuses the same enquiry. The enquiry receipt is not a payment or confirmation.

## Google Activities copy and export

After the dated operating, public route, photo and price checks are recorded, eligible standalone records expose individual copy fields for name, short description, detailed copy, approved minimum payable, price basis, visitor category, image URLs and both plain and UTM-tracked booking URLs. The copy fields use the existing clipboard control. New candidate tracking uses `utm_source=google&utm_medium=activities&utm_campaign=mosety&utm_content=<published-tour-slug>`. Original listing attribution stays compatible. Canonical URLs omit attribution. Use the admin CSV/JSON actions or `python manage.py export_google_activities --format csv` and `--format json`. The private brief has no exportable URL. Variants, absent rights, unconfirmed compulsory costs, expired rates, quote-only products and missing approval stay out of ready-only downloads.

Google’s partner documentation recommends short matching titles, gives a 150-character limit, and calls for clear prices that match the landing page. Its operator guidance points to connectivity partners. This repository does not establish Mosety’s account eligibility or expose an official partner feed. Submission and publication remain owner-confirmed states. [Eligibility](https://developers.google.com/actions-center/verticals/things-to-do/overview) · [Title guidelines](https://developers.google.com/actions-center/verticals/things-to-do/guides/partner-integration/title-guidelines) · [Landing page guidelines](https://developers.google.com/actions-center/verticals/things-to-do/guides/partner-integration/landing-page-guidelines)

## Migrations and rollback

`tours/0005` adds candidate identifiers, scope, draft profiles, variant and selected-rate links, structured tour details, option restrictions and charges, and a unique optional gallery cover. Existing amounts, statuses, links and bookings are preserved. `bookings/0008` adds nullable option and idempotency references, a historical quote snapshot and enquiry details. New pricing uses Decimal. Ordered itinerary arrays have no missing step positions. Django validates the JSON and constraints where edited. No dependency installation is required.

For rollback, archive the new draft edits and quote snapshots, restore the previous code and leave the additive fields until archived. On a disposable copy, reverse bookings to `0007` before reversing tours to `0004`. Preserve enquiries written after the production backup when planning any data recovery.

## Acceptance evidence

| Check | Verified result |
| --- | --- |
| Catalogue staging | Seven established tours and 13 private expansion briefs. Reapplying the seed did not add duplicate rows. Three briefs matched existing published rate options. [Candidate briefs](activities-expansion.json) · [Migration rehearsal](activity-expansion-rehearsal.json) |
| Existing site and database | The seven tour and enquiry routes returned HTTP 200. The original 11 rates, existing bookings and 331 sitemap URLs matched the pre-expansion copy. Reverse migrations preserved the original data and passed SQLite integrity checks. [Migration rehearsal](activity-expansion-rehearsal.json) |
| Bookings and export | All 87 tests passed on Django 5.2.17 and 6.0.1. Fixtures cover enquiry pricing, restrictions, idempotency, and an approved listing’s copy and export fields. [Test results](activity-expansion-tests.json) |
| Rift Gold gallery | Desktop and mobile checks passed for the cover, alt text and keyboard or native link navigation, including mobile with JavaScript turned off. [Browser results](activity-expansion-browser.json) |
| Publication readiness | Zero records qualified for the ready-only download in the rehearsal. The review report records the remaining operational, pricing and media approvals. [Readiness report](activity-expansion-readiness.json) · [CSV](activity-expansion-ready.csv) · [JSON](activity-expansion-ready.json) |

## Production release

The activity expansion was deployed on 4 December 2026 to the Mosety PythonAnywhere application. All 87 tests passed on the server before migration. The deployment created and checked a SQLite backup, applied `tours/0005` and `bookings/0008`, staged the 13 drafts and reloaded the app. The server recorded 20 in-scope catalogue records, three links to existing rate options, seven public tours, 11 original rates and 331 sitemap URLs. Google Activities export remains empty pending the product and media reviews above. [Application commit](https://github.com/nyoroku/mosety/commit/e8510b3bfc907c642ab4a0ac613c30f9c4adb531) · [Production verification](activity-expansion-production.json)

The owner subsequently approved showing all 13 briefs and planning prices alongside the seven existing tours on the main website catalogue. Their Google Activities readiness is managed separately. [Public catalogue](https://www.mosetyboatridesnaivasha.co.ke/boat-rides/) · [Price and enquiry publication](ACTIVITY_PRICE_PUBLICATION.md)
