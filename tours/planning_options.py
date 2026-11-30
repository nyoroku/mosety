"""Comparisons use live Mosety rates, with separate enquiries for proposed extras."""

PLANNING_OPTIONS = (
    (
        "mosety-t02",
        "Extended wildlife safari",
        "hippo-bird-safari",
        "Extended Private Boat (2 Hours)",
        "rate",
        "The two-hour option is available to request on the wildlife safari page.",
    ),
    (
        "mosety-t03",
        "Early-morning wildlife ride",
        "hippo-bird-safari",
        "Standard Private Boat (1 Hour)",
        "estimate",
        "Standard one-hour boat only. Confirm the earliest safe departure.",
    ),
    (
        "mosety-t07",
        "Crescent Island return crossing",
        "crescent-island",
        "Shared Return Boat Transfer",
        "rate",
        "Shared return seat. A private return charter is also listed. Sanctuary admission is paid separately.",
    ),
    (
        "mosety-t08",
        "Lake ride and Hell’s Gate",
        "hippo-bird-safari",
        "Standard Private Boat (1 Hour)",
        "estimate",
        "Lake leg only. Arrange road transport, park admission and any rental separately.",
    ),
    (
        "mosety-t09",
        "Longer lake circuit and Crescent Island",
        "crescent-island",
        "Boat Charter (Transfer + 2hr Waiting)",
        "estimate",
        "Current private transfer only. Ask for a quote for extra time on the water and pay sanctuary admission separately.",
    ),
    (
        "mosety-t11",
        "Wildlife photography ride",
        "photography-birding",
        "Dedicated Birding Charter (2 Hours)",
        "rate",
        "The two-hour specialist charter is the existing option. Agree equipment and scope before booking.",
    ),
    (
        "mosety-t12",
        "Guided fishing",
        "",
        "",
        "enquiry",
        "Confirm permitted access, equipment and skipper availability. Request a fishing-specific quote.",
    ),
    (
        "mosety-t13",
        "Lake ecology outing",
        "hippo-bird-safari",
        "Standard Private Boat (1 Hour)",
        "estimate",
        "Standard boat only. Discuss interpretation needs and specialist guide availability separately.",
    ),
    (
        "mosety-t15",
        "Couples’ private cruise",
        "sunset-cruise",
        "Private Sunset Charter (1.5 Hours)",
        "rate",
        "Existing sunset charter. Ask separately about any extras.",
    ),
    (
        "mosety-t16",
        "Birthday outing",
        "private-boat",
        "Private Charter (1 Hour)",
        "estimate",
        "One-hour boat only. Request permission for celebration extras and budget separately for the shore venue.",
    ),
    (
        "mosety-t18",
        "School trip",
        "groups-corporate",
        "Group Rate (Per Person, Min 8 Guests)",
        "estimate",
        "Group boat rate for an eligible party serving as a budget reference. School requirements, transport and admission need separate confirmation.",
    ),
    (
        "mosety-t19",
        "Boat ride from a hotel",
        "hippo-bird-safari",
        "Standard Private Boat (1 Hour)",
        "estimate",
        "Boat departing from the regular meeting point. Hotel pickup, transfer and jetty access require confirmation.",
    ),
    (
        "mosety-t20",
        "Naivasha day trip from Nairobi",
        "hippo-bird-safari",
        "Standard Private Boat (1 Hour)",
        "estimate",
        "Lake leg only. A driver and the return road journey require a separate quote.",
    ),
)


def planned_prices(tours):
    by_slug = {tour.slug: tour for tour in tours}
    rows = []
    for activity_id, title, slug, label, kind, terms in PLANNING_OPTIONS:
        tour = by_slug.get(slug)
        rate = (
            next((tier for tier in tour.public_rate_options if tier.label == label), None)
            if tour
            else None
        )
        rows.append(
            {
                "id": activity_id,
                "title": title,
                "kind": kind,
                "terms": terms,
                "tour": tour,
                "rate": rate,
            }
        )
    return rows
