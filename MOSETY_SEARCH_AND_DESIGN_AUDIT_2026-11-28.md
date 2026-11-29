# Mosety search visibility and design audit

Audit date: 28 November 2026, Africa/Nairobi. This document records the audit and local implementation. The release was subsequently deployed; see the [deployment verification](MOSETY_DEPLOYMENT_REPORT.md) for current production status.

Mosety's most urgent problems are the quantity of repetitive generated pages, broken contextual links, duplicate sitemap entries and inconsistent technical controls. A design refresh helps visitors choose a ride, but the evidence does not establish the cause of any particular Google ranking. Search Console performance, indexing reports, manual actions, Business Profile statistics and backlink data were not available.

## Evidence and scope

The audit inspected 16 public URLs across Mosety, Nova, Vela, Salambo, Paradise and Tranquility, the local database and application routes. The final local crawl checked 399 URLs, including all 328 sitemap URLs, linked pagination and other public destinations. It found no HTTP errors or sitemap pages without an HTML inlink within that crawl. This is an application-level crawl, not a production crawl or proof of Google indexing.

Evidence is saved in [public comparison](audit-evidence/public-sites.json), [before inventory](audit-evidence/local-before.json), [after inventory](audit-evidence/local-after.json), [internal-link crawl](audit-evidence/internal-link-crawl.json) and [browser checks](audit-evidence/browser-checks.json). Public response timings are single requests, not Core Web Vitals measurements. Broad web searches returned no useful Mosety result; this does not prove that Google has indexed no Mosety pages.

Earlier September reports described the implementation as verified. Current database and live-page evidence shows unresolved problems, so those earlier reports should not be treated as a current release certificate.

## Technical SEO check

| Finding | Evidence | Priority and response |
|---|---|---|
| Bare-domain TLS failure | `https://mosetyboatridesnaivasha.co.ke/` failed certificate verification with a self-signed certificate error. The `www` host returned 200. | P0: hosting operator must install/repair valid TLS for the bare host before redirecting it to the canonical `www` host. |
| HTTP remains available | `http://www.mosetyboatridesnaivasha.co.ke/` returned 200 and stayed on HTTP. | P0: configure permanent HTTP-to-HTTPS redirection at the hosting layer, then verify every host/protocol variant. This is still outstanding. |
| Sitemap duplication | Live Mosety sitemap: 1,797 entries, 1,297 unique URLs. `/faq/` appears 501 times because 500 FAQ rows share a list URL already in the static sitemap. | Fixed locally: one occurrence per URL, configured public host, index exclusions respected. Final sitemap: 328 unique URLs. |
| Index settings ignored | Local pages with `allow_indexing=False`, and tours/articles with `noindex=True`, previously still emitted the base `index` directive. Tour/article sitemaps also ignored `noindex`. | Fixed locally in templates and sitemaps. |
| Canonical contamination | Legacy destination and FAQ views replaced the clean canonical with the incoming absolute URL, including tracking parameters or a preview host. | Fixed locally; pagination is preserved and tracking parameters removed. Tour/article canonical overrides are now used by their views. |
| Weak price-page search title | The live `/prices/` title was the generic brand/tagline, despite being the key commercial price page. | Fixed locally with a specific price-page title and description. |
| Legacy frontend frameworks | Destination and FAQ templates contained Tailwind/Bulma utility classes while the base loaded Mosety's custom CSS. | Replaced these templates with responsive layouts using the existing Mosety design system. |
| Measurement gaps | Local SiteSettings has no GA4 measurement ID or HTML GSC verification value. | Configure analytics and confirm ownership. GSC can already be verified through DNS or another method, so a blank HTML field is not proof of no GSC account. |

The XML sitemap and robots file are accessible on the live `www` site. The audit did not reproduce the earlier report's sitemap `X-Robots-Tag: noindex` issue.

## Programmatic SEO check

The original database has 1,000 active, indexable local landing pages. Of these, 741 contain fewer than 200 words. Word count is a screening signal, not a Google minimum or an automatic reason to exclude a page.

More significant is the generation pattern: eight families each have 121 town substitutions, for 968 pages. Five use `near-<town>` and three use `from-<town>`. Examples include Ahero, Diani, Lodwar and Watamu. Sample pages repeat the same sales argument without actual departure services, transport arrangements or distinct route information for those towns. Some promote pontoon availability without connecting to a verified matching tour.

Sample bodies also repeat unsupported claims about a 5.0 Google rating, being Kenya's highest-rated operator and 14+ years of service. These conflict with the earlier reports' claim that unsupported ratings had been removed. Existing code and generated content need separate verification.

