from django.conf import settings
from . import sso
from django.http import FileResponse, Http404
from django.shortcuts import render
from django.urls import path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@require_safe
@never_cache
def home(request):
    provider = sso.PROVIDERS.get(request.session.get("provider"))
    return render(request, "index.html", {"provider": provider.label if provider else None})


@require_safe
def public_file(request, name):
    # Only the explicitly routed book HTML and images are public.
    file = settings.ROOT / name
    if not file.is_file():
        raise Http404
    return FileResponse(file.open("rb"))


urlpatterns = [
    path("", home),
    path("index.html", home),
    path("login/", sso.login_page),
    path("login/<slug:name>/", sso.start, name="start"),
    path("login/<slug:name>/callback/", sso.callback, name="callback"),
    path("logout/", sso.logout),
    re_path(r"^(?P<name>pages/[\w-]+\.html|assets/(?:authors/)?[\w-]+\.(?:png|webp))$", public_file),
]
