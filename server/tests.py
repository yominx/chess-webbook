import json
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.test import Client, TestCase, override_settings
from requests import Response

from .sso import PROVIDERS


def reply(payload):
    response = Response()
    response.status_code = 200
    response._content = json.dumps(payload).encode()
    return response


@override_settings(SSO_KEYS={name: ("client", "secret") for name in PROVIDERS})
class LoginTests(TestCase):
    def test_public_library(self):
        for url in ["/", "/index.html", "/pages/chess-fundamentals.html", "/assets/authors/mason.webp"]:
            response = self.client.get(url)
            self.addCleanup(response.close)
            self.assertEqual(response.status_code, 200)
        for url in ["/webbook.sqlite3", "/server/settings.py", "/signup/", "/password/", "/login/local/"]:
            self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(self.client.post("/login/").status_code, 405)
        self.assertNotContains(self.client.get("/login/"), 'type="password"')

    def start(self, name):
        response = self.client.post(f"/login/{name}/")
        url = urlsplit(response.url)
        self.assertEqual(response.url.partition("?")[0], PROVIDERS[name].authorize)
        query = parse_qs(url.query)
        self.assertEqual(query["redirect_uri"], [f"http://testserver/login/{name}/callback/"])
        self.assertNotIn("client_secret", query)
        if name == "google":
            self.assertEqual(query["code_challenge_method"], ["S256"])
        return query["state"][0]

    @patch("requests.sessions.Session.send")
    def test_providers(self, send):
        identities = set()
        for name, profile in [
            ("google", {"sub": "1234"}),
            ("naver", {"resultcode": "00", "response": {"id": "1234"}}),
            ("kakao", {"id": 1234}),
        ]:
            with self.subTest(name=name):
                state = self.start(name)
                previous = self.client.session.session_key
                send.side_effect = [reply({"access_token": "private", "token_type": "bearer"}), reply(profile)]
                response = self.client.get(f"/login/{name}/callback/", {"state": state, "code": "ok"})
                self.assertRedirects(response, "/")
                exchange, info = [call.args[0] for call in send.call_args_list[-2:]]
                self.assertEqual(exchange.url, PROVIDERS[name].token)
                body = parse_qs(exchange.body)
                self.assertEqual(body["code"], ["ok"])
                self.assertEqual(body["client_secret"], ["secret"])
                if name == "naver":
                    self.assertEqual(body["state"], [state])
                if name == "google":
                    self.assertIn("code_verifier", body)
                self.assertEqual(info.url, PROVIDERS[name].profile)
                self.assertEqual(info.headers["Authorization"], "Bearer private")
                session = self.client.session
                self.assertNotEqual(previous, session.session_key)
                self.assertEqual(set(session.keys()), {"reader", "provider"})
                self.assertEqual(session["provider"], name)
                self.assertNotEqual(session["reader"], "1234")
                identities.add(session["reader"])
                self.assertContains(self.client.get("/index.html"), "로그인 중")
                self.assertEqual(self.client.get("/logout/").status_code, 405)
                self.assertRedirects(self.client.post("/logout/"), "/")
                self.assertNotContains(self.client.get("/"), "로그인 중")
        self.assertEqual(len(identities), 3)

    @patch("requests.sessions.Session.send")
    def test_reject_invalid_callbacks(self, send):
        for mode in ["mismatch", "expired", "cancelled", "wrong_provider"]:
            state = self.start("google")
            session = self.client.session
            if mode == "expired":
                session["pending"]["expires"] = 0
                session.save()
            name = "naver" if mode == "wrong_provider" else "google"
            query = {"code": "ok", "state": "bad" if mode == "mismatch" else state}
            if mode == "cancelled":
                query["error"] = "access_denied"
            response = self.client.get(f"/login/{name}/callback/", query)
            self.assertRedirects(response, "/login/?failed")
            self.client.get("/login/google/callback/", {"state": state, "code": "ok"})
        send.assert_not_called()

    @patch("requests.sessions.Session.send")
    def test_token_failure(self, send):
        send.return_value = reply({"error": "invalid_grant"})
        state = self.start("kakao")
        result = self.client.get("/login/kakao/callback/", {"state": state, "code": "bad"})
        self.assertRedirects(result, "/login/?failed")
        self.assertNotIn("reader", self.client.session)

    def test_csrf(self):
        for path in ["/login/google/", "/logout/"]:
            self.assertEqual(Client(enforce_csrf_checks=True).post(path).status_code, 403)

    @override_settings(SSO_KEYS={})
    def test_unconfigured(self):
        self.assertContains(self.client.get("/login/"), "준비 중", count=3)
        self.assertEqual(self.client.post("/login/google/").status_code, 404)
