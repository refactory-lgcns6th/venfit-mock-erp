"""연동 gateway 인증 계약. 두 ERP가 같은 토큰 규칙을 지키는지 본다(서명·클레임 세부는 test_oidc)."""
import importlib
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import jwt

from tests.support import Client, VdfClient, bearer, dodam_client, erp_token, raw_http, staff_client, start, vdf_client
from tests import test_vdf_sap
from tests.test_vdf_sap import MOCK, PR, PR_HEADER, QTN, QUOTE, RFQ, filtered, pr_body

PRODUCT = "/sap/opu/odata/sap/API_PRODUCT_SRV/A_Product?$top=1"
DOCUMENT = PR_HEADER + "('0010001042')"
ME = "/master/sites/IC/me"
REQUESTS = "/purchase/sites/IC/approval-requests"


class TokenContract:
    """회사별 클래스가 aud, other_aud, gateway, client, 계정과 경로를 정한다."""

    def as_user(self, emp, **claims):
        return self.client(self.api, bearer(erp_token(emp, claims.pop("aud", self.aud), **claims)))

    def test_token_problems_are_401(self):
        good = bearer(erp_token(self.requester, self.aud))
        self.assertEqual(raw_http(self.api, "GET", self.read, headers=good)[0], 200)
        for name, headers in {
            "토큰 없음": {}, "다른 ERP": bearer(erp_token(self.requester, self.other_aud)),
            "로그인 토큰": bearer(erp_token(self.requester, "venfit-backend")), "만료": bearer(erp_token(self.requester, self.aud, exp=1)),
            "사번 없음": bearer(erp_token(None, self.aud)),
            "이전 헤더": {"X-Api-Key": "vdf-demo-key", "X-Erp-User": "C01/IC/P20101", "X-Emp-No": "E2001"},
            "Basic": {"Authorization": "Basic VkVORklUX0NPTU06Q29tbSEyMDI2"},
        }.items():
            with self.subTest(name):
                self.assertEqual(raw_http(self.api, "GET", self.read, headers=headers)[0], 401)

    def test_scope_and_account_problems_are_403(self):
        self.assertEqual(self.as_user(self.requester, scope="openid")("GET", self.read)[0], 200, "조회는 aud만 본다")
        for name, client in {
            "erp.write 없음": self.as_user(self.requester, scope="openid"), "비슷한 scope": self.as_user(self.requester, scope="erp.write.all"),
            "구매 담당": self.as_user(self.buyer), "조회 계정": self.as_user(self.reader), "없는 사번": self.as_user("NOBODY"),
        }.items():
            with self.subTest(name):
                self.assertEqual(client("POST", self.write, self.body("denied"))[0], 403)
        self.assertEqual(self.as_user("NOBODY")("GET", self.read)[0], 403)
        self.assertEqual(self.as_user(self.reader, scope="")("GET", self.read)[0], 200)
        self.assertEqual(self.as_user(self.requester)("POST", self.write, self.body("allowed"))[0], 201)

    def test_locked_account_is_403_until_unlocked(self):
        user = self.as_user(self.locked["user"])
        self.assertEqual(user("GET", self.read)[0], 200)
        admin, path, row = staff_client(self.web, self.locked["admin"]), self.locked["path"], self.locked["row"]
        try:
            self.assertEqual(admin("PUT", path, {**row, "locked": 1})[0], 200)
            self.assertEqual(user("GET", self.read)[0], 403)
        finally:
            self.assertEqual(admin("PUT", path, {**row, "locked": 0})[0], 200)
        self.assertEqual(user("GET", self.read)[0], 200)

    def test_missing_public_keys_are_502(self):
        verify = importlib.import_module(self.gateway).verify
        with patch.object(verify.keys, "get_jwk_set", side_effect=jwt.PyJWKClientConnectionError):
            self.assertEqual(self.as_user(self.requester)("GET", self.read)[0], 502)

    def test_unavailable_or_broken_master_is_502(self):
        module = importlib.import_module(self.gateway)
        with patch.dict(module.URLS, master="http://127.0.0.1:9"):
            self.assertEqual(self.as_user(self.requester)("GET", self.read)[0], 502)
        with patch.object(module, self.lookup, side_effect=ValueError("깨진 JSON")):
            self.assertEqual(self.as_user(self.requester)("GET", self.read)[0], 502)

    def test_removed_and_staff_routes_are_closed(self):
        for base, method, path in self.closed:
            with self.subTest(base=base, path=path):
                self.assertEqual(raw_http(base, method, path, headers=bearer(erp_token(self.requester, self.aud)))[0], 404)


