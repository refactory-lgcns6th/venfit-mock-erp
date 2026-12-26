import os
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from tests.support import Client, dodam_api_key, dodam_session, login_data, staff_client, start


class StaffAuthTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.vdf, cls.dodam, cls.dodam_api = env["vdf_web"], env["dodam_web"], env["dodam"]
        cls.vdf_master = Client(os.environ["VDF_MASTER_URL"], {})
        cls.dodam_master = Client(os.environ["DODAM_MASTER_URL"], {})

    def test_web_identity_comes_only_from_session(self):
        cases = (
            (self.vdf, "M20101", "/master/me", "login", "SAP_SESSIONID_VDF_100",
             {"X_Erp_User": "C01/IC/A20001", "X_Emp_No": "E0001"}),
            (self.dodam, "E1001", "/master/sites/IC/me", "employee_id", "DODAM_SID",
             {"X_Erp_User": "C01/IC/A20001", "X_Emp_No": "E0001"}),
        )
        for base, user, path, field, cookie, headers in cases:
            with self.subTest(user=user):
                client = Client(base, {})
                self.assertEqual(client("GET", path, **headers)[0], 401)
                self.assertEqual(client("GET", "/session")[0], 401)
                self.assertEqual(client("POST", "/session", login_data(base, user, "wrong"))[0], 401)
                with client.open("POST", "/session", login_data(base, user)) as res:
                    self.assertEqual(res.status, 200)
                    sid = res.headers["Set-Cookie"]
                    self.assertTrue(sid.startswith(cookie + "="))
                    self.assertIn("; HttpOnly; SameSite=Lax; Path=/", sid)
                self.assertEqual(client("GET", path, **headers)[1][field], user)
                self.assertEqual(client("POST", "/master/internal/auth/password", {})[0], 404)
                self.assertEqual(client("DELETE", "/session")[0], 204)
                self.assertEqual(client("GET", path, Cookie=sid.split(";")[0])[0], 401)
        client = Client(self.dodam, {})
        self.assertEqual(client("POST", "/session", {**login_data(self.dodam, "E1001"), "com_code": "C01"})[0], 401)
        with patch("dodam.web.app.COMPANY", "D02"):  # DODAM_COMPANY 를 바꾸면 직원 로그인도 그 코드를 따른다
            self.assertEqual(client("POST", "/session", login_data(self.dodam, "E1001"))[0], 401)
            self.assertEqual(client("POST", "/session", {**login_data(self.dodam, "E1001"), "com_code": "D02"})[0], 200)

    def test_session_cookie_found_among_other_apps_cookies(self):
        with Client(self.vdf, {}).open("POST", "/session", login_data(self.vdf, "M20101")) as res:
            sid = res.headers["Set-Cookie"].split(";")[0]
        mixed = f'theme={{"dark":true}}; a=b c; x=a"b; {sid}'  # 같은 호스트 다른 포트 앱의 규칙 밖 쿠키
        self.assertEqual(Client(self.vdf, {})("GET", "/session", Cookie=mixed)[0], 200)

    def test_session_expires_after_30_minutes_of_inactivity(self):
        with patch("kit.auth.monotonic", return_value=100) as clock:
            client = staff_client(self.vdf, "P20101")
            clock.return_value = 1899
            self.assertEqual(client("GET", "/session")[0], 200)
            clock.return_value = 3699
            self.assertEqual(client("GET", "/session")[0], 401)

    def test_lock_and_password_reset_on_existing_accounts(self):
        vdf_admin = staff_client(self.vdf, "admin")
        dodam_admin = staff_client(self.dodam, "E0001")
        cases = (
            (self.vdf, "M20201", vdf_admin, "/master/admin/members", {"plant_code": "IC", "login": "M20201"}, self.vdf_master,
             "/internal/members/C01/IC/M20201", "/purchase/purchase-requests"),
            (self.dodam, "E1001", dodam_admin, "/master/sites/HQ/admin/employees", {"employee_id": "E1001"}, self.dodam_master,
             "/internal/employees/E1001", "/purchase/sites/IC/approval-requests"),
        )
        for base, user, admin, path, identity, master, lookup, work in cases:
            with self.subTest(user=user):
                active = staff_client(base, user)
                anon = Client(base, {})
                try:
                    status, changed = admin("PUT", path, {**identity, "locked": 1})
                    self.assertEqual((status, changed["locked"]), (200, 1))
                    self.assertEqual(master("GET", lookup)[1]["locked"], 1)
                    self.assertEqual(anon("POST", "/session", login_data(base, user))[0], 401)
                    self.assertEqual(active("GET", work)[0], 401)
                    if base == self.dodam:
                        self.assertEqual(master("GET", "/internal/permissions/IC/E1001/PUR_REQ/create")[0], 403)
                    else:
                        purchase = Client(os.environ["VDF_PURCHASE_URL"], {"X-Erp-User": "C01/IC/M20201"})
                        self.assertEqual(purchase("GET", "/purchase-requests")[0], 401)
                    status, changed = admin("PUT", path, {**identity, "locked": 0, "password": "Reset!2026"})
                    self.assertEqual(status, 200, changed)
                    for row in [changed, master("GET", lookup)[1], *admin("GET", path)[1]]:
                        self.assertTrue({"password", "password_hash", "api_key_hash"}.isdisjoint(row))
                    self.assertEqual(active("GET", "/session")[0], 401)
                    self.assertEqual(anon("POST", "/session", login_data(base, user))[0], 401)
                    self.assertEqual(anon("POST", "/session", login_data(base, user, "Reset!2026"))[0], 200)
                    integration = dodam_session(self.dodam_api, user, dodam_api_key(user)) if base == self.dodam else None
                    self.assertEqual(anon("GET", work)[0], 200)
                    if integration:
                        self.assertEqual(integration("GET", "/master/sites/IC/me")[0], 200)
                    self.assertEqual(admin("PUT", path, {**identity, "password": "Demo!2026"})[0], 200)
                    self.assertEqual(anon("GET", work)[0], 401, "비밀번호를 초기화하면 기존 직원 세션이 끊긴다")
                    if integration:
                        self.assertEqual(integration("GET", "/master/sites/IC/me")[0], 401, "도담 연동 세션도 끊긴다")
                finally:
                    self.assertEqual(admin("PUT", path, {**identity, "locked": 0, "password": "Demo!2026"})[0], 200)

    def test_dodam_only_head_office_admin_resets_or_locks_accounts(self):
        site_admin, head = staff_client(self.dodam, "E0002"), staff_client(self.dodam, "E0001")
        path = "/master/sites/IC/admin/employees"
        self.assertEqual(site_admin("PUT", path, {"employee_id": "E0003", "password": "Taken!2026"})[0], 403, "다른 사업장 관리자 비밀번호")
        self.assertEqual(site_admin("PUT", path, {"employee_id": "E0001", "locked": 1})[0], 403, "본사 관리자 잠금")
        self.assertEqual(site_admin("PUT", path, {"employee_id": "E1001", "dept": "생산팀", "locked": 0})[0], 200,
                         "기존 호출이 같은 잠금 값을 보내도 저장된다")
        self.assertEqual(head("PUT", "/master/sites/HQ/admin/employees", {"employee_id": "E0003", "password": "Demo!2026"})[0], 200)

    def test_dodam_employee_lock_is_checked_inside_write_transaction(self):
        from dodam.master import app as master

        site_admin = staff_client(self.dodam, "E0002")
        head = staff_client(self.dodam, "E0001")
        path = "/master/sites/IC"
        self.assertFalse(site_admin("GET", path + "/me")[1]["can_manage_employee_login"])
        self.assertTrue(head("GET", "/master/sites/HQ/me")[1]["can_manage_employee_login"])
        changes_login = master._changes_login

        def checked(c, emp, data):
            self.assertTrue(c.in_transaction)
            return changes_login(c, emp, data)

        with patch.object(master, "_changes_login", side_effect=checked) as guard:
            status, _ = site_admin("PUT", path + "/admin/employees", {"employee_id": "E1001", "locked": 0})
            self.assertEqual(status, 200)
            guard.assert_called_once()

    def test_staff_writes_need_json(self):
        for base, user, path in ((self.vdf, "M20101", "/purchase/purchase-requests"), (self.dodam, "E1001", "/purchase/sites/IC/approval-requests")):
            with self.subTest(user=user):
                client = staff_client(base, user)
                self.assertEqual(client("POST", path, {"reason": "x"}, Content_Type="text/plain")[0], 415)
                self.assertEqual(client("DELETE", "/session", Content_Type="text/plain")[0], 415)
                self.assertEqual(client("GET", "/session")[0], 200, "막힌 요청은 세션을 끝내지 않는다")
                self.assertEqual(Client(base, {})("POST", "/session", login_data(base, user), Content_Type="text/plain")[0], 415)

    def test_dodam_requester_buyer_and_quality_permissions(self):
        buyer = staff_client(self.dodam, "E2001")
        requester = staff_client(self.dodam, "E1001")
        quality = staff_client(self.dodam, "E3002")
        path = "/purchase/sites/IC/approval-requests"
        body = {"reason": "직원 세션 검증", "lines": [{"item_code": "SV-50", "qty": 1}]}
        self.assertEqual(buyer("POST", path, body, X_Emp_No="E1001")[0], 403)
        status, draft = requester("POST", path, body, X_Emp_No="E2001")
        self.assertEqual((status, draft["requested_by"]), (201, "E1001"))
        self.assertEqual(buyer("GET", path)[0], 200)
        self.assertEqual(buyer("GET", path + "/QP20261201001")[0], 200)
        material = staff_client(self.dodam, "E3001")
        for route in (path, path + "/QP20261201001", path + "?state=approved"):
            self.assertEqual(material("GET", route)[0], 403, f"자재는 청구품의를 못 읽는다: {route}")
        self.assertEqual(material("GET", "/purchase/sites/IC/approved-requests")[0], 404)
        self.assertEqual(quality("GET", "/purchase/sites/IC/purchase-orders")[0], 403)
        self.assertEqual(quality("GET", "/purchase/sites/IC/receipt-orders")[0], 200)

    def test_seed_roles_per_site(self):
        vdf_accounts = staff_client(self.vdf, "admin")("GET", "/master/accounts")[1]
        for company, plant in (("C01", "IC"), ("C01", "PT"), ("C01", "AS"), ("C02", "IC")):
            roles = {a["role"] for a in vdf_accounts if (a["company"], a["plant"]) == (company, plant)}
            self.assertTrue({"admin", "requester", "approver", "buyer"} <= roles)
        roles = {
            ("IC", "E1001"): "PUR_REQ:create/read MST:read",
            ("IC", "E2001"): "PUR_REQ:read PUR_ORD:create/read/close RFQ:create/read PRC_FIX:create/read MST:read RCV:read",
            ("IC", "E2002"): "PUR_REQ:read/approve/close PUR_ORD:read RFQ:read",
            ("IC", "E3001"): "RCV:create/read/post PUR_ORD:read",
            ("IC", "E3002"): "QC:create RCV:read",
            ("IC", "E0002"): "MST:read/manage",
            ("AS", "E9002"): "PUR_REQ:create/read MST:read",
            ("AS", "E9001"): "PUR_REQ:read PUR_ORD:create/read/close RFQ:create/read PRC_FIX:create/read MST:read RCV:read",
            ("AS", "E9003"): "PUR_REQ:read/approve/close PUR_ORD:read RFQ:read",
            ("AS", "E9004"): "RCV:create/read/post PUR_ORD:read",
            ("AS", "E0003"): "MST:read/manage",
        }
        for (site, emp), permissions in roles.items():
            with self.subTest(site=site, emp=emp):
                status, me = staff_client(self.dodam, emp)("GET", f"/master/sites/{site}/me")
                rules = [rule.split(":") for rule in permissions.split()]
                expected = {(menu, action) for menu, actions in rules for action in actions.split("/")}
                self.assertEqual(status, 200, me)
                self.assertEqual({(p["menu"], p["action"]) for p in me["permissions"]}, expected)

    def test_internal_password_and_oauth_grants(self):
        master = self.vdf_master
        login = "/internal/auth/password"
        expected = {"company": "C01", "plant": "IC", "login": "VENFIT_COMM", "role": "reader", "name": "연동조회"}
        status, comm = master("POST", login, {"login": "VENFIT_COMM", "password": "Comm!2026"})
        self.assertEqual((status, comm.pop("password_tag")), (200, master("GET", "/internal/members/C01/IC/VENFIT_COMM")[1]["password_tag"]))
        self.assertEqual(comm, expected)
        self.assertEqual(master("POST", login, {"login": "VENFIT_COMM", "password": "Demo!2026"})[0], 401)
        self.assertEqual(Client(self.vdf, {})("POST", "/session", login_data(self.vdf, "VENFIT_COMM", "Comm!2026"))[0], 401)

        path = "/internal/oauth/grants"
        form = {"login": "P20101", "client_id": "auth-test", "scope": "read"}
        password_tag = master("POST", login, {"login": "P20101", "password": "Demo!2026"})[1]["password_tag"]
        st, created = master("POST", path, {**form, "password_tag": password_tag})
        self.assertEqual(st, 201, created)
        self.assertEqual(master("POST", path, {**form, "login": "missing", "password_tag": password_tag})[0], 401)
        key = created["grant_id"]
        own = {**form, "grant_id": key, "company": "C01", "plant": "IC", "revoked": False}
        self.assertEqual(master("GET", f"{path}/missing")[0], 404)
        self.assertEqual(master("GET", path)[0], 400)
        listed = next(g for g in master("GET", path + "?login=P20101")[1] if g["grant_id"] == key)
        created = listed.pop("created_at")
        expires = listed["expires_at"]
        own["expires_at"] = expires
        self.assertEqual(listed, own)
        self.assertEqual(master("GET", f"{path}/{key}"), (200, own))
        self.assertEqual(date.fromisoformat(expires[:10]) - date.fromisoformat(created[:10]), timedelta(days=30), "refresh 토큰 30일")
        other = staff_client(self.vdf, "M20101")
        self.assertNotIn(key, [g["grant_id"] for g in other("GET", "/session/grants?login=P20101")[1]])
        self.assertEqual(other("DELETE", f"/session/grants/{key}?login=P20101")[0], 404)
        park = staff_client(self.vdf, "P20101")
        self.assertIn(listed | {"created_at": created, "expires_at": expires}, park("GET", "/session/grants")[1])
        self.assertEqual(park("DELETE", f"/session/grants/{key}")[0], 204)
        self.assertEqual(master("GET", f"{path}/{key}"), (200, {**own, "revoked": True}))

    def test_internal_dodam_password_and_api_key_rotation(self):
        master = self.dodam_master
        password = "/internal/auth/password"
        key_path = "/internal/auth/api-key"
        status, account = master("POST", password, {"emp_no": "E1001", "password": "Demo!2026"})
        self.assertEqual((status, account.pop("password_tag")), (200, master("GET", "/internal/employees/E1001")[1]["password_tag"]))
        self.assertEqual(account, {"emp_no": "E1001", "name": "정생산", "dept": "생산팀"})
        self.assertEqual(master("POST", password, {"emp_no": "E0900", "password": "Demo!2026"})[0], 401)
        status, account = master("POST", key_path, {"user_id": "E0900", "api_cert_key": "E0900-DEMO-KEY"})
        self.assertEqual((status, account["emp_no"], account["version"]), (200, "E0900", 1))
        self.assertEqual(master("GET", "/internal/employees/unknown")[0], 404)
        self.assertEqual(master("POST", key_path + "/unknown")[0], 404)
        user = "E1001"
        st, account = master("GET", f"/internal/employees/{user}")
        self.assertEqual((st, set(account)), (200, {"emp_no", "name", "dept", "locked", "api_key_version", "password_tag"}))
        self.assertEqual(master("POST", key_path, {"user_id": user, "api_cert_key": "wrong"})[0], 401)
        st, first = master("POST", f"{key_path}/{user}")
        self.assertEqual((st, first["version"]), (200, account["api_key_version"] + 1))
        self.assertEqual(master("POST", key_path, {"user_id": user, "api_cert_key": first["api_cert_key"]}),
                         (200, {"emp_no": user, "version": first["version"], "password_tag": account["password_tag"]}))
        self.assertEqual(Client(self.dodam, {})("POST", "/session/api-key")[0], 401)
        employee = staff_client(self.dodam, user)
        st, second = employee("POST", "/session/api-key", {"emp_no": "E0900"}, X_Emp_No="E0900")
        self.assertEqual((st, second["version"]), (200, first["version"] + 1))
        self.assertEqual(master("POST", key_path, {"user_id": user, "api_cert_key": first["api_cert_key"]})[0], 401)
        form = {"user_id": user, "api_cert_key": second["api_cert_key"]}
        self.assertEqual(master("POST", key_path, form),
                         (200, {"emp_no": user, "version": second["version"], "password_tag": account["password_tag"]}))
        admin = staff_client(self.dodam, "E0001")
        admin_path = "/master/sites/HQ/admin/employees"
        try:
            self.assertEqual(admin("PUT", admin_path, {"employee_id": user, "locked": 1})[0], 200)
            self.assertEqual(master("POST", key_path, form)[0], 401)
        finally:
            self.assertEqual(admin("PUT", admin_path, {"employee_id": user, "locked": 0})[0], 200)
