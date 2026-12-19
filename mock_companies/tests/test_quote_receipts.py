"""양사 외부 견적 등록과 접수 결과를 게이트웨이로 검증한다."""

import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from tests.support import Client, later, start


class QuoteReceiptsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.data = env["data"]
        cls.vdf_headers = {"X-Api-Key": "vdf-demo-key", "X-Erp-User": "C01/IC/park"}
        cls.dodam_headers = {"Authorization": "Bearer dodam-demo-token", "X-Emp-No": "E2001"}
        cls.vdf = Client(env["vdf"], cls.vdf_headers)
        cls.dodam = Client(env["dodam"], cls.dodam_headers)
        cls.vdf_staff = Client(env["vdf_web"], {})
        cls.dodam_staff = Client(env["dodam_web"], {})

        status, pr = cls.vdf("POST", "/purchase/purchase-requests",
                             {"need_by": later(), "reason": "견적 접수 시험", "lines": [
                                 {"item_code": "MAT-100101", "qty": 10}, {"item_code": "MAT-100102", "qty": 20}]},
                             X_Erp_User="C01/IC/kim")
        if status != 201:
            raise AssertionError(pr)
        cls.vdf_pr = f"/purchase/purchase-requests/{pr['request_key']}"
        for action, user in (("review", "jung"), ("approve", "choi")):
            status, result = cls.vdf_staff("POST", f"{cls.vdf_pr}/{action}", {}, X_Erp_User=f"C01/IC/{user}")
            if status != 200:
                raise AssertionError(result)

        status, req = cls.dodam("POST", "/purchase/sites/IC/approval-requests",
                                {"reason": "견적 접수 시험", "submit": True, "lines": [
                                    {"item_code": "SV-50", "qty": 10}, {"item_code": "FG-50", "qty": 20}]}, X_Emp_No="E1001")
        if status != 201:
            raise AssertionError(req)
        cls.dodam_req = f"/purchase/sites/IC/approval-requests/{req['request_no']}"
        status, result = cls.dodam_staff("POST", f"{cls.dodam_req}/approve", {}, X_Emp_No="E2002")
        if status != 200:
            raise AssertionError(result)

    def companies(self):
        yield "vdf", self.vdf, self.vdf_pr, "/purchase/integration-documents/quote", {"supplier": "V01"}, "unit_minor"
        yield "dodam", self.dodam, self.dodam_req, "/purchase/sites/IC/integration-documents/quote", {"vendor_code": "V100"}, "unit_price_minor"

    def body(self, ref, vendor, **extra):
        return {"external_ref": ref, **vendor, "source_ref": "docs/quotation.pdf",
                "lines": [{"request_line": 1, "offered_qty_milli": 10_000, "quoted_total_minor": 8_890, "lead_days": 3},
                          {"request_line": 2, "offered_qty_milli": 20_000, "quoted_total_minor": 15_430, "delivery_on": later()}],
                **extra}

    def counts(self, company):
        with closing(sqlite3.connect(self.data / f"{company}.purchase.sqlite3")) as db:
            if company == "vdf":
                tables = ("vendor_offer", "rfq", "purchase_order WHERE state='purchase'")
            else:
                tables = ("rfq_response", "rfq", "purchase_order WHERE order_state='issued'")
            return tuple(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables)

    def test_accept_recover_and_replay(self):
        for company, api, request, results, vendor, unit in self.companies():
            with self.subTest(company=company):
                initial = self.counts(company)
                if company == "vdf":
                    with closing(sqlite3.connect(self.data / "vdf.mail.sqlite3")) as db:
                        mail_before = db.execute("SELECT count(*) FROM mail_attempt").fetchone()[0]
                body = self.body("test-first", vendor, currency="USD")
                status, _ = api("POST", request + "/quotes", body)  # 호출자가 등록 응답 본문을 잃은 경우
                self.assertEqual(status, 201, api("GET", results + "/test-first"))
                status, receipt = api("GET", results + "/test-first")
                self.assertEqual(status, 200, receipt)
                self.assertEqual(receipt["status"], "accepted")
                self.assertEqual(receipt["currency"], "USD")
                self.assertEqual(receipt["revision"], 1)
                self.assertEqual(receipt["source_ref"], body["source_ref"])
                self.assertEqual([line["basis_qty_milli"] for line in receipt["lines"]], [10_000, 20_000])
                self.assertEqual([line["erp_line_ref"] for line in receipt["lines"]], [1, 2])
                self.assertEqual(receipt["lines"][0]["quoted_total_minor"], 8_890)
                self.assertEqual(receipt["lines"][0]["lead_days"], 3)
                self.assertIsNone(receipt["lines"][0][unit])
                self.assertIsNone(receipt["lines"][0]["delivery_on"])
                self.assertEqual(api("POST", request + "/quotes", {**body, "lines": list(reversed(body["lines"]))}), (200, receipt))
                self.assertEqual(api("POST", request + "/quotes", {**body, "currency": "KRW"})[1]["error"]["code"],
                                 "EXTERNAL_REF_CONFLICT")
                self.assertEqual(self.counts(company), (initial[0] + 1, initial[1] + 1, initial[2]))
                if company == "vdf":
                    with closing(sqlite3.connect(self.data / "vdf.mail.sqlite3")) as db:
                        self.assertEqual(db.execute("SELECT count(*) FROM mail_attempt").fetchone()[0], mail_before)

    def test_vendor_results_and_atomic_rejection(self):
        for company, api, request, results, vendor, _ in self.companies():
            with self.subTest(company=company):
                self.assertEqual(api("POST", request + "/quotes", self.body("test-a", vendor))[0], 201)
                initial = self.counts(company)
                other = {"supplier": "V02"} if company == "vdf" else {"vendor_code": "V200"}
                body = self.body("test-b", other)
                body["lines"][1]["request_line"] = 99
                st, rejected = api("POST", request + "/quotes", body)
                self.assertEqual((st, rejected["error"]["code"], rejected["error"]["request_line"]), (422, "REQUEST_LINE_NOT_FOUND", 99))
                self.assertEqual(self.counts(company), initial)
                self.assertEqual(api("GET", results + "/test-b"), (200, rejected))
                self.assertEqual(api("POST", request + "/quotes", body), (422, rejected))
                self.assertEqual(api("GET", results + "/test-a")[1]["status"], "accepted")
                bad = self.body("test-invalid", vendor)
                bad["lines"][0]["offered_qty_milli"] = 1.25
                self.assertEqual(api("POST", request + "/quotes", bad)[0], 400)
                self.assertEqual(api("GET", results + "/test-invalid")[0], 404)
                missing_vendor = {next(iter(vendor)): "UNKNOWN"}
                self.assertEqual(api("POST", request + "/quotes", self.body("test-no-vendor", missing_vendor))[0], 422)
                self.assertEqual(api("GET", results + "/test-no-vendor")[1]["status"], "rejected")
                self.assertEqual(self.counts(company), initial)

    def test_revisions_and_concurrent_conflict(self):
        for company, api, request, results, vendor, _ in self.companies():
            with self.subTest(company=company):
                status, first = api("POST", request + "/quotes", self.body("test-r1", vendor))
                self.assertEqual(status, 201, first)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    pending = []
                    for ref in ("test-r2a", "test-r2b"):
                        body = self.body(ref, vendor, previous_external_ref="test-r1")
                        body["lines"][0]["quoted_total_minor"] = 7_500
                        pending.append(pool.submit(api, "POST", request + "/quotes", body))
                    responses = sorted((job.result() for job in pending), key=lambda pair: pair[0])
                self.assertEqual([status for status, _ in responses], [201, 409], responses)
                self.assertEqual(responses[1][1]["error"]["code"], "QUOTE_VERSION_CONFLICT")
                self.assertEqual(responses[0][1]["lines"][0]["quoted_total_minor"], 7_500)
                self.assertNotEqual(first["erp_registration_no"], responses[0][1]["erp_registration_no"])
                self.assertEqual(api("GET", results + "/test-r1"), (200, first))

    def test_concurrent_replay_stores_one_quote(self):
        for company, api, request, _, vendor, _ in self.companies():
            with self.subTest(company=company):
                initial = self.counts(company)
                body = self.body("test-concurrent", vendor)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    jobs = [pool.submit(api, "POST", request + "/quotes", value)
                            for value in (body, {**body, "currency": "KRW"})]
                    responses = sorted((job.result() for job in jobs), key=lambda pair: pair[0])
                self.assertEqual([status for status, _ in responses], [200, 201], responses)
                self.assertEqual(responses[0][1], responses[1][1])
                self.assertEqual(self.counts(company), (initial[0] + 1, initial[1] + 1, initial[2]))

    def test_request_state_is_checked_and_rejection_is_queryable(self):
        status, pr = self.vdf("POST", "/purchase/purchase-requests", {
            "need_by": later(), "reason": "미승인 접수 시험", "lines": [{"item_code": "MAT-100101", "qty": 10}]
        }, X_Erp_User="C01/IC/kim")
        self.assertEqual(status, 201, pr)
        st, rejected = self.vdf("POST", f"/purchase/purchase-requests/{pr['request_key']}/quotes",
                                self.body("test-vdf-unapproved", {"supplier": "V01"}))
        self.assertEqual((st, rejected["error"]["code"]), (422, "REQUEST_NOT_APPROVED"))
        self.assertEqual(self.vdf("GET", "/purchase/integration-documents/quote/test-vdf-unapproved"), (200, rejected))

        status, req = self.dodam("POST", "/purchase/sites/IC/approval-requests", {
            "reason": "종결 접수 시험", "submit": True, "lines": [{"item_code": "SV-50", "qty": 10}]
        }, X_Emp_No="E1001")
        self.assertEqual(status, 201, req)
        request = f"/purchase/sites/IC/approval-requests/{req['request_no']}"
        self.assertEqual(self.dodam_staff("POST", request + "/approve", {}, X_Emp_No="E2002")[0], 200)
        self.assertEqual(self.dodam_staff("POST", request + "/close", {"reason": "접수 종료"}, X_Emp_No="E2002")[0], 200)
        st, rejected = self.dodam("POST", request + "/quotes", self.body("test-dodam-closed", {"vendor_code": "V100"}))
        self.assertEqual((st, rejected["error"]["code"]), (422, "REQUEST_CLOSED"))
        self.assertEqual(self.dodam("GET", "/purchase/sites/IC/integration-documents/quote/test-dodam-closed"), (200, rejected))

    def test_scope(self):
        for company, api, request, results, vendor, _ in self.companies():
            with self.subTest(company=company):
                self.assertEqual(api("POST", request + "/quotes", self.body("test-scope", vendor))[0], 201)
                if company == "vdf":
                    self.assertEqual(api("GET", results + "/test-scope", X_Erp_User="C01/PT/lee")[0], 404)
                    self.assertEqual(api("GET", results + "/test-scope", X_Erp_User="C01/IC/kim")[0], 403)
                else:
                    self.assertEqual(api("GET", results + "/test-scope", X_Emp_No="E9001")[0], 403)
                    self.assertEqual(api("GET", results.replace("/IC/", "/AS/") + "/test-scope", X_Emp_No="E9001")[0], 404)