class VdfTokenTest(TokenContract, unittest.TestCase):
    aud, other_aud, gateway, client = "erp-vdf", "erp-dodam", "vdf.gateway.app", VdfClient
    lookup = "call"
    requester, buyer, reader = "M20101", "P20101", "VENFIT_COMM"
    read, write = PRODUCT, PR_HEADER
    locked = {"user": "M20201", "admin": "admin", "path": "/master/admin/members", "row": {"plant_code": "IC", "login": "M20201"}}

    @classmethod
    def setUpClass(cls):
        env = start()
        cls.vdf = cls.api = env["vdf"].removesuffix("/api")
        cls.vdf_web = env["vdf_web"].removesuffix("/api")
        cls.web = env["vdf_web"]
        oauth = "/sap/bc/sec/oauth2"
        cls.closed = ((cls.vdf, "GET", "/"), (cls.vdf, "GET", "/login"), (cls.vdf, "POST", "/api/session"),
                      (cls.vdf, "GET", oauth + "/authorize"), (cls.vdf, "POST", oauth + "/token"),
                      (cls.vdf, "GET", "/internal/members/P20101"), (cls.vdf_web, "GET", PRODUCT))

    def body(self, ref):
        return pr_body("token-" + ref)

    def test_removed_staff_consent_route(self):
        self.assertEqual(staff_client(self.web, "P20101")("GET", "/session/grants")[0], 404)

    def test_identity_comes_only_from_the_token(self):
        lee, park = vdf_client(self.vdf, "P30101"), vdf_client(self.vdf, "P20101")
        self.assertEqual(lee("GET", DOCUMENT, X_Erp_User="C01/IC/P20101")[0], 404)
        self.assertEqual(park("GET", DOCUMENT, X_Erp_User="C01/PT/P30101")[0], 200)
        self.assertEqual(park("POST", PR_HEADER, pr_body("auth-buyer-denied"), X_Erp_User="C01/IC/M20101")[0], 403)

    def test_challenge_and_csrf_bound_to_token_and_service(self):
        status, _, headers = raw_http(self.vdf, "GET", DOCUMENT)
        self.assertEqual((status, headers["WWW-Authenticate"]), (401, "Bearer"))
        auth = bearer(erp_token("M20101", self.aud))
        status, data, headers = raw_http(self.vdf, "POST", PR_HEADER, headers=auth)
        self.assertEqual((status, data, headers["X-CSRF-Token"]), (403, b"CSRF Token required", "Required"))
        no_scope = raw_http(self.vdf, "POST", PR_HEADER, headers=bearer(erp_token("M20101", self.aud, scope="")))
        self.assertEqual((no_scope[0], no_scope[2]["X-CSRF-Token"]), (403, None), "scope 부족은 CSRF 재시도로 보이지 않는다")

        def fetch(service, headers):
            return raw_http(self.vdf, "GET", service, headers={**headers, "X-CSRF-Token": "Fetch"})[2]["X-CSRF-Token"]

        wrong = (fetch(PR, bearer(erp_token("M20101", self.aud))), fetch(MOCK, auth))
        for csrf in wrong:
            status, _, headers = raw_http(self.vdf, "POST", PR_HEADER, headers={**auth, "X-CSRF-Token": csrf})
            self.assertEqual((status, headers["X-CSRF-Token"]), (403, "Required"))
        self.assertEqual(Client(self.vdf, auth)("POST", PR_HEADER, pr_body("auth-csrf"), X_CSRF_Token=fetch(PR, auth))[0], 201)

    def test_comm_reader_reads_every_plant_but_cannot_write(self):
        reader = vdf_client(self.vdf, "VENFIT_COMM")  # 인천 사업장 소속 통신 사용자
        bidders = RFQ + "/A_RequestForQuotationBidder"
        every_rfq = {b["RequestForQuotation"] for b in reader("GET", bidders)[1]["d"]["results"]}
        every_mail = {m["id"] for m in reader("GET", "/api/mail/inbox")[1]}
        for login in ("P30101", "P10031"):  # 평택·아산 구매 담당
            with self.subTest(login=login):
                buyer = vdf_client(self.vdf, login)
                own = [b["RequestForQuotation"] for b in buyer("GET", bidders)[1]["d"]["results"]]
                self.assertTrue(own and set(own) <= every_rfq)
                for path in (RFQ + f"/A_RequestForQuotation('{own[0]}')", filtered(QTN + "/A_SupplierQuotation", RequestForQuotation=own[0]),
                             MOCK + "/A_PurchaseOrderHistory"):
                    self.assertEqual(reader("GET", path)[0], 200, path)
                ref = "reader-" + login
                self.assertEqual(buyer("POST", QUOTE, test_vdf_sap.SapPurchaseTest.quote(None, "0010001045", "7999999999", ref))[0], 422)
                st, docs = reader("GET", filtered(MOCK + "/A_IntegrationDocument", ExternalReference=ref))
                self.assertEqual((st, docs["d"]["results"][0]["Status"]), (200, "rejected"), docs)
                inbox = [m["id"] for m in buyer("GET", "/api/mail/inbox")[1]]
                self.assertTrue(inbox and set(inbox) <= every_mail)
                self.assertEqual(reader("GET", f"/api/mail/inbox/{inbox[0]}")[0], 200)
                sent = next(d for d in staff_client(self.vdf_web + "/api", login)("GET", "/mail/documents")[1] if d["template"] == "RFQ")
                self.assertEqual(reader("GET", f"/api/mail/documents/{sent['id']}")[0], 200)
        self.assertEqual(reader("GET", PR_HEADER + "('0010001043')")[0], 200, "아산 구매요청")
        self.assertEqual(reader("POST", QUOTE, test_vdf_sap.SapPurchaseTest.quote(None, "0010001045", "7999999999", "reader-write"))[0], 403)
        self.assertEqual(reader("POST", "/api/mail/documents", {})[0], 403)

    def test_comm_reader_cannot_write_even_with_another_role(self):
        admin, path = staff_client(self.vdf_web + "/api", "admin"), "/master/admin/members"
        row = next(m for m in admin("GET", path)[1] if m["login"] == "VENFIT_COMM")
        self.assertEqual(admin("PUT", path, {**row, "role": "buyer"})[0], 200)
        try:
            self.assertEqual(self.as_user("VENFIT_COMM")("POST", self.write, self.body("comm-buyer"))[0], 403)
            self.assertEqual(self.as_user("VENFIT_COMM")("GET", self.read)[0], 200)
        finally:
            self.assertEqual(admin("PUT", path, row)[0], 200)


