# Editorial publication and price comparison

The owner approved publishing the manuscripts and keeping Mosety’s existing rates on 30 November 2026. The owner also asked for Nova comparisons and estimates where rates are missing.

## What is published

- The 40 original editorial assets and one accommodation guide are shown on 39 established or approved pages. The standalone journal adds three topics with distinct intent. The public-transport notes join the existing Nairobi travel guide, and corporate activity planning joins the existing group ride page.
- Seven existing tour pages receive revised visitor descriptions and rate options. Amounts, visitor eligibility, duration, price basis and booking routes are unchanged. The booking system uses the existing rate rows.
- Thirteen activities and custom outings are explained on the prices page. The existing two-hour wildlife ride, return island transfer, specialist charter and sunset charter are reused as options. The other entries show a comparable boat-only estimate where possible. Fishing requires a separate quote and confirmation of permitted access.
- The ten accommodation entries appear in a single logistics guide. A hotel reference describes where guests are staying and how to confirm their meeting point. It does not communicate a Mosety partnership or a confirmed pickup.
- Google Activities drafts remain private. Each new service still needs proof of operation, a Mosety quote, eligible destination and listing photos. Estimated lines are never used as booking prices or exported offers.

## Rate comparisons

Nova’s public price table was checked 30 November 2026. Compare each operator’s included duration, number of passengers and visitor category before comparing cost. The prices in the Mosety column come from the approved live rate card. Nova lists on-request rates for the hotel positioning reviewed. [Nova’s official rate card](https://www.novaboatridesnaivasha.co.ke/prices/)

| Comparable ride | Mosety | Nova |
|---|---|---|
| Introductory private boat, 60 minutes | KES 3,500 per boat | KES 4,500 per boat |
| Shared seat | KES 1,200 per eligible Kenyan resident | KES 1,500 per person, all visitors |
| Wildlife ride, 120 minutes | KES 6,000 per boat | KES 7,500 per boat |
| Private Crescent Island crossing | KES 5,000 per boat, with specified waiting time | KES 6,500 per boat on the 150-minute option |
| Sunset cruise, 90 minutes | KES 6,000 per boat | KES 7,000 per boat |
| Specialist birding or photography | KES 7,000 per boat for 120 minutes | KES 12,000 per boat for 180 minutes |
| Group booking | KES 1,000 per person, minimum 8 | KES 1,200 per person, minimum 10 |

Crescent Island Game Sanctuary publishes its own fees and collects admission separately. Its 2026 tariff is time-limited. Visitors should check the official source for their date. [Sanctuary entry fees](https://www.crescentisland.co/entry-fees)

## Release and rollback

Run `python manage.py publish_growth` to check the current approved snapshot without applying changes. The publication command checks the staged manuscripts and all 11 current rate rows before writing anything. The `--apply` operation updates the articles, public guide sections, stored approval records and existing tour copy as a transaction. Reruns leave published edits intact. The migration adds one field and a publication state to the private editorial model.

Keep the pre-publication SQLite backup. To roll back a bad editorial change, use that backup to compare and recover the affected article or tour fields. Reconcile bookings written afterwards before restoring an entire database. Confirm the online sitemap, pages, pricing and enquiry paths after reload.
