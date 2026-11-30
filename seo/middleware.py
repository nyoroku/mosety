from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect
from .models import Redirect


class SEORedirectMiddleware:
    """
    Checks if the incoming request path matches an active SEO Redirect entry.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        # Check exact path or path with trailing slash
        redirect_obj = Redirect.objects.filter(is_active=True, old_path=path).first()
        if not redirect_obj and not path.endswith('/'):
            redirect_obj = Redirect.objects.filter(is_active=True, old_path=f"{path}/").first()

        if redirect_obj:
            destination = redirect_obj.new_path
            query = request.META.get("QUERY_STRING", "")
            if query and destination.startswith("/") and not destination.startswith("//"):
                destination += ("&" if "?" in destination else "?") + query
            if redirect_obj.status_code == 301:
                return HttpResponsePermanentRedirect(destination)
            return HttpResponseRedirect(destination)

        return self.get_response(request)
