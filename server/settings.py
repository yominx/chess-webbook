import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

ROOT = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("WEBBOOK_DEV") == "1"
SECRET_KEY = os.getenv("WEBBOOK_SECRET_KEY", "")
if DEBUG and not SECRET_KEY:
    SECRET_KEY = "local-dev-only"
if not DEBUG and (len(SECRET_KEY) < 50 or not os.getenv("WEBBOOK_HOST")):
    raise ImproperlyConfigured("운영 환경에서는 WEBBOOK_HOST와 WEBBOOK_SECRET_KEY를 설정하세요.")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"] if DEBUG else [os.environ["WEBBOOK_HOST"]]
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 0 if DEBUG else 300
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 14 * 86400
if os.getenv("WEBBOOK_TRUST_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

LANGUAGE_CODE = "ko"
TIME_ZONE = "Asia/Seoul"
ROOT_URLCONF = "server.urls"
INSTALLED_APPS = [
    "django.contrib.sessions",
    "server",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [ROOT / "server/templates", ROOT],
}]
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": os.getenv("WEBBOOK_DB", ROOT / "webbook-sessions.sqlite3"),
    "OPTIONS": {"timeout": 10},
}}
SSO_KEYS = {
    name: (os.getenv(f"{name.upper()}_CLIENT_ID"), os.getenv(f"{name.upper()}_CLIENT_SECRET"))
    for name in ("google", "naver", "kakao")
}
