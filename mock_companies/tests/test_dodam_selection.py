"""도담 단가확정(#68): Ven:Fit 선정 기록, 재호출·중복·정정, 문서 전체 거절과 접수 조회, 발주 0건, 발주등록 불러오기, 직원 단가확정."""

import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from tests.support import Client, later, start

RESULTS = "/purchase/sites/IC/integration-documents/selection/"


class DodamSelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.data = env["data"]
        cls.api = Client(env["dodam"], {"Authorization": "Bearer dodam-demo-token", "X-Emp-No": "E2001"})
        cls.staff = Client(env["dodam_web"], {})

    def request(self, tag: str, quotes: bool = True) -> str:
        """승인된 청구품의(1 CL-50 10개, 2 FG-50 20개)와 외부 견적 V100(두 행)·V200(1행만). 반환: 품의 경로."""
        st, r = self.api("POST", "/purchase/sites/IC/approval-requests", {"reason": "단가확정 시험", "submit": True, "lines": [
            {"item_code": "CL-50", "qty": 10}, {"item_code": "FG-50", "qty": 20}]}, X_Emp_No="E1001")
        self.assertEqual(st, 201, r)
        path = f"/purchase/sites/IC/approval-requests/{r['request_no']}"
        self.assertEqual(self.staff("POST", path + "/approve", {}, X_Emp_No="E2002")[0], 200)
        for vendor, unit, lines in (("V100", 9_000, (1, 2)), ("V200", 8_800, (1,))) if quotes else ():
            st, q = self.api("POST", path + "/quotes", {"external_ref": f"{tag}-q-{vendor}", "vendor_code": vendor, "quote_no": f"Q-{vendor}", "valid_till": later(30),
                                                        "lines": [{"request_line": n, "offered_qty_milli": 10_000 * n, "quoted_total_minor": unit * 10 * n,
                                                                   "unit_price_minor": unit, "delivery_on": later(10)} for n in lines]})
            self.assertEqual(st, 201, q)
        return path

    def select(self, path, ref, vendor, quote, *lines, corrects=None):
        body = {"external_ref": ref, "vendor_code": vendor, "lines": [{"request_line": n, "quote_external_ref": quote, "reason": f"{vendor} 납기·단가 충족"} for n in lines]}
        return self.api("POST", path + (f"/selections/{corrects}/corrections" if corrects else "/selections"), body)

    def current(self, path):
        return [(x["request_line"], x["selection_no"], x["vendor_code"]) for x in self.api("GET", path)[1]["selections"]]

    def orders(self):
        with closing(sqlite3.connect(self.data / "dodam.purchase.sqlite3")) as db:
            return db.execute("SELECT count(*) FROM purchase_order").fetchone()[0]

    def test_register_replay_and_selected_line(self):
        path, before = self.request("t1"), self.orders()
        st, sel = self.select(path, "t1-s1", "V100", "t1-q-V100", 1)
        self.assertEqual(st, 201, sel)
        self.assertRegex(sel["erp_registration_no"], r"^PF\d{11}$")
        line = sel["lines"][0]
        self.assertEqual((sel["status"], sel["document_type"], line["request_line"], line["vendor_code"], line["quote_external_ref"], line["unit_price_minor"],
                          line["currency"], line["reason"], line["superseded_at"]), ("accepted", "selection", 1, "V100", "t1-q-V100", 9_000, "KRW", "V100 납기·단가 충족", None))
        self.assertEqual(self.api("GET", RESULTS + "t1-s1"), (200, sel), "응답을 잃어도 외부 참조로 결과를 찾는다")
        self.assertEqual(self.select(path, "t1-s1", "V100", "t1-q-V100", 1), (200, sel), "같은 참조·같은 내용은 처음 결과")
        st, err = self.api("POST", path + "/selections", {"external_ref": "t1-s1", "vendor_code": "V100",
                                                          "lines": [{"request_line": 1, "quote_external_ref": "t1-q-V100", "reason": "사유 변경"}]})
        self.assertEqual((st, err["error"]["code"]), (409, "EXTERNAL_REF_CONFLICT"))

        st, rejected = self.select(path, "t1-s2", "V200", "t1-q-V200", 1)
        self.assertEqual((st, rejected["error"]["code"], rejected["error"]["request_line"], rejected["error"]["selection_no"]),
                         (409, "SELECTION_EXISTS", 1, sel["erp_registration_no"]), "이미 확정된 행에 새 일반 등록")
        self.assertEqual(self.api("GET", RESULTS + "t1-s2"), (200, rejected))
        self.assertEqual(self.select(path, "t1-s2", "V200", "t1-q-V200", 1), (409, rejected))
        self.assertEqual(self.current(path), [(1, sel["erp_registration_no"], "V100")])
        self.assertEqual(self.orders(), before, "단가확정은 발주를 만들지 않는다")

    def test_correction_keeps_history(self):
        path, before = self.request("t2"), self.orders()
        st, first = self.select(path, "t2-s1", "V100", "t2-q-V100", 1, 2)
        self.assertEqual(st, 201, first)
        old = first["erp_registration_no"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(self.select, path, ref, "V200", "t2-q-V200", 1, corrects=old) for ref in ("t2-c1", "t2-c2")]
            responses = sorted((job.result() for job in jobs), key=lambda pair: pair[0])
        self.assertEqual([st for st, _ in responses], [201, 409], responses)
        fixed, lost = responses[0][1], responses[1][1]
        self.assertEqual(lost["error"]["code"], "SELECTION_SUPERSEDED", "동시 정정은 한 건만 적용")
        self.assertEqual(self.api("GET", RESULTS + lost["external_ref"]), (200, lost))
        self.assertEqual((fixed["lines"][0]["vendor_code"], fixed["lines"][0]["replaces"]), ("V200", old))
        st, history = self.api("GET", RESULTS + "t2-s1")
        self.assertEqual([(x["request_line"], x["superseded_at"] is not None) for x in history["lines"]], [(1, True), (2, False)], "이전 확정은 원래 참조로 남는다")
        self.assertEqual(self.current(path), [(1, fixed["erp_registration_no"], "V200"), (2, old, "V100")])
        self.assertEqual(self.select(path, "t2-c3", "V100", "t2-q-V100", 1, corrects="PF00000000999")[0], 404)
        self.assertEqual(self.api("GET", RESULTS + "t2-c3")[0], 404, "경로 대상이 없으면 접수 기록도 없다")
        self.assertEqual(self.orders(), before, "정정도 발주를 만들지 않는다")

    def test_whole_document_rejection_and_format(self):
        path, before = self.request("t3"), self.orders()
        st, rejected = self.select(path, "t3-s1", "V200", "t3-q-V200", 1, 2)
        self.assertEqual((st, rejected["error"]["code"], rejected["error"]["request_line"]), (422, "QUOTE_LINE_NOT_FOUND", 2), "V200 견적에 2행이 없다")
        self.assertEqual(self.api("GET", RESULTS + "t3-s1"), (200, rejected))
        self.assertEqual(self.current(path), [], "한 행이 거절되면 문서 전체를 저장하지 않는다")
        self.assertEqual(self.select(path, "t3-s2", "V200", "t3-q-V100", 1)[1]["error"]["code"], "QUOTE_LINE_NOT_FOUND", "다른 거래처 견적")
        for bad in ({"external_ref": "bad ref"}, {"vendor_code": ["V100"]}, {"lines": ["x"]}, {"lines": []},
                    {"lines": [{"request_line": "1", "quote_external_ref": "t3-q-V100", "reason": "x"}]},
                    {"lines": [{"request_line": 1, "quote_external_ref": "t3-q-V100", "reason": " "}]},
                    {"lines": [{"request_line": 1, "quote_external_ref": "t3-q-V100", "reason": "x"}] * 2}):
            st, err = self.api("POST", path + "/selections", {"external_ref": "t3-bad", "vendor_code": "V100", **bad})
            self.assertEqual(st, 400, (bad, err))
        self.assertEqual(self.api("GET", RESULTS + "t3-bad")[0], 404, "형식 오류는 접수 기록을 남기지 않는다")
        self.assertEqual(self.api("POST", path + "/selections", {}, X_Emp_No="E1001")[0], 403, "단가확정 권한 없음")
        self.assertEqual(self.api("GET", RESULTS + "t3-s1", X_Emp_No="E9001")[0], 403, "다른 사업장 사번")
        self.assertEqual(self.staff("POST", path + "/close", {"reason": "시험 종결"}, X_Emp_No="E2002")[0], 200)
        st, closed = self.select(path, "t3-s3", "V100", "t3-q-V100", 1)
        self.assertEqual((st, closed["error"]["code"]), (422, "REQUEST_CLOSED"))
        self.assertEqual(self.orders(), before)

    def test_order_loads_confirmed_selection(self):
        """발주등록 [단가확정 불러오기]: 확정 건의 거래처·근거 견적 단가로 발주한다. 정정된 확정 건은 불러올 수 없다."""
        path = self.request("t4")
        no = path.rsplit("/", 1)[1]
        first = self.select(path, "t4-s1", "V100", "t4-q-V100", 1, 2)[1]["erp_registration_no"]
        st, fixed = self.select(path, "t4-c1", "V200", "t4-q-V200", 1, corrects=first)
        self.assertEqual(st, 201, fixed)

        def po(vendor, line, selection, qty):
            return self.staff("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "lines": [
                {"source_request": no, "source_line": line, "qty": qty, "price_basis": "quote", "selection_no": selection}]}, X_Emp_No="E2001")
        self.assertEqual(po("V100", 1, first, 10)[0], 409, "정정으로 끝난 확정 건")
        self.assertEqual(po("V100", 2, fixed["erp_registration_no"], 20)[0], 409, "다른 품의 행의 확정 건")
        self.assertEqual(po("V200", 2, first, 20)[0], 409, "확정 거래처가 아님")
        st, order = po("V100", 2, first, 20)
        self.assertEqual(st, 201, order)
        line = order["lines"][0]
        self.assertEqual((line["price_basis"], line["unit_price_minor"], line["quote"]["selection_no"], order["supply_amount_minor"]),
                         ("quote", 9_000, first, 180_000))
        st, order = po("V200", 1, fixed["erp_registration_no"], 10)
        self.assertEqual((st, order["lines"][0]["unit_price_minor"], order["lines"][0]["quote"]["selection_no"]), (201, 8_800, fixed["erp_registration_no"]), order)
        self.assertEqual([x["remaining"] for x in self.api("GET", path)[1]["lines"]], [0, 0])

    def test_staff_price_fix(self):
        """직원 단가확정: 직원이 받은 견적 응답 품목행을 직접 골라 저장한다. 외부 참조·접수 기록 없이 같은 규칙(행마다 하나, 409, 정정, 불러오기)."""
        path = self.request("t5", quotes=False)
        no = path.rsplit("/", 1)[1]
        buyer = lambda m, p, b=None: self.staff(m, p, b, X_Emp_No="E2001")
        st, rfq = buyer("POST", "/purchase/sites/IC/rfqs", {"rfq_type": "STANDARD", "title": "직원 견적", "due_at": later(3) + " 18:00", "vendors": ["V100", "V200"],
                                                            "lines": [{"source_request": no, "source_line": 1}, {"source_request": no, "source_line": 2}]})
        self.assertEqual(st, 201, rfq)
        responses = {}
        for vendor, unit, lines in (("V100", 9_100, (10, 20)), ("V200", 8_700, (10,))):
            st, r = buyer("POST", f"/purchase/sites/IC/rfqs/{rfq['rfq_no']}/vendors/{vendor}/responses", {"quote_no": f"Q-{vendor}", "valid_till": later(30), "lines": [
                {"line_no": n, "offered_qty": n, "unit_price_minor": unit, "delivery_on": later(10)} for n in lines]})
            self.assertEqual(st, 201, r)
            responses[vendor] = r["response_id"]

        def fix(vendor, *lines, corrects=None, emp="E2001", reason="납기·단가 비교 결과"):
            body = {"vendor_code": vendor, "lines": [{"request_line": n, "quote_response": responses[vendor], "quote_line": n * 10, "reason": reason} for n in lines]}
            return self.staff("POST", path + (f"/price-fixes/{corrects}/corrections" if corrects else "/price-fixes"), body, X_Emp_No=emp)

        def documents():
            with closing(sqlite3.connect(self.data / "dodam.purchase.sqlite3")) as db:
                return db.execute("SELECT count(*) FROM integration_document WHERE document_type='selection'").fetchone()[0]
        docs, orders = documents(), self.orders()
        self.assertEqual(self.api("POST", path + "/price-fixes", {})[0], 404, "외부 게이트웨이에는 직원 경로가 없다")
        self.assertEqual(self.api("POST", path + "/price-fixes/PF00000000001/corrections", {})[0], 404)
        self.assertEqual(fix("V100", 1, emp="E1001")[0], 403, "단가확정 권한 없음")
        self.assertEqual(fix("V100", 1, reason=" ")[0], 400, "비고(사유) 필수")
        self.assertEqual(self.staff("POST", path + "/price-fixes", {"vendor_code": "V100", "lines": [{"request_line": 1, "reason": "x"}]}, X_Emp_No="E2001")[0], 400)
        st, err = self.staff("POST", path + "/price-fixes", {"vendor_code": "V200", "lines": [{"request_line": 1, "quote_response": responses["V100"], "quote_line": 10,
                                                                                                "reason": "x"}]}, X_Emp_No="E2001")
        self.assertEqual((st, err["error"]["code"]), (422, "QUOTE_LINE_NOT_FOUND"), "다른 거래처 견적행")

        st, first = fix("V100", 1, 2)
        self.assertEqual(st, 201, first)
        old = first["selection_no"]
        self.assertRegex(old, r"^PF\d{11}$")
        self.assertEqual([(x["request_line"], x["vendor_code"], x["unit_price_minor"], x["quote_external_ref"]) for x in first["lines"]],
                         [(1, "V100", 9_100, None), (2, "V100", 9_100, None)])
        st, err = fix("V200", 1)
        self.assertEqual((st, err["error"]["code"], err["error"]["selection_no"]), (409, "SELECTION_EXISTS", old), "이미 확정된 행")

        st, fixed = fix("V200", 1, corrects=old, reason="V100 납기 지연으로 V200으로 정정")
        self.assertEqual((st, fixed["lines"][0]["vendor_code"], fixed["lines"][0]["replaces"]), (201, "V200", old), fixed)
        self.assertEqual(self.current(path), [(1, fixed["selection_no"], "V200"), (2, old, "V100")])
        self.assertEqual(fix("V200", 1, corrects=old)[1]["error"]["code"], "SELECTION_SUPERSEDED", "이미 바뀐 확정은 다시 정정하지 못한다")
        self.assertEqual(fix("V200", 1, corrects="PF00000000999")[0], 404)
        self.assertEqual((documents(), self.orders()), (docs, orders), "직원 확정은 접수 기록도 발주도 만들지 않는다")

        def po(vendor, line, selection, qty):
            return self.staff("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "lines": [
                {"source_request": no, "source_line": line, "qty": qty, "price_basis": "quote", "selection_no": selection}]}, X_Emp_No="E2001")
        self.assertEqual(po("V100", 1, old, 10)[0], 409, "정정으로 끝난 확정 건")
        st, order = po("V200", 1, fixed["selection_no"], 10)
        self.assertEqual((st, order["lines"][0]["unit_price_minor"], order["lines"][0]["quote"]["selection_no"]), (201, 8_700, fixed["selection_no"]), order)
        st, order = po("V100", 2, old, 20)
        self.assertEqual((st, order["supply_amount_minor"]), (201, 20 * 9_100), order)


if __name__ == "__main__":
    unittest.main()
