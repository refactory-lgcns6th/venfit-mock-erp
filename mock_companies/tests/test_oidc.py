"""kit/oidc.py 단위 테스트. 공개키 서버를 직접 띄워 장애와 키 교체를 만든다."""
import time
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from kit.oidc import TokenVerifier
from kit.web import App, HttpError, Request, serve
from tests.support import ISSUER, SIGNING_KEY, erp_token, jwks

NEW_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class TokenVerifierTest(unittest.TestCase):
    def setUp(self):
        self.reply, self.calls = lambda: (200, jwks()), 0
        app = App("jwks")

        @app.route("GET", "/certs")
        def certs(req):
            self.calls += 1
            return self.reply()

        server = serve(app, "127.0.0.1", 0, background=True)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}/certs"

    def verifier(self, **kwargs):
        with patch.dict("os.environ", ERP_TOKEN_ISSUER=ISSUER, ERP_TOKEN_JWKS_URL=self.url):
            return TokenVerifier("erp-vdf", **kwargs)

    def status(self, verify, token, method="GET", scheme="Bearer"):
        try:
            verify(Request(method, "/", {}, {"Authorization": f"{scheme} {token}"}, b"", {}))
        except HttpError as exc:
            return exc.status
        return 200

    def test_claims_and_signature(self):
        verify, now = self.verifier(), int(time.time())
        good = erp_token("P20101", "erp-vdf")
        self.assertEqual(verify(Request("POST", "/", {}, {"Authorization": "bearer " + good}, b"", {})), ("P20101", good))
        self.assertEqual(self.status(verify, erp_token("P20101", ["account", "erp-vdf"])), 200)
        self.assertEqual(self.status(verify, erp_token("P20101", "erp-vdf", exp=now - 20)), 200, "시계 오차 30초까지")
        claims = {"iss": ISSUER, "aud": "erp-vdf", "exp": now + 60, "empNo": "P20101"}
        for name, token in {
            "빈 토큰": "", "형식 오류": "a.b.c", "서명 변조": good[:-8] + "AAAAAAAA",
            "다른 발급자": erp_token("P20101", "erp-vdf", iss=ISSUER + "/other"),
            "다른 ERP": erp_token("P20101", "erp-dodam"), "로그인 토큰": erp_token("P20101", "venfit-backend"),
            "만료": erp_token("P20101", "erp-vdf", exp=now - 40),
            "exp 없음": erp_token("P20101", "erp-vdf", exp=None), "aud 없음": erp_token("P20101", None),
            "사번 없음": erp_token(None, "erp-vdf"), "빈 사번": erp_token("", "erp-vdf"), "공백 사번": erp_token(" ", "erp-vdf"), "사번이 문자열이 아님": erp_token(1, "erp-vdf"),
            "alg none": jwt.encode(claims, None, "none", headers={"kid": "test"}),
            "alg HS256": jwt.encode(claims, "x" * 32, "HS256", headers={"kid": "test"}),
            "kid 없음": jwt.encode(claims, SIGNING_KEY, "RS256"),
            "위조 kid": erp_token("P20101", "erp-vdf", kid="forged"),
            "다른 키로 서명": erp_token("P20101", "erp-vdf", key=NEW_KEY),
        }.items():
            with self.subTest(name):
                self.assertEqual(self.status(verify, token), 401)
        self.assertEqual(self.status(verify, good, scheme="Basic"), 401)

    def test_write_scope_is_an_exact_word(self):
        verify = self.verifier()
        for scope, expected in (("openid erp.write", 200), ("erp.write", 200), ("", 403), (None, 403),
                                ("erp.write.all xerp.write", 403), ("openid erp.read", 403), (["erp.write"], 403)):
            with self.subTest(scope=scope):
                token = erp_token("P20101", "erp-vdf", scope=scope)
                self.assertEqual((self.status(verify, token), self.status(verify, token, "POST")), (200, expected))

    def test_jwks_failure_is_502(self):
        def slow():
            time.sleep(0.5)
            return 200, jwks()

        self.assertEqual(self.verifier().keys.timeout, 5)
        for name, reply in {"500": lambda: (500, {}), "깨진 JSON": lambda: (200, "{"), "빈 목록": lambda: (200, {"keys": []}),
                            "객체가 아님": lambda: (200, []),
                            "키 값이 숫자": lambda: (200, {"keys": [{**jwks()["keys"][0], "n": 1}]}), "지연": slow}.items():
            with self.subTest(name):
                self.reply, verify = reply, self.verifier()
                verify.keys.timeout = 0.2
                self.assertEqual(self.status(verify, erp_token("P20101", "erp-vdf")), 502)
        self.url = "http://127.0.0.1:1/certs"
        self.assertEqual(self.status(self.verifier(), erp_token("P20101", "erp-vdf")), 502, "연결 실패")
        with patch.dict("os.environ", ERP_TOKEN_ISSUER=""):
            self.assertEqual(self.status(TokenVerifier("erp-vdf"), erp_token("P20101", "erp-vdf")), 502, "발급자 미설정")

    def test_key_rotation_and_forged_kid_cooldown(self):
        rotated = erp_token("P20101", "erp-vdf", key=NEW_KEY, kid="new")
        verify, eager = self.verifier(), self.verifier(cooldown=0)
        for v in (verify, eager):
            self.assertEqual(self.status(v, erp_token("P20101", "erp-vdf")), 200)
        self.reply, self.calls = lambda: (200, jwks(test=SIGNING_KEY, new=NEW_KEY)), 0
        self.assertEqual([self.status(verify, rotated) for _ in range(3)], [401] * 3)
        self.assertEqual(self.calls, 0, "30초 안에는 모르는 kid로 목록을 다시 받지 않는다")
        self.assertEqual(self.status(eager, rotated), 200)
        self.reply = lambda: (500, {})
        self.assertEqual(self.status(eager, erp_token("P20101", "erp-vdf", kid="later")), 502, "다시 받다가 실패")


if __name__ == "__main__":
    unittest.main()
