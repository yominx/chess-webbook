from django.conf import settings
from django.contrib.auth import login, views
from django.contrib.auth.forms import UserCreationForm
from django.db import IntegrityError
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_safe, require_http_methods


@require_safe
@never_cache
def home(request):
    return render(request, "index.html")


@sensitive_post_parameters()
@never_cache
@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("/")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            user = form.save()
        except IntegrityError:
            form.add_error("username", "이미 사용 중인 아이디입니다.")
        else:
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("/")
    return render(request, "account.html", {"form": form, "mode": "signup"})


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
    path("signup/", signup),
    path("login/", views.LoginView.as_view(
        template_name="account.html", extra_context={"mode": "login"},
    )),
    path("logout/", views.LogoutView.as_view()),
    path("password/", views.PasswordChangeView.as_view(
        template_name="account.html", extra_context={"mode": "password"},
        success_url="/password/done/",
    )),
    path("password/done/", views.PasswordChangeDoneView.as_view(
        template_name="account.html", extra_context={"mode": "done"},
    )),
    re_path(r"^(?P<name>pages/[\w-]+\.html|assets/(?:authors/)?[\w-]+\.(?:png|webp))$", public_file),
]
