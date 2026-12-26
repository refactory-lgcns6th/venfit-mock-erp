"""빈 ERP에서 관리자가 기준정보를 등록하고, 그 기준정보로 업무(구매요청 → 승인 → 발주)가 도는지 확인한다.

Ven:Fit 계약은 그대로다: 기준정보 관리 경로는 게이트웨이에서 404.
"""
import os
import tempfile
import unittest
from pathlib import Path

from tests.support import Client, ROOT, StaffClients, dodam_client, staff_client, start, vdf_client
from kit.auth import verify_secret
from kit.web import Store


class EmptyStartTest(unittest.TestCase):
    def test_new_erp_has_only_company_and_admin(self):
        for company, counts, admin in (("vdf", {"company": 1, "member": 1, "item": 0, "supplier": 0}, "SELECT password_hash FROM member"),
                                       ("dodam", {"site": 1, "employee": 1, "item": 0, "vendor": 0}, "SELECT password_hash FROM employee")):
            os.environ["MOCK_ERP_EMPTY_DB"] = str(Path(tempfile.mkdtemp()) / f"{company}.sqlite3")
            store = Store("MOCK_ERP_EMPTY_DB", ROOT / company / "master", "unused.sqlite3", "MOCK_ERP_NO_DEMO")
            store.init()
            with store.read() as c:
                got = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in counts}
                stored = c.execute(admin).fetchone()[0]
            self.assertEqual(got, counts, company)
            self.assertTrue(verify_secret("Demo!2026", stored), "시연 없이 만든 ERP도 본사 관리자로 로그인할 수 있다")

    def test_new_erp_has_mail_templates(self):
        """Odoo처럼 견적요청·발주서 메일 템플릿은 빈 ERP에도 있다."""
        os.environ["MOCK_ERP_EMPTY_DB"] = str(Path(tempfile.mkdtemp()) / "mail.sqlite3")
        store = Store("MOCK_ERP_EMPTY_DB", ROOT / "vdf" / "mail", "unused.sqlite3", "MOCK_ERP_NO_DEMO")
        store.init()
        with store.read() as c:
            self.assertEqual([r[0] for r in c.execute("SELECT id FROM mail_template ORDER BY id")], ["PO", "RFQ"])


class StaffScreenAndDemoTest(unittest.TestCase):
    def test_web_serves_screen_and_demo_has_about_20_rows(self):
        env = start()
        vdf, dodam = staff_client(env["vdf_web"], "admin"), staff_client(env["dodam_web"], "E0001")
        for client, title in ((vdf, "VDF디스플레이 ERP"), (dodam, "도담푸드 ERP")):
            with client.opener.open(client.base.rsplit("/", 1)[0] + "/", timeout=10) as r:
                self.assertEqual(r.headers.get_content_type(), "text/html")
                self.assertIn(f"<title>{title}</title>", r.read().decode("utf-8"))
        for path in ("/master/admin/items", "/master/admin/suppliers"):
            self.assertGreaterEqual(len(vdf("GET", path)[1]), 20, path)
        for path in ("/master/sites/HQ/admin/items", "/master/sites/HQ/admin/vendors"):
            self.assertGreaterEqual(len(dodam("GET", path)[1]), 20, path)
        st, prs = staff_client(env["vdf_web"], "P20101")("GET", "/purchase/purchase-requests")
        self.assertGreaterEqual(len(prs), 15)
        ic = staff_client(env["dodam_web"], "E1001")("GET", "/purchase/sites/IC/approval-requests")[1]
        self.assertGreaterEqual(len(ic), 14)


class VdfMasterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.web = StaffClients(env["vdf_web"])
        cls.api = vdf_client(env["vdf"], "P20101")

    def admin(self, entity, body):
        return self.web["admin"]("PUT", f"/master/admin/{entity}", body)

    def test_admin_registers_master_data_then_purchase_works(self):
        for entity, body in (
            ("plants", {"code": "GS", "name": "군산", "ship_to": "군산 공장 자재창고"}),
            ("departments", {"plant_code": "GS", "code": "MNT", "name": "보전팀"}),
            ("departments", {"plant_code": "GS", "code": "PUR", "name": "구매팀"}),
            ("members", {"plant_code": "GS", "login": "gs_jung", "dept_code": "MNT", "role": "requester", "name": "정보전", "password": "Demo!2026"}),
            ("members", {"plant_code": "GS", "login": "yoon", "dept_code": "PUR", "role": "buyer", "name": "윤구매", "password": "Demo!2026"}),
            ("members", {"plant_code": "GS", "login": "gs_oh", "dept_code": "PUR", "role": "approver", "name": "오승인", "password": "Demo!2026"}),
            ("members", {"plant_code": "GS", "login": "ko", "dept_code": "MNT", "role": "approver", "name": "고보전", "password": "Demo!2026"}),
            ("units", {"code": "SET", "label_ko": "세트"}),
            ("items", {"code": "PUMP-50", "name": "원심 펌프", "specification": "50A", "uom_code": "SET"}),
            ("suppliers", {"code": "V09", "name": "새한펌프", "active": True, "tax_number": "0000001909"}),
            ("contacts", {"vendor": "V09", "code": "S1", "name": "새한 영업", "email": "sales@saehan.example"}),
            ("prices", {"vendor": "V09", "item_code": "PUMP-50", "valid_from": "2026-01-01", "currency": "KRW",
                        "minimum_qty_milli": 1000, "unit_minor": 450000, "lead_days": 7}),
            ("prices", {"vendor": "V09", "item_code": "PUMP-50", "valid_from": "2026-01-01", "currency": "USD",
                        "minimum_qty_milli": 1000, "unit_minor": 12345, "lead_days": 7}),
        ):
            self.assertEqual(self.admin(entity, body)[0], 200, f"{entity} {body}")

        # 고치기: 보낸 열만 바뀐다
        st, it = self.admin("items", {"code": "PUMP-50", "specification": "50A, 주철"})
        self.assertEqual((it["name"], it["specification"]), ("원심 펌프", "50A, 주철"))
        # 없는 부서를 가리키면 원인을 알려 준다
        st, err = self.admin("members", {"plant_code": "GS", "login": "x", "dept_code": "NOPE", "role": "buyer", "name": "x"})
        self.assertEqual(st, 409)
        self.assertIn("먼저 등록", err["error"]["message"])
        self.assertEqual(self.web["P20101"]("PUT", "/master/admin/items", {"code": "X"})[0], 403, "관리자만")
        self.assertIn("gs_jung", [a["login"] for a in self.web["admin"]("GET", "/master/accounts")[1]])
        for m, p in (("PUT", "/master/admin/items"), ("GET", "/master/admin/items"), ("GET", "/master/accounts")):
            self.assertEqual(self.api(m, p, {} if m == "PUT" else None)[0], 404, f"게이트웨이 밖: {m} {p}")

        # 외부 SAP형 등록에서 새 사람·품목을 사용한다.
        from tests.test_vdf_sap import ODATA, PR_HEADER, pr_body, filtered
        from vdf.common import doc_id

        gateway = self.api.base.removesuffix("/api")
        requester = vdf_client(gateway, "gs_jung")
        status, response = requester("POST", PR_HEADER, pr_body("gs-pump", materials=(("PUMP-50", "SET"),)))
        self.assertEqual(status, 201, response)
        key = f"PR-{doc_id('PR', response['d']['PurchaseRequisition'])}"
        self.assertEqual(self.web["ko"]("POST", f"/purchase/purchase-requests/{key}/review", {})[0], 200)
        st, pr = self.web["gs_oh"]("POST", f"/purchase/purchase-requests/{key}/approve", {})
        self.assertEqual((st, pr["status"]["code"], pr["lines"][0]["uom_label"]), (200, "30", "세트"))
        api = vdf_client(gateway, "yoon")
        st, prices = api("GET", filtered(ODATA + "/API_INFORECORD_PROCESS_SRV/A_PurchasingInfoRecord", Material="PUMP-50"))
        self.assertEqual((st, [p["Supplier"] for p in prices["d"]["results"]]), (200, ["V09"]))
        info = prices["d"]["results"][0]["PurchasingInfoRecord"]
        st, conditions = api("GET", filtered(ODATA + "/ZMOCK_PROCUREMENT_SRV/A_PurchasingPriceCondition", PurchasingInfoRecord=info))
        self.assertEqual((st, {row["Currency"]: row["UnitPrice"] for row in conditions["d"]["results"]}),
                         (200, {"KRW": "450000", "USD": "123.45"}))


class DodamMasterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.web = StaffClients(env["dodam_web"])
        cls.gateway = env["dodam"]

    def admin(self, m, entity, body=None, q=""):
        return self.web["E0001"](m, f"/master/sites/HQ/admin/{entity}{q}", body)

    def test_admin_registers_master_data_then_purchase_works(self):
        grants = [("E5001", "PUR_REQ", a) for a in ("create", "read")] + [("E5002", "PUR_REQ", a) for a in ("read", "approve")] \
            + [("E5002", "PUR_ORD", a) for a in ("create", "read")]
        for entity, body in (
            ("sites", {"site_code": "GH", "name": "김해 3공장"}),
            ("policies", {"site_code": "GH", "policy_version": 1, "advice_required": 0, "inspection_required": 0}),
            ("employees", {"employee_id": "E5001", "name": "김포장", "dept": "포장팀"}),
            ("employees", {"employee_id": "E5002", "name": "이구매", "dept": "구매팀", "password": "Demo!2026"}),
            *[("permissions", {"site_code": "GH", "employee_id": e, "menu_code": m, "action_code": a}) for e, m, a in grants],
            ("items", {"item_code": "PK-10", "name": "포장 필름", "spec": "10㎛, 500mm", "uom_code": "RL"}),
            ("vendors", {"vendor_code": "V300", "name": "한빛포장", "biz_no": "000-00-00003"}),
            ("prices", {"price_id": "P-PK10-V300", "item_code": "PK-10", "vendor_code": "V300", "currency": "KRW",
                        "unit_price_minor": 12000, "valid_from": "2026-01-01"}),
        ):
            self.assertEqual(self.admin("PUT", entity, body)[0], 200, f"{entity} {body}")

        self.assertEqual(self.admin("PUT", "policies", {"site_code": "GH", "policy_version": 1, "advice_required": 1, "inspection_required": 1})[0], 409,
                         "구매 단계 설정은 고치지 않고 새 버전을 만든다")
        self.assertEqual(self.admin("DELETE", "items", q="?item_code=PK-10")[0], 405, "기준정보는 지우지 않는다")
        self.assertEqual(self.web["E2001"]("GET", "/master/sites/IC/admin/items")[0], 403, "MST/manage 권한이 있어야 한다")
        self.assertIn("GH", next(e for e in self.web["E0001"]("GET", "/master/accounts")[1]["employees"] if e["employee_id"] == "E5001")["sites"])
        for m, p in (("PUT", "/master/sites/HQ/admin/items"), ("GET", "/master/accounts")):
            self.assertEqual(dodam_client(self.gateway, "E0001")(m, p, {} if m == "PUT" else None)[0], 404, f"게이트웨이 밖: {m} {p}")

        # 새 사업장·사번·품목·단가로 청구품의 → 승인 → 발주
        st, r = dodam_client(self.gateway, "E5001")("POST", "/purchase/sites/GH/approval-requests", {"reason": "포장재", "need_by": "2026-12-28", "lines": [{"item_code": "PK-10", "qty": 30}], "submit": True})
        self.assertEqual(st, 201, r)
        no = r["request_no"]
        self.assertEqual(self.web["E5002"]("POST", f"/purchase/sites/GH/approval-requests/{no}/approve", {})[0], 200)
        st, po = self.web["E5002"]("POST", "/purchase/sites/GH/purchase-orders", {"vendor_code": "V300", "lines": [
            {"source_request": no, "source_line": 1, "qty": 30, "price_basis": "vendor", "price_id": "P-PK10-V300"}]})
        self.assertEqual((st, po.get("supply_amount_minor")), (201, 360000), po)

        # 한 사업장 관리자는 다른 사업장의 권한을 줄 수 없다 (그 사업장 관리자나 본사 관리자만)
        self.assertEqual(self.admin("PUT", "permissions", {"site_code": "GH", "employee_id": "E5002", "menu_code": "MST", "action_code": "manage"})[0], 200)
        gh = lambda body: self.web["E5002"]("PUT", "/master/sites/GH/admin/permissions", body)
        self.assertEqual(gh({"site_code": "IC", "employee_id": "E5002", "menu_code": "PUR_ORD", "action_code": "create"})[0], 403)
        self.assertEqual(gh({"site_code": "GH", "employee_id": "E5001", "menu_code": "PUR_REQ", "action_code": "read"})[0], 200)

        # 권한 회수
        self.assertEqual(self.admin("DELETE", "permissions", q="?site_code=GH&employee_id=E5001&menu_code=PUR_REQ&action_code=create")[0], 200)
        self.assertEqual(dodam_client(self.gateway, "E5001")("POST", "/purchase/sites/GH/approval-requests", {"reason": "x", "lines": [{"item_code": "PK-10", "qty": 1}]})[0], 403)


if __name__ == "__main__":
    unittest.main()
