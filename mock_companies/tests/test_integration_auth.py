import json
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from tests.support import (Client, OAUTH, REDIRECT, authorize_vdf, dodam_api_key, dodam_client,
                           dodam_login, dodam_session, exchange_vdf, raw_http, staff_client, start, vdf_client,
                           vdf_comm_headers, vdf_tokens)
from tests import test_vdf_sap
from tests.test_vdf_sap import MOCK, PR, PR_HEADER, QTN, QUOTE, RFQ, filtered, pr_body

PRODUCT = "/sap/opu/odata/sap/API_PRODUCT_SRV/A_Product?$top=1"
DOCUMENT = PR_HEADER + "('0010001042')"
ME = "/master/sites/IC/me"
REQUESTS = "/purchase/sites/IC/approval-requests"


class IntegrationAuthTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.vdf = env["vdf"].removesuffix("/api")
        cls.dodam = env["dodam"]
        cls.dodam_root = cls.dodam.removesuffix("/erp")
        cls.vdf_web = env["vdf_web"].removesuffix("/api")
        cls.dodam_web = env["dodam_web"].removesuffix("/erp")

    def test_old_headers_rejected_and_staff_routes_closed(self):
        status, _, headers = raw_http(self.vdf, "GET", DOCUMENT,
                                     headers={"X-Api-Key": "vdf-demo-key", "X-Erp-User": "C01/IC/P20101"})
        self.assertEqual((status, headers["WWW-Authenticate"]), (401, "Bearer"))
        old_dodam = Client(self.dodam, {"Authorization": "Bearer dodam-demo-token", "X-Emp-No": "E2001"})
        self.assertEqual(old_dodam("GET", ME)[0], 401)
        for base, method, path in (
            (self.vdf, "GET", "/"), (self.vdf, "GET", "/login"), (self.vdf, "POST", "/api/session"),
            (self.vdf, "GET", "/api/session/grants"), (self.dodam_root, "GET", "/"),
            (self.dodam_root, "GET", "/login"), (self.dodam_root, "POST", "/erp/session"),
            (self.dodam_root, "POST", "/erp/session/api-key"),
            (self.vdf_web, "GET", OAUTH + "/authorize"), (self.vdf_web, "POST", OAUTH + "/token"),
            (self.vdf_web, "GET", PRODUCT), (self.dodam_web, "POST", "/OAPI/V2/Zone"),
            (self.dodam_web, "POST", "/OAPI/V2/OAPILogin"),
        ):
            with self.subTest(base=base, path=path):
                self.assertEqual(raw_http(base, method, path)[0], 404)

    def test_service_identity_and_reader_permissions(self):
        lee = vdf_client(self.vdf, "P30101")
        park = vdf_client(self.vdf, "P20101")
        self.assertEqual(lee("GET", DOCUMENT, X_Erp_User="C01/IC/P20101")[0], 404)
        self.assertEqual(park("GET", DOCUMENT, X_Erp_User="C01/PT/P30101")[0], 200)
        self.assertEqual(park("POST", PR_HEADER, pr_body("auth-buyer-denied"), X_Erp_User="C01/IC/M20101")[0], 403)
        self.assertEqual(staff_client(self.vdf_web + "/api", "P20101")("POST", "/purchase/purchase-requests", {})[0], 403)
        reader = Client(self.vdf, vdf_comm_headers())
        self.assertEqual(reader("GET", PRODUCT)[0], 200)
        self.assertEqual(reader("POST", PR_HEADER, pr_body("auth-reader-denied"))[0], 403)
        self.assertEqual(authorize_vdf(self.vdf, "VENFIT_COMM", "API_PRODUCT_SRV", "Comm!2026")[0], 403)

        requester = dodam_client(self.dodam, "E1001")
        status, me = requester("GET", ME, X_Emp_No="E2001", Authorization="Bearer ignored")
        self.assertEqual(status, 200)
        self.assertEqual(me["employee_id"], "E1001")
        self.assertEqual(dodam_client(self.dodam, "E2001")("POST", REQUESTS, {})[0], 403)
        reader = dodam_session(self.dodam, "E0900", "E0900-DEMO-KEY")
        self.assertEqual(reader("GET", "/master/sites/IC/items")[0], 200)
        self.assertEqual(reader("POST", REQUESTS, {})[0], 403)

    def test_comm_reader_reads_every_plant_but_cannot_write(self):
        reader = Client(self.vdf, vdf_comm_headers())  # 인천 사업장 소속 통신 사용자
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

    def test_oauth_code_redirect_scope_and_csrf(self):
        scope = "API_PURCHASEREQ_PROCESS_SRV"
        params = {"response_type": "code", "client_id": "VENFIT", "redirect_uri": REDIRECT + "/other",
                  "scope": scope, "state": "return"}
        status, _, headers = raw_http(self.vdf, "GET", OAUTH + "/authorize?" + urlencode(params))
        self.assertEqual(status, 400)
        self.assertIsNone(headers.get("Location"))
        status, data, headers = raw_http(self.vdf, "POST", OAUTH + "/token", {"grant_type": "client_credentials"})
        self.assertEqual((status, json.loads(data), headers["WWW-Authenticate"]),
                         (401, {"error": "invalid_client"}, 'Basic realm="VDF OAuth"'))
        self.assertEqual(exchange_vdf(self.vdf, {"grant_type": "client_credentials"}),
                         (400, {"error": "unsupported_grant_type"}))
        self.assertEqual(authorize_vdf(self.vdf, "no-user", scope)[0], 401)
        denied, _, headers = authorize_vdf(self.vdf, "M20101", scope, decision="deny")
        self.assertEqual(denied, 302)
        self.assertEqual(parse_qs(urlsplit(headers["Location"]).query),
                         {"error": ["access_denied"], "state": ["consent-test"]})
        status, _, headers = authorize_vdf(self.vdf, "M20101", scope)
        self.assertEqual(status, 302)
        code = parse_qs(urlsplit(headers["Location"]).query)["code"][0]
        form = {"grant_type": "authorization_code", "code": code, "redirect_uri": params["redirect_uri"]}
        self.assertEqual(exchange_vdf(self.vdf, form), (400, {"error": "invalid_grant"}))
        form["redirect_uri"] = REDIRECT
        status, token = exchange_vdf(self.vdf, form)
        self.assertEqual(status, 200)
        self.assertEqual(exchange_vdf(self.vdf, form), (400, {"error": "invalid_grant"}))
        auth = {"Authorization": "Bearer " + token["access_token"]}
        self.assertEqual(raw_http(self.vdf, "GET", PRODUCT, headers=auth)[0], 403)
        status, data, headers = raw_http(self.vdf, "POST", PR_HEADER, headers=auth)
        self.assertEqual((status, data, headers["X-CSRF-Token"]), (403, b"CSRF Token required", "Required"))
        status, _, headers = raw_http(self.vdf, "GET", PR, headers={**auth, "X-CSRF-Token": "Fetch"})
        self.assertEqual(status, 200)
        other = vdf_client(self.vdf, "M20101")
        self.assertNotEqual(headers["X-CSRF-Token"], other.csrf_headers(PR_HEADER)["X-CSRF-Token"])
        self.assertEqual(Client(self.vdf, auth)("POST", PR_HEADER, pr_body("auth-csrf"),
                                                X_CSRF_Token=headers["X-CSRF-Token"])[0], 201)

    def test_oauth_refresh_and_revocation(self):
        tokens = vdf_tokens(self.vdf, "P20101", "API_PRODUCT_SRV")
        refresh = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]}
        self.assertEqual(exchange_vdf(self.vdf, {**refresh, "scope": "ZMOCK_MAIL_SRV"}),
                         (400, {"error": "invalid_scope"}))
        status, fresh = exchange_vdf(self.vdf, refresh)
        self.assertEqual((status, fresh["expires_in"], fresh["scope"]), (200, 3600, "API_PRODUCT_SRV"))
        api = Client(self.vdf, {"Authorization": "Bearer " + fresh["access_token"]})
        self.assertEqual(api("GET", PRODUCT)[0], 200)
        staff = staff_client(self.vdf_web + "/api", "P20101")
        grants = "/session/grants"
        status, data = staff("GET", grants)
        self.assertEqual(status, 200)
        grant = next(g for g in data if g["scope"] == "API_PRODUCT_SRV" and not g["revoked"])
        self.assertEqual(staff("DELETE", f"{grants}/{grant['grant_id']}")[0], 204)
        self.assertEqual(api("GET", PRODUCT)[0], 401)
        self.assertEqual(exchange_vdf(self.vdf, refresh), (400, {"error": "invalid_grant"}))

    def test_oauth_grants_revoked_on_password_reset_and_lock(self):
        staff_url = self.vdf_web + "/api"
        admin = staff_client(staff_url, "admin")
        master = Client(os.environ["VDF_MASTER_URL"], {})
        member = {"plant_code": "IC", "login": "M20401"}
        path = "/master/admin/members"
        grants = "/internal/oauth/grants?login=" + member["login"]
        scope = "API_PRODUCT_SRV"
        try:
            for change in ({"password": "Reset!2026"}, {"locked": 1}):
                with self.subTest(change=tuple(change)):
                    tokens = vdf_tokens(self.vdf, member["login"], scope)
                    api = Client(self.vdf, {"Authorization": "Bearer " + tokens["access_token"]})
                    status, _, headers = authorize_vdf(self.vdf, member["login"], scope)
                    self.assertEqual(status, 302)
                    code = parse_qs(urlsplit(headers["Location"]).query)["code"][0]
                    active_ids = {g["grant_id"] for g in master("GET", grants)[1] if not g["revoked"]}
                    self.assertGreaterEqual(len(active_ids), 2)

                    self.assertEqual(admin("PUT", path, {**member, **change})[0], 200)
                    if "locked" in change:
                        self.assertEqual(master("GET", f"/internal/oauth/grants/{next(iter(active_ids))}")[0], 404)
                    self.assertEqual(api("GET", PRODUCT)[0], 401)
                    self.assertEqual(exchange_vdf(self.vdf, {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]}),
                                     (400, {"error": "invalid_grant"}))
                    self.assertEqual(exchange_vdf(self.vdf, {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT}),
                                     (400, {"error": "invalid_grant"}))
                    revoked_ids = {g["grant_id"] for g in master("GET", grants)[1] if g["revoked"]}
                    self.assertLessEqual(active_ids, revoked_ids)
                    self.assertEqual(admin("PUT", path, {**member, "locked": 0, "password": "Demo!2026"})[0], 200)
        finally:
            admin("PUT", path, {**member, "locked": 0, "password": "Demo!2026"})

    def test_oauth_refresh_keeps_consent_expiry(self):
        from vdf.gateway import oauth

        tokens = vdf_tokens(self.vdf, "P20101", "API_PRODUCT_SRV")
        staff = staff_client(self.vdf_web + "/api", "P20101")
        original = oauth.claims_for(tokens["refresh_token"], "refresh")
        grants = staff("GET", "/session/grants")[1]
        expiry = next(g["expires_at"] for g in grants if g["grant_id"] == original["grant_id"])
        end = int(datetime.fromisoformat(expiry).replace(tzinfo=timezone.utc).timestamp())
        self.assertEqual(original["exp"], end)

        with patch.object(oauth, "time", wraps=oauth.time) as clock:
            clock.time.return_value = end - 10
            status, fresh = exchange_vdf(self.vdf, {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]})
            self.assertEqual((status, fresh["expires_in"]), (200, 10))
            for key, kind in (("access_token", "access"), ("refresh_token", "refresh")):
                self.assertEqual(oauth.claims_for(fresh[key], kind)["exp"], end)
            clock.time.return_value = end
            self.assertEqual(exchange_vdf(self.vdf, {"grant_type": "refresh_token", "refresh_token": fresh["refresh_token"]}),
                             (400, {"error": "invalid_grant"}))

    def test_zone_session_expiry_and_reissued_key(self):
        api = Client(self.dodam_root, {})
        self.assertEqual(api("POST", "/OAPI/V2/Zone", {"COM_CODE": "bad"}),
                         (200, {"Status": "200", "Data": {"EMPTY_ZONE": True}}))
        status, zone = api("POST", "/OAPI/V2/Zone", {"COM_CODE": "D01"})
        self.assertEqual((status, zone["Data"]), (200, {"ZONE": "D1", "DOMAIN": self.dodam_root, "COM_CODE": "D01"}))
        emp = "E3001"
        key = dodam_api_key(emp)
        api = dodam_session(self.dodam, emp, key)
        self.assertEqual(api("GET", ME)[0], 200)
        new_key = dodam_api_key(emp)
        self.assertEqual(api("GET", ME)[0], 401)
        status, error = dodam_login(self.dodam, emp, key)
        self.assertEqual((status, error["Status"], set(error["Data"])), (500, "500", {"name", "message"}))
        self.assertEqual(Client(os.environ["DODAM_MASTER_URL"], {})(
            "POST", "/internal/auth/api-key", {"user_id": emp, "api_cert_key": key})[0], 401)
        with patch("dodam.gateway.app.IDLE_SECONDS", 0):
            expired = dodam_session(self.dodam, emp, new_key)
            self.assertEqual(expired("GET", ME)[0], 401)
