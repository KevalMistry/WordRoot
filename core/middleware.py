from urllib.parse import urlencode

from django.core import signing
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin

from .activity_progress import ACTIVITY_TRAIL_CATEGORIES


VISITOR_TRAIL_COOKIE = 'wordroots_visitor_trails'
VISITOR_TRAIL_COOKIE_SALT = 'wordroots-visitor-trails'
WEBSITE_TOUR_PREVIEW_SESSION_KEY = 'wordroots_tour_preview_paths'


class VisitorTrailLimitMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.user.is_authenticated:
            return None

        match = getattr(request, 'resolver_match', None)
        trail = ACTIVITY_TRAIL_CATEGORIES.get(match.url_name) if match else None
        if not trail:
            return None

        if self._tour_preview_paths(request).get(trail) == request.path:
            return None

        allowed_path = self._visited_trails(request).get(trail)
        if not allowed_path or request.path == allowed_path:
            return None

        query = urlencode({
            'next': request.get_full_path(),
            'access_limit': '1',
        })
        return redirect(f'{reverse("login")}?{query}')

    def process_response(self, request, response):
        if (
            request.user.is_authenticated
            or request.method != 'GET'
            or response.status_code != 200
        ):
            return response

        match = getattr(request, 'resolver_match', None)
        trail = ACTIVITY_TRAIL_CATEGORIES.get(match.url_name) if match else None
        if not trail:
            return response

        if self._tour_preview_paths(request).get(trail) == request.path:
            return response

        visited_trails = self._visited_trails(request)
        if trail not in visited_trails:
            visited_trails[trail] = request.path
            response.set_cookie(
                VISITOR_TRAIL_COOKIE,
                signing.dumps(visited_trails, salt=VISITOR_TRAIL_COOKIE_SALT),
                httponly=True,
                secure=request.is_secure(),
                samesite='Lax',
            )
        return response

    @staticmethod
    def _visited_trails(request):
        cookie_value = request.COOKIES.get(VISITOR_TRAIL_COOKIE)
        if not cookie_value:
            return {}

        try:
            visited_trails = signing.loads(
                cookie_value,
                salt=VISITOR_TRAIL_COOKIE_SALT,
            )
        except signing.BadSignature:
            return {}

        return visited_trails if isinstance(visited_trails, dict) else {}

    @staticmethod
    def _tour_preview_paths(request):
        session = getattr(request, 'session', {})
        preview_paths = session.get(WEBSITE_TOUR_PREVIEW_SESSION_KEY, {})
        return preview_paths if isinstance(preview_paths, dict) else {}