class DodamTokenTest(TokenContract, unittest.TestCase):
    aud, other_aud, gateway, client = "erp-dodam", "erp-vdf", "dodam.gateway.app", Client
    lookup = "master"
    requester, buyer, reader = "E1001", "E2001", "E0900"
    read, write = "/master/sites/IC/items", REQUESTS
    locked = {"user": "E1001", "admin": "E0001", "path": "/master/sites/HQ/admin/employees", "row": {"employee_id": "E1001"}}

    def test_reader_cannot_write_even_with_permission(self):
        admin, path = staff_client(self.web, "E0001"), "/master/sites/HQ/admin/permissions"
        row = {"site_code": "IC", "employee_id": self.reader, "menu_code": "PUR_REQ", "action_code": "create"}
        self.assertEqual(admin("PUT", path, row)[0], 200)
        try:
            self.assertEqual(self.as_user(self.reader)("POST", self.write, self.body("reader-granted"))[0], 403)
            self.assertEqual(self.as_user(self.reader)("GET", self.read)[0], 200)
        finally:
            self.assertEqual(admin("DELETE", path + "?" + urlencode(row))[0], 200)

    @classmethod
    def setUpClass(cls):
        env = start()
        cls.api, cls.web = env["dodam"], env["dodam_web"]
        root, web = cls.api.removesuffix("/erp"), cls.web.removesuffix("/erp")
        cls.closed = ((root, "GET", "/"), (root, "GET", "/login"), (root, "POST", "/erp/session"),
                      (root, "POST", "/OAPI/V2/Zone"), (root, "POST", "/OAPI/V2/OAPILogin"),
                      (root, "GET", "/erp/master/internal/employees/E1001"), (web, "POST", "/OAPI/V2/OAPILogin"))

    def body(self, ref):
        return {"reason": "토큰 검증 " + ref, "lines": [{"item_code": "SV-50", "qty": 1}]}

    def test_removed_staff_key_route(self):
        self.assertEqual(staff_client(self.web, "E1001")("POST", "/session/api-key", {})[0], 404)

    def test_identity_comes_only_from_the_token(self):
        status, me = dodam_client(self.api, "E1001")("GET", ME, X_Emp_No="E2001")
        self.assertEqual((status, me["employee_id"]), (200, "E1001"))
        self.assertEqual(raw_http(self.api, "GET", ME + "?SESSION_ID=old")[0], 401)


if __name__ == "__main__":
    unittest.main()
