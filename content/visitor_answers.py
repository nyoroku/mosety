"""Decision answers shared by the visible FAQ and its structured data."""


def planning_answers(site, tour):
    tier = tour.approved_starting_rate if tour else None
    price = (
        f"For {tour.name}, the listed starting rate is KES {tier.amount_kes:,.0f} "
        f"{tour.pricing_mode_display.lower()}. "
        if tier
        else ""
    )
    facts = bool(site.facts_reviewed_on and site.fact_evidence)
    return [
        (
            "How much does a Lake Naivasha boat ride cost?",
            price
            + "Use the prices page to estimate your party’s ride, then confirm the full quote for your date.",
            "/prices/",
        ),
        (
            "Is the charge per person or per boat?",
            "Read the unit beside the rate. A private charter charges for each boat required; a shared rate charges for each eligible seat.",
            "/prices/",
        ),
        (
            "How long is a ride?",
            (f"The listed duration for {tour.name} is {tour.duration_display}. " if tour else "")
            + "Compare the selected circuit with a return transfer and time spent walking ashore.",
            "/boat-rides/",
        ),
        (
            "How many people can travel together?",
            (
                f"{tour.name} lists a maximum of {tour.max_guests} passengers per boat. "
                if tour
                else ""
            )
            + "Give the operator the full party size, including children, for the actual allocation.",
            "/boat-rides/",
        ),
        (
            "Where do we meet?",
            "The address on record is "
            + site.address_text
            + ". Confirm the exact pin and host for your booking.",
            "/plan-your-visit/getting-here/",
        ),
        (
            "Is a ride suitable for my party?",
            site.safety_facts
            if facts and site.safety_facts
            else "Ask about suitable life jackets, boarding assistance, capacity and the skipper’s weather decision before accepting a ride.",
            "/safety/",
        ),
        (
            "Are there crocodiles in Lake Naivasha?",
            "The Ramsar wetland record documents hippos and waterbirds. It does not establish a current crocodile population or rule out individual sightings. Follow local wildlife guidance and stay aboard.",
            "https://rsis.ramsar.org/RISapp/files/RISrep/KE724RIS_2405_en.pdf",
        ),
        (
            "Will I see hippos?",
            "Hippos use the lake. An encounter depends on conditions and the animals’ movements. Let the skipper choose a safe observation position.",
            "/naivasha-guide/hippos/",
        ),
        (
            "When should I go?",
            "Choose a window that suits the party and the journey to the landing. Confirm the operating time and conditions for the day before setting off.",
            "/plan-your-visit/best-time-to-go/",
        ),
        (
            "How much are Crescent Island sanctuary entrance fees?",
            "The sanctuary publishes dated admission rates by visitor category and collects admission separately from the boat transfer. Check the rate and required ID for your visit.",
            "https://www.crescentisland.co/entry-fees",
        ),
        (
            "Can children participate?",
            "Give the operator each child’s age and equipment needs. Get confirmation of jacket sizes, supervision and safe boarding for the chosen boat.",
            "/plan-your-visit/children/",
        ),
        (
            "Can I book a private boat?",
            "Request a private charter for your party and agree the duration, passenger limit and boat rate before accepting.",
            "/boat-rides/private-boat/",
        ),
        (
            "What happens if it rains?",
            "Ask the skipper for the day’s departure decision. Confirm the options for delay, rescheduling or cancellation and the terms of separately booked transport.",
            "/safety/",
        ),
        (
            "Can I pay by M-Pesa?",
            site.payment_policy
            if facts and site.payment_policy
            else "Confirm accepted payment methods and the authorised recipient directly with Mosety before sending money. The sanctuary has separate payment instructions.",
            "/contact/",
        ),
        (
            "How do I travel from Nairobi?",
            "Plan the road journey to Naivasha and a second leg to the confirmed lakeside meeting point. Arrange the return connection before boarding.",
            "/plan-your-visit/getting-here/",
        ),
        (
            "Can a boat or driver collect me from my hotel?",
            "Send the property name and date. Road pickup and jetty boarding are different arrangements and each needs explicit confirmation.",
            "/accommodation/",
        ),
        (
            "Should I book in advance?",
            "Send your passenger count, date and preferred ride in advance, especially for groups or specialised equipment. Wait for the agreed price and departure details.",
            "/book/",
        ),
        (
            "What should I carry?",
            "Bring the confirmation, a light layer and protection for small belongings. Ask about walking shoes and ID if you plan to visit the sanctuary.",
            "/plan-your-visit/what-to-bring/",
        ),
        (
            "What if the group exceeds boat capacity?",
            "Ask for a multi-boat allocation or staggered departures. Confirm the full fleet price, group leaders and a common return plan.",
            "/boat-rides/groups-corporate/",
        ),
        (
            "How do cancellations work?",
            site.cancellation_policy
            if facts and site.cancellation_policy
            else "Request the cancellation deadline, refund terms and weather policy in writing for your booking before payment.",
            "/terms/",
        ),
    ]
