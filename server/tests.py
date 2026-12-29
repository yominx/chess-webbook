from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AccountTests(TestCase):
    credentials = {"username": "reader", "password": "test-only-Castle-41"}

    def signup(self):
        data = self.credentials
        return self.client.post("/signup/", {
            "username": data["username"],
            "password1": data["password"],
            "password2": data["password"],
        })

    def test_public_library(self):
        for url in ["/", "/index.html", "/pages/chess-fundamentals.html", "/assets/authors/mason.webp"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.addCleanup(response.close)
                self.assertEqual(response.status_code, 200)
        for url in ["/webbook.sqlite3", "/.git/config", "/server/settings.py", "/books/"]:
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertRedirects(self.client.get("/password/"), "/login/?next=/password/")

    def test_session_and_password(self):
        self.assertRedirects(self.signup(), "/")
        self.assertContains(self.client.get("/index.html"), "reader님")
        self.assertNotEqual(User.objects.get().password, self.credentials["password"])
        other = Client()
        self.assertNotContains(other.get("/"), "reader님")
        self.assertRedirects(other.post("/login/", self.credentials), "/")
        changed = "changed-Test-37-Queen"
        self.assertRedirects(self.client.post("/password/", {
            "old_password": self.credentials["password"],
            "new_password1": changed,
            "new_password2": changed,
        }), "/password/done/")
        self.assertNotContains(other.get("/"), "reader님")
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertContains(self.client.get("/"), "reader님")
        self.assertRedirects(self.client.post("/logout/"), "/")
        self.assertNotContains(self.client.get("/"), "reader님")
        self.assertEqual(self.client.post("/login/", self.credentials).status_code, 200)
        self.assertRedirects(self.client.post("/login/", {
            "username": "reader", "password": changed, "next": "https://example.org/",
        }), "/")

    def test_duplicate_and_weak_password(self):
        self.client.post("/signup/", {"username": "reader", "password1": "1234", "password2": "1234"})
        self.assertFalse(User.objects.exists())
        self.signup()
        self.client.post("/logout/")
        self.assertEqual(self.signup().status_code, 200)
        self.assertEqual(User.objects.count(), 1)
        self.assertNotContains(self.client.get("/"), "reader님")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        for path in ["/signup/", "/login/", "/logout/"]:
            self.assertEqual(client.post(path).status_code, 403)

    def test_lockout(self):
        self.signup()
        self.client.post("/logout/")
        for _ in range(5):
            response = self.client.post("/login/", {"username": "reader", "password": "wrong"})
        self.assertContains(response, "15분", status_code=429)
        self.assertEqual(self.client.post("/login/", self.credentials).status_code, 429)
        self.assertNotContains(self.client.get("/"), "reader님")