Implemented: migrations `0014` and `0015` set `allow_indexing=False` for the eight confirmed template families and the `test-image-page` record. All URLs and content remain accessible; the pages return `noindex, follow`, disappear from the indexable directory and leave the sitemap. These migrations intentionally do not automatically restore indexing on rollback: republishing needs editorial review. There are 31 remaining indexable local pages, including 14 short pages that still need substantive review.

Next content work:

1. Review the 31 remaining local guides and the older blog/resources collection against the current seven experiences. Merge pages with the same intent only after checking traffic and links.
2. Keep one main commercial destination per intent. Support it with genuinely useful guides rather than many slight keyword variations.
3. Reintroduce a town or hotel page only when there is unique, verified operational information: actual pickup options, meeting point, restrictions, timing, route and contact process. Do not claim hotel partnerships or jetties without evidence.
4. Replace unsupported ratings, superlatives, wildlife guarantees, equipment claims and stale tariffs with attributable, current information.

The concern is consistent with Google's [scaled-content and doorway policies](https://developers.google.com/search/docs/essentials/spam-policies). No manual action or algorithmic penalty was confirmed.

## Internal linking check

Thirteen unique destinations in the configured automatic-link table returned 404 before the repair. They included obsolete blog slugs and `/seo/...` paths, although the local-page route is actually `/<slug>/`.

Migration `0013` repairs those link entries. Real destination slugs retain their destination URL; known commercial intents use the matching ride or guide. Obsolete URLs receive explicit redirects where a meaningful replacement is known. Unknown unavailable services are not invented to preserve an anchor. Family and price anchors now point to the family ride and price page respectively.

Local-page auto-linking now excludes its own URL. Related local pages are selected by meaningful shared subject words instead of the same arbitrary first six records. The journal now has server-side search, topic filtering and crawlable pagination, and links to the older articles, FAQ collection and destination directory.

