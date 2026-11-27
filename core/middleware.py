from django.conf import settings
from django.http import HttpResponseForbidden
from django.shortcuts import redirect


class StaffLoginRequiredMiddleware:
    """Restrict all CRM routes (including /media/) to authenticated staff users."""

    EXEMPT_PREFIXES = (
        '/login/',
        '/logout/',
        '/admin/login/',
        '/static/',
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info

        if any(path.startswith(prefix) for prefix in self.EXEMPT_PREFIXES):
            return self.get_response(request)

        if not request.user.is_authenticated:
            login_url = getattr(settings, 'LOGIN_URL', '/login/')
            return redirect(f'{login_url}?next={path}')

        if not request.user.is_staff:
            return HttpResponseForbidden('Acceso restringido exclusivamente a Dirección.')

        return self.get_response(request)
