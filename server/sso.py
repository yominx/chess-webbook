"""OAuth authorization code flow. Only a pseudonymous session survives login."""
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlencode

from authlib.integrations.requests_client import OAuth2Session
from authlib.common.errors import AuthlibBaseError
from django.conf import settings
from django.http import Http404
from django.middleware.csrf import rotate_token
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.crypto import constant_time_compare, salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from requests import RequestException


@dataclass(frozen=True)
class Provider:
    label: str
    authorize: str
    token: str
    profile: str


PROVIDERS = {
    "google": Provider("Google", "https://accounts.google.com/o/oauth2/v2/auth",
                       "https://oauth2.googleapis.com/token",
                       "https://openidconnect.googleapis.com/v1/userinfo"),
    "naver": Provider("네이버", "https://nid.naver.com/oauth2.0/authorize",
                      "https://nid.naver.com/oauth2.0/token",
                      "https://openapi.naver.com/v1/nid/me"),
    "kakao": Provider("카카오", "https://kauth.kakao.com/oauth/authorize",
                      "https://kauth.kakao.com/oauth/token",
                      "https://kapi.kakao.com/v2/user/me"),
}


def enabled(name):
    return name in PROVIDERS and all(settings.SSO_KEYS.get(name, (None, None)))


@require_GET
@never_cache
def login_page(request):
    if request.session.get("reader"):
        return redirect("/")
    options = [(key, p.label, enabled(key)) for key, p in PROVIDERS.items()]
    return render(request, "account.html", {"options": options, "failed": "failed" in request.GET})


def client(request, name):
    if not enabled(name):
        raise Http404
    url = request.build_absolute_uri(reverse("callback", args=[name]))
    return OAuth2Session(*settings.SSO_KEYS[name], redirect_uri=url,
                         token_endpoint_auth_method="client_secret_post",
                         scope="openid" if name == "google" else None,
                         code_challenge_method="S256" if name == "google" else None)


@require_POST
@never_cache
def start(request, name):
    if request.session.get("reader"):
        return redirect("/")
    verifier = secrets.token_urlsafe(48) if name == "google" else None
    with client(request, name) as oauth:
        url, state = oauth.create_authorization_url(PROVIDERS[name].authorize, code_verifier=verifier)
    request.session["pending"] = {
        "provider": name, "state": state, "verifier": verifier, "expires": time.time() + 600,
    }
    return redirect(url)


def identify(oauth, name, code, pending):
    provider = PROVIDERS[name]
    # Naver also requires the original state in the token exchange.
    body = urlencode({"state": pending["state"]}) if name == "naver" else ""
    token = oauth.fetch_token(provider.token, code=code, body=body,
                              code_verifier=pending["verifier"], timeout=8, allow_redirects=False)
    if not token.get("access_token"):
        raise ValueError
    response = oauth.get(provider.profile, timeout=8, allow_redirects=False)
    if response.status_code != 200:
        raise ValueError
    data = response.json()
    if name == "naver":
        if data.get("resultcode") != "00":
            raise ValueError
        data = data["response"]
    subject = data["sub" if name == "google" else "id"]
    if type(subject) not in (str, int) or not str(subject).strip():
        raise ValueError
    return salted_hmac("webbook.sso." + name, str(subject), algorithm="sha256").hexdigest()


@require_GET
@never_cache
def callback(request, name):
    pending = request.session.pop("pending", None)
    code = request.GET.get("code")
    if (not pending or not enabled(name) or pending["provider"] != name
            or pending["expires"] < time.time() or not code or "error" in request.GET
            or not constant_time_compare(pending["state"], request.GET.get("state", ""))):
        return redirect("/login/?failed")
    try:
        with client(request, name) as oauth:
            reader = identify(oauth, name, code, pending)
    except (RequestException, AuthlibBaseError, ValueError, KeyError, TypeError, AttributeError):
        return redirect("/login/?failed")
    request.session.flush()
    rotate_token(request)
    request.session.update({"reader": reader, "provider": name})
    return redirect("/")


@require_POST
def logout(request):
    request.session.flush()
    rotate_token(request)
    return redirect("/")
