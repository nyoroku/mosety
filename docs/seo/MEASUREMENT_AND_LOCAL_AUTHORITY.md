# Measurement and local verification

The keyword ownership map was approved on 30 November 2026. No operator documents, dated rate sheets, permissions or photo releases accompanied that approval.

## Search Console, Bing and real-user vitals

In each authorised Search Console domain property, export Search results for the most recent 90 complete days using the same dates and search type. Save queries and pages together, then segment by country, device and branded versus non-branded searches. Compare impressions, clicks, CTR and position by the agreed cluster. Inspect overlapping query–page pairs over time before changing either URL. In Indexing → Pages, record exclusions and counts; inspect /, /prices/, one tour, one article and one deliberately held page. Compare user-declared and Google-selected canonical. In Sitemaps check the last successful read; in Links export referring domains and linked pages. Record crawl stats and mobile CWV URL groups. Repeat at 30, 60 and 90 days against equivalent periods, noting seasonal changes. Nova comparisons need its owner's independently authorised exports. No such data was supplied.

Verify the domain in Bing Webmaster Tools if the owner has an account, then inspect the same URLs. Confirm Googlebot and Bingbot can fetch the deployed HTML, CSS and hero. Use Google’s Rich Results Test for eligible page types. The staff audit validates syntax and crawl consistency; search features have separate requirements. Field targets at mobile p75 are LCP ≤2.5s, INP ≤200ms and CLS ≤0.1. Use CrUX/Search Console where sample sizes permit. Browser evidence is a local diagnostic. [Google AI features](https://developers.google.com/search/docs/appearance/ai-features) · [Web Vitals](https://web.dev/articles/vitals)

## Event definitions

| Event | Trigger and counting unit |
|---|---|
| tour_view | One load of a public tour detail in a measurement-enabled browser |
| tour_gallery_view | An explicit thumbnail or navigation-button interaction |
| price_calculator_used | Successful calculator response swapped into the page |
| booking_started | Booking form displayed on its own URL |
| booking_submitted | Receipt following a saved lead; one per reference per browser tab session |
| whatsapp_clicked, phone_clicked | Explicit click on that link type; count repeated intentional clicks separately |
| directions_clicked | Click to a supported Google Maps destination |
| hotel_pickup_requested | Click on the marked accommodation enquiry action. A click records interest; confirm actual requests from the lead. |
| google_activity_visit | Landing view with source google and medium activities |
| booking_confirmed | First time a BookingLead is saved as CONFIRMED. Use first_confirmed_at for staff reporting; this is an offline event. |

Browser events send only the event name. Booking references are used locally for deduplication. Suppress automatic enhanced measurement of outbound links/forms in GA4 before enabling it: WhatsApp and confirmation links may carry guest text. Set up consent settings for the owner's policy and verify DebugView/network payloads with synthetic data. Keep contact details, messages, full queries and exact dates out of reports. Compare first-party lead counts, activity UTM bookings and confirmed bookings by period. Estimated quotes are not collected revenue. No GA4 credential or offline Measurement Protocol secret was configured.

## Local authority and directions

Compare the owner’s GBP business name, primary category, other categories, phone, address or service area, hours, web URL, booking URL, map pin, service descriptions and photos with core.SiteSettings and current operations. Verify the pin in person at the actual boarding point and test the route from Naivasha town. Record who checked it and when. Check current gates, parking, accessibility, vehicle access, early boarding and late return with the actual provider. The live GBP fields and owner permissions could not be verified here. Nova publishes a map, directions and booking contacts on its website and links its hotel departure and service pages. Its relationship terms, listing permissions and off-site conversion data are unverified. [Nova’s contact page](https://www.novaboatridesnaivasha.co.ke/contact/) · [Nova’s hotel logistics page](https://www.novaboatridesnaivasha.co.ke/hotel-boat-rides/)

Invite all actual guests to leave honest feedback using the verified GBP link, without incentives or filtering by rating. Obtain attribution and permission before republishing text or photos. Document appropriate independent local tourism directories and genuine accommodation contacts; obtain permission before any outreach. Market distance, prominence and review history require evidence beyond an on-page comparison. [Google local ranking](https://support.google.com/business/answer/7091)

## AI answer sampling

AEO_EVALUATION.csv contains 32 questions for each of four surfaces. Blank results are unmeasured. An editor should run the same prompts in fresh sessions with fixed language, country and date, preserve the answer and cited page, and record which operator appears and whether key claims match the operator or official sanctuary sources. Use “not shown” only after running a query. Correct a wrong answer on its factual source page and repeat the sample on the next review date.
