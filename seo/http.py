from django.http import HttpResponsePermanentRedirect
from django.utils.cache import patch_vary_headers


class PublicResponseMiddleware:
    """Normalize the actual public alias and isolate negotiated HTML fragments."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(":")[0].lower()
        # The hosting edge already enforces HTTPS on www. Redirect only the apex here.
        if host == "mosetyboatridesnaivasha.co.ke":
            return HttpResponsePermanentRedirect(
                "https://www.mosetyboatridesnaivasha.co.ke" + request.get_full_path()
            )
        response = self.get_response(request)
        if request.path.startswith(
            ("/book/", "/bookings/", "/find-your-ride/", "/prices/estimate/")
        ):
            patch_vary_headers(response, ["HX-Request"])
            if request.headers.get("HX-Request") == "true" or request.path in (
                "/find-your-ride/",
                "/prices/estimate/",
            ):
                response["X-Robots-Tag"] = "noindex, follow"
            if request.method == "POST":
                response["Cache-Control"] = "private, no-store"
        return response
