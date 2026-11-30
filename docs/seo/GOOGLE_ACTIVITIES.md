# Owner export centre

Open Django admin → Activity listings. Select an entry to see its proposed text, preparation notes, editorial state and copyable fields. The change form is the staff-only draft preview. Link it to the corresponding public tour only when it has a genuine matching experience. For an unconfirmed variant keep the draft separate from the public catalogue. No command creates a public tour automatically.

Check the actual public booking path, landing page, photo URLs, ownership and mobile layout. Record date, approval evidence, price basis, capacity, schedule, safety, required fees, access and cancellation terms. Resolve blockers. Progress through Awaiting approval, Content ready and Google ready. Publishing a tour in the existing catalogue and marking an external listing as published are separate owner actions. An exported row never changes submission state. Record an external reference before marking submission or publication.

From the list, select rows and use a ready-only CSV or JSON action. The admin records the last successful export date. The CLI alternatives are `manage.py check_tour_readiness` and `manage.py export_google_activities --format csv`. Review the rows again if rates or public copy change. Refresh eligibility in the account before submission. Google advises operators to explore connectivity partners. Direct integration requires eligibility and onboarding. This export is an owner worksheet, not an upload-ready Google partner feed. [Google Things to Do](https://developers.google.com/actions-center/verticals/things-to-do/overview)

| Fields | Meaning |
|---|---|
| activity_id, title, category | Permanent listing reference, reviewed display title and visitor activity type |
| short_description, full_description, itinerary, highlights | Standalone answer, copy, route sequence and distinguishing features |
| operator_name, location, coordinates | Site identity, tour departure and site reference pin; verify that this pin describes the actual departure |
| landing_page_url, booking_url, tracking_url | Canonical public tour, preselected enquiry, and the public tour with named Activities attribution |
| image_urls | Ordered approved gallery image addresses with recorded rights and alt text |
| price, currency, price_basis, mandatory_fees | Current qualifying KES tier, charter or seat unit, and separately disclosed charges |
| duration, capacity, availability | Minutes, maximum passengers per vessel, and human-approved availability terms |
| inclusions, exclusions, cancellation_policy, related_attractions | Scope of the quote, change terms and attraction identity |
| readiness_status, last_reviewed_at | Owner workflow state and factual review date |

Stable UTM source google, medium activities, campaign mosety_tours and content activity ID flow through the existing enquiry session. Keep the bare tour URL as canonical. CSV quotes all fields and neutralises leading spreadsheet formula characters. JSON retains the original values and ordered image arrays.