Final crawl: 399 URLs, zero broken links, zero redirects in rendered links and zero sitemap pages without HTML inlinks. Common footer links account for many inlinks; this does not imply that every article has enough useful contextual links. Editorial links should connect the visitor's next decision, following [Google's link guidance](https://developers.google.com/search/docs/crawling-indexing/links-crawlable).

Recommended intent ownership:

| Search intent | Primary page | Supporting route |
|---|---|---|
| Lake Naivasha boat rides | `/boat-rides/` | Homepage and destination guide |
| Prices, per boat vs per person | `/prices/` | A concise cost guide that links back to rates |
| Hippo/bird boat safari | `/boat-rides/hippo-bird-safari/` | Wildlife and bird guides |
| Crescent Island transfer | `/boat-rides/crescent-island/` | `/crescent-island/` for planning and entry information |
| Sunset boat ride | `/boat-rides/sunset-cruise/` | Best-time guide |
| Private charter | `/boat-rides/private-boat/` | Group planning and booking |
| Family boat ride | `/boat-rides/family-boat-ride/` | Children and safety guides |
| Photography/birding | `/boat-rides/photography-birding/` | Field notes and equipment advice |
| Corporate/groups | `/boat-rides/groups-corporate/` | Capacity and quote information |

## AEO and GEO check

Mosety already has useful ingredients: server-rendered text, an identifiable local business, a planning hub, captain profiles and short visitor answers. The main weakness is factual consistency across different content systems, not the absence of an AI-specific file.

Implemented locally:

- The homepage FAQ schema and visible questions use the same database records. Tests check that marked-up answers are actually present in the FAQ.
- Tour detail pages now expose Service/Offer data, and the price page exposes an ItemList of the experiences, using database prices and explicit per-boat/per-person units.
- Structured-data serialization safely handles CMS text. Destination pages use Article data rather than combining unrelated Place and Article types.
- `llms.txt` uses current database ride prices with pricing units and links to canonical planning pages. Removed the separate hardcoded price and fee list that could drift from the website.
- Catalog prices ignore inactive or expired general price tiers. The estimator and booking lead use the same capacity calculation; an eight-person private party cannot receive a one-seven-seat-boat total.

Still required: verify the business address, map pin, hours, safety/equipment assertions, captain qualifications, payment methods and actual review-platform links with the operator. Confirm sanctuary tariffs from the sanctuary rather than treating a competitor or an old seed file as authoritative. The older 105-post collection and 500-record FAQ collection need factual and overlap review; they were not rewritten wholesale.

For Google AI features, ordinary eligibility and helpful, reliable content still matter. There is no special required AEO/GEO schema, and `llms.txt` does not improve Google rankings. See Google's [AI features guidance](https://developers.google.com/search/docs/appearance/ai-features) and [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide). No AI citation placement was measured or promised.

## Nova and other operator comparison

| Operator | Observed evidence | What Mosety should learn |
|---|---|---|
| [Nova](https://www.novaboatridesnaivasha.co.ke/) | Homepage 118,550 bytes, clear experience/hotel/stay/price/planning paths; sitemap 65 unique URLs. Its current price page has a specific search title and structured entity graph. | Organize around actual visitor decisions and accurate commercial pages. Fewer sitemap URLs are not themselves a ranking factor. Its ranking cause cannot be established from HTML. |
| [Vela](https://www.velaboatridesnaivasha.co.ke/) | Homepage 41,353 bytes; editorial headings, large images and a shorter progression from inspiration to experiences and planning. | Use strong photography, readable typography and less repetitive selling. Preserve Mosety's identity. |
| [Salambo](https://www.salamboboatridesnaivasha.co.ke/) | Homepage 33,070 bytes; clear experience, planning, knowledge and FAQ sections. | Give every section a distinct purpose and make the next action easy to find. |
| [Paradise](https://www.paradiseboatridesnaivasha.com/) | Homepage 46,775 bytes; price/resource and FAQ paths, LocalBusiness and FAQ structured data. | Keep rates and visitor answers discoverable, while verifying claims independently. |
| [Tranquility](https://www.tranquilitynaivasha.co.ke/) | Direct homepage request returned 503 during this audit; search results still exposed pricing and booking pages. | Current availability must be checked before treating its live experience as a benchmark. An indexed snippet can outlast an outage. |

Nova is the principal structural comparison requested by the owner. Vela and Salambo inform the design only. Competitor prices, reviews, partnerships, personnel and claims were not imported into Mosety.

## Design and functionality update

The new homepage uses Mosety's existing forest, sage, gold, papyrus and ivory tokens. It adds an editorial photographic hero, a functional date/ride/adult-count planner, database-backed experience cards, a Crescent Island feature, planning links, journal articles and accessible native FAQ disclosures. The header and footer use a consistent Mosety wordmark, and mobile navigation works without depending on Alpine.

The journal, destination directory, local detail and legacy FAQ layouts now use Mosety CSS. Tour booking selectors carry real dates and adult counts into the booking form. Hardcoded scarcity/rating badges were replaced with descriptive experience labels. The quote endpoint validates malformed group counts and allows a team quote when no applicable rate exists instead of inventing a price.

Final homepage HTML is about 40 KB, down approximately 76% from 171 KB. Journal list HTML is about 21 KB, down approximately 94% from 363 KB. These are HTML reductions, not measured loading-speed or ranking improvements.

Desktop and mobile screenshots were inspected. Browser checks found no horizontal overflow at 1440px or 390px, no broken homepage images after lazy-loading, and no JavaScript exceptions. The mobile menu, journal search and planner handoff passed; a sunset ride, 10 December 2026 and five adults arrived correctly in the booking form.

## Validation and rollout

57 Django tests passed, including new checks for unique public-host sitemaps, indexing controls, canonical overrides, contextual self-links, relevant related guides, pagination, planner inputs, JSON-LD safety, migration behavior and multi-boat pricing. Django system checks passed. A pre-existing model/migration mismatch in phone defaults was reconciled by a core schema-state migration; this does not replace existing contact values. The final migration-drift check reports no changes.

Deploy through the existing PythonAnywhere workflow, with a production database backup, then run `python manage.py migrate`, `python manage.py collectstatic --noinput` and reload the WSGI application. The modified local database reflects the applied migrations; use migrations against production rather than replacing production with the local SQLite file. No hosting credentials or authenticated deployment connection were available here.

Before requesting recrawling, repair apex TLS and enforce the HTTPS canonical redirect at the host. Then validate production booking forms, sitemap, assets, noindex responses and price calculations. Keep noindex pages crawlable so search engines can read the directive. The data migrations do not delete content and should not be reversed by automatically re-enabling all generated pages.

After rollout, submit the clean sitemap in Search Console and inspect the homepage, price page and core rides. Record a baseline for non-brand queries, indexed canonical pages, impressions, clicks and booking/WhatsApp conversions. Review at two and four weeks, allowing for crawl delays. Separately verify Google Business Profile details and earn genuine local mentions, hotel referrals and guest reviews. A redesign and sitemap repair do not guarantee recovery or a position above Nova.
