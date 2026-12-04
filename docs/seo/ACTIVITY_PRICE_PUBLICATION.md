# Mosety activity planning prices

Mosety authorized website publication of the thirteen expansion briefs with estimates on 4 December 2026. The public collection uses `/activities/` and the existing Rift Gold page components. Six overlapping briefs link back to the relevant tour. Three can use an existing published rate and the other ten request a quote through the normal enquiry form. Planning amounts stay separate from verified tour prices, numeric booking totals and Google Activities export. Staff can open the website entry and private brief from Django admin.

## Benchmark basis

Nova listed KES 4,500 for one hour, KES 7,500 for a two-hour private safari, KES 6,500 for a Crescent Island private boat, KES 7,000 for a 90-minute sunset boat, KES 12,000 for three-hour photography and KES 1,200 per person for groups of at least ten. The published Nova boat prices leave applicable attraction fees separate. [Nova rate card](https://www.novaboatridesnaivasha.co.ke/prices/)

Mosety’s verified rate card supplies the M09, M10 and M13 options and the boat-only base for M17. It also gives a KES 3,500 one-hour wildlife charter and a KES 1,000 group price per person for at least eight guests. Tranquility’s published comparison lists KES 5,000 for a two-hour private safari and KES 8,000 for a four-hour fishing boat. Vela gives a broad concept range and asks for dated quotes. Salambo directs readers to confirm prices and availability directly. The comparable copies vary by capacity, guide, duration, compulsory fees and departure. [Mosety rate card](https://www.mosetyboatridesnaivasha.co.ke/prices/) · [Tranquility rate card](https://www.tranquilitynaivasha.co.ke/pricing/) · [Vela FAQs](https://www.velaboatridesnaivasha.co.ke/faqs/) · [Salambo practical information](https://www.salamboboatridesnaivasha.co.ke/practical-information/)

| Brief | KES | Basis | Comparison or assumption |
| --- | ---: | --- | --- |
| M08 Sunrise wildlife cruise | 5,000 | Private boat | Between Mosety’s one- and two-hour rates for a 90-minute outing. Confirm the earliest safe launch. |
| M09 Extended wildlife safari | 6,000 | Private boat | Mosety’s current two-hour option. |
| M10 Crescent Island scenic transfer | 5,000 | Private boat | Mosety’s existing return option. Sanctuary admission and walking guide are separate. |
| M11 Hell’s Gate cycling and boat safari | 3,200 | Person | Shared boat among four guests, bicycle hire and cycling guidance. Park entry, official cycling charges, ground transport and meals are separate. |
| M12 Half-day lake safari and Crescent Island | 9,500 | Private boat | Longer boat service with island admission and guide costs separate. |
| M13 Wetland birding tour | 7,000 | Private boat | Mosety’s current dedicated two-hour birding option. |
| M14 Three-hour photography charter | 10,000 | Private boat | Budget between Mosety’s two-hour specialist charter and Nova’s three-hour charter. |
| M15 Freshwater fishing | 8,500 | Private boat | Boat and guide allowance benchmarked against the published KES 8,000 fishing boat. Permits, tackle and actual operating permission require confirmation. |
| M16 Freshwater ecology tour | 5,500 | Private boat | Ninety-minute local private-boat base with an allowance for interpretation. |
| M17 Couples’ cruise | 6,000 | Private boat for two | Mosety’s published sunset-boat base. Decorations, drinks and photography are separate. |
| M18 Private celebration cruise | 8,000 | Private boat | Mosety’s two-hour private-charter base. Setup, food and equipment are separate. |
| M19 Student wildlife safari | 1,100 | Student | Estimate for at least ten students, based on the group-boat rate and proposed teaching format. Confirm adults, supervision and transport separately. |
| M20 Hotel pickup wildlife safari | 7,500 | Group | Standard private wildlife boat plus a return vehicle allowance from a nearby South Lake Road hotel. Confirm exact pickup and vehicle size. |

Park entry and cycling charges depend on visitor category. The bike-based estimate separates those costs to avoid suggesting one all-inclusive price. The final quote must confirm permits, equipment, parking, safety, vehicle arrangements and the price payable for each service. [Kenya Wildlife Service](https://kws.go.ke/park/hells-gate-national-park/)

## Production verification

The release was deployed on 4 December 2026. All 89 tests passed locally and on PythonAnywhere. No migration was needed. The published collection shows 13 activities and provides a canonical URL in the XML sitemap. The seven established tours, their booking pages and the 11 existing price rows passed the server checks. All 13 public enquiry links returned HTTP 200. Keyboard and layout checks passed on desktop and mobile, including mobile with JavaScript turned off. [Published catalogue](https://www.mosetyboatridesnaivasha.co.ke/activities/) · [Application commit](https://github.com/nyoroku/mosety/commit/56b8197b091f8f03a3bb2a7a4bbb3f21565b9712) · [Production evidence](activity-public-estimates-production.json)
