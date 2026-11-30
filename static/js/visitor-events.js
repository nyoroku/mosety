/* This script is loaded only when a measurement ID is configured. Never transmit form contents or link URLs. */
(() => {
  const emit = name => { if (typeof window.gtag === "function") window.gtag("event", name, {transport_type: "beacon"}); };
  const path = location.pathname;
  if (/^\/boat-rides\/[^/]+\/$/.test(path)) emit("tour_view");
  const query = new URLSearchParams(location.search);
  if (query.get("utm_medium") === "activities" && query.get("utm_source") === "google") emit("google_activity_visit");
  if (path.startsWith("/book/") && document.querySelector("form[method='post' i]")) emit("booking_started");
  const recorded = new Set();
  function checkReceipt() {
    const ref = document.querySelector("[data-lead-received]")?.dataset.leadReceived;
    if (!ref || recorded.has(ref)) return;
    recorded.add(ref);
    try {
      if (sessionStorage.getItem("received-" + ref)) return;
      sessionStorage.setItem("received-" + ref, "1");
    } catch { /* Storage can be disabled. Deduplicate this document in memory. */ }
    emit("booking_submitted");
  }
  checkReceipt();
  document.addEventListener("htmx:afterSwap", event => {
    checkReceipt();
    if (event.detail.xhr?.responseURL && new URL(event.detail.xhr.responseURL).pathname === "/prices/estimate/") emit("price_calculator_used");
  });
  document.addEventListener("click", event => {
    if (event.target.closest(".tour-gallery a, .tour-gallery button")) emit("tour_gallery_view");
    const link = event.target.closest("a[href]");
    if (!link) return;
    if (link.hostname === "wa.me") emit("whatsapp_clicked");
    if (link.protocol === "tel:") emit("phone_clicked");
    if (link.hostname === "maps.google.com" || link.hostname === "maps.app.goo.gl" || link.pathname.startsWith("/maps/")) emit("directions_clicked");
    if (link.dataset.hotelEnquiry !== undefined) emit("hotel_pickup_requested");
  });
})();
