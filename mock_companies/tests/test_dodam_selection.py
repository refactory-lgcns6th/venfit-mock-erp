"""도담 단가확정(#68): Ven:Fit 선정 기록, 재호출·중복·정정, 문서 전체 거절과 접수 조회, 발주 0건, 발주등록 불러오기, 직원 단가확정."""

import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from tests.support import StaffClients, dodam_client, later, start

RESULTS = "/purchase/sites/IC/integration-documents/selection/"


class DodamSelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.data = env["data"]
        cls.api = dodam_client(env["dodam"], "E2001")
        cls.staff = StaffClients(env["dodam_web"])

    def request(self, tag: str, quotes: bool = True) -> str:
        """승인된 청구품의(1 CL-50 10개, 2 FG-50 20개)와 외부 견적 V100(두 행)·V200(1행만). 반환: 품의 경로."""
        st, r = dodam_client(self.api.base, "E1001")("POST", "/purchase/sites/IC/approval-requests", {"reason": "단가확정 시험", "submit": True, "lines": [
            {"item_code": "CL-50", "qty": 10}, {"item_code": "FG-50", "qty": 20}]})
        self.assertEqual(st, 201, r)
        path = f"/purchase/sites/IC/approval-requests/{r['request_no']}"
        self.assertEqual(self.staff["E2002"]("POST", path + "/approve", {})[0], 200)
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

    def responses(self, path):
        """품의의 견적요청서들에서 거래처별 최신 견적 응답 번호(직원 확정·직접 발주용)."""
        out = {}
        for r in self.api("GET", path)[1]["rfqs"]:
            for v in self.staff["E2001"]("GET", f"/purchase/sites/IC/rfqs/{r['rfq_no']}")[1]["vendors"]:
                if v["response"]:
                    out[v["vendor_code"]] = v["response"]["response_id"]
        return out

    def po(self, vendor, no, *lines):
        """직원 발주등록. lines: (품의 행, 수량, 단가 출처 추가 항목)."""
        return self.staff["E2001"]("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "lines": [
            {"source_request": no, "source_line": n, "qty": q, "price_basis": "quote", **extra} for n, q, extra in lines]})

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
        self.assertEqual(dodam_client(self.api.base, "E1001")("POST", path + "/selections", {})[0], 403, "단가확정 권한 없음")
        self.assertEqual(dodam_client(self.api.base, "E9001")("GET", RESULTS + "t3-s1")[0], 403, "다른 사업장 사번")
        self.assertEqual(self.staff["E2002"]("POST", path + "/close", {"reason": "시험 종결"})[0], 200)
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
            return self.staff["E2001"]("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "lines": [
                {"source_request": no, "source_line": line, "qty": qty, "price_basis": "quote", "selection_no": selection}]})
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

    def test_order_from_quote_without_selection(self):
        """단가확정을 기록하지 않아도 연동으로 받은 견적으로 직원이 발주한다."""
        path = self.request("t4q")
        st, order = self.po("V200", path.rsplit("/", 1)[1], (1, 10, {"quote_response": self.responses(path)["V200"], "quote_line": 1}))
        self.assertEqual((st, order["supply_amount_minor"], self.current(path)), (201, 88_000, []), order)

    def test_staff_web_hides_integration_routes(self):
        """연동 전용 견적·선정 접수와 접수 조회는 권한이 있는 직원 세션에서도 404다."""
        path = self.request("t4w")
        buyer = self.staff["E2001"]
        for method, target in (("POST", path + "/quotes"), ("POST", path + "/selections"), ("POST", path + "/selections/PF1/corrections"),
                               ("GET", RESULTS + "t4w-s1"), ("GET", "/purchase/sites/IC/integration-documents/quote/t4w-q-V100"),
                               ("POST", path.replace("/purchase/", "/purchase//", 1) + "/quotes")):
            with self.subTest(method=method, target=target):
                self.assertEqual(buyer(method, target, {} if method == "POST" else None)[0], 404)
        self.assertEqual(self.api("GET", "/purchase/sites/IC/integration-documents/quote/t4w-q-V100")[0], 200)

    def test_order_rejects_mixed_currencies(self):
        """통화가 다른 단가를 한 발주에 더하지 않는다. 거절하면 발주가 남지 않고, 나누면 각각 발주된다."""
        path = self.request("t4c", quotes=False)
        no = path.rsplit("/", 1)[1]
        st, q = self.api("POST", path + "/quotes", {"external_ref": "t4c-q", "vendor_code": "V100", "quote_no": "Q-USD", "currency": "USD", "valid_till": later(30), "lines": [
            {"request_line": 1, "offered_qty_milli": 10_000, "quoted_total_minor": 5_000, "unit_price_minor": 500, "delivery_on": later(10)}]})
        self.assertEqual(st, 201, q)
        usd = (1, 10, {"quote_response": self.responses(path)["V100"], "quote_line": 1})
        krw = (2, 1, {"price_basis": "vendor", "price_id": "P-FG50-V100"})
        before = self.orders()
        st, err = self.po("V100", no, usd, krw)
        self.assertEqual((st, "KRW, USD" in err["error"]["message"]), (409, True), err)
        self.assertEqual(self.orders(), before)
        for line, currency in ((usd, "USD"), (krw, "KRW")):
            st, order = self.po("V100", no, line)
            self.assertEqual((st, order["lines"][0]["currency"]), (201, currency), order)

    def test_staff_price_fix(self):
        """직원 단가확정: 직원이 받은 견적 응답 품목행을 직접 골라 저장한다. 외부 참조·접수 기록 없이 같은 규칙(행마다 하나, 409, 정정, 불러오기)."""
        path = self.request("t5", quotes=False)
        no = path.rsplit("/", 1)[1]
        buyer = self.staff["E2001"]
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
            return self.staff[emp]("POST", path + (f"/price-fixes/{corrects}/corrections" if corrects else "/price-fixes"), body)

        def documents():
            with closing(sqlite3.connect(self.data / "dodam.purchase.sqlite3")) as db:
                return db.execute("SELECT count(*) FROM integration_document WHERE document_type='selection'").fetchone()[0]
        docs, orders = documents(), self.orders()
        self.assertEqual(self.api("POST", path + "/price-fixes", {})[0], 404, "외부 게이트웨이에는 직원 경로가 없다")
        self.assertEqual(self.api("POST", path + "/price-fixes/PF00000000001/corrections", {})[0], 404)
        self.assertEqual(fix("V100", 1, emp="E1001")[0], 403, "단가확정 권한 없음")
        self.assertEqual(fix("V100", 1, reason=" ")[0], 400, "비고(사유) 필수")
        self.assertEqual(self.staff["E2001"]("POST", path + "/price-fixes", {"vendor_code": "V100", "lines": [{"request_line": 1, "reason": "x"}]})[0], 400)
        st, err = self.staff["E2001"]("POST", path + "/price-fixes", {"vendor_code": "V200", "lines": [{"request_line": 1, "quote_response": responses["V100"], "quote_line": 10,
                                                                                                "reason": "x"}]})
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
        st, view = buyer("GET", f"/purchase/sites/IC/approval-requests/{no}")
        self.assertEqual(st, 200, view)
        self.assertEqual([(x["request_line"], x["selection_no"], x["vendor_code"]) for x in view["selections"]],
                         [(1, fixed["selection_no"], "V200"), (2, old, "V100")])
        self.assertEqual(fix("V200", 1, corrects=old)[1]["error"]["code"], "SELECTION_SUPERSEDED", "이미 바뀐 확정은 다시 정정하지 못한다")
        self.assertEqual(fix("V200", 1, corrects="PF00000000999")[0], 404)
        self.assertEqual((documents(), self.orders()), (docs, orders), "직원 확정은 접수 기록도 발주도 만들지 않는다")

        def po(vendor, line, selection, qty):
            return self.staff["E2001"]("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "lines": [
                {"source_request": no, "source_line": line, "qty": qty, "price_basis": "quote", "selection_no": selection}]})
        self.assertEqual(po("V100", 1, old, 10)[0], 409, "정정으로 끝난 확정 건")
        st, order = po("V200", 1, fixed["selection_no"], 10)
        self.assertEqual((st, order["lines"][0]["unit_price_minor"], order["lines"][0]["quote"]["selection_no"]), (201, 8_700, fixed["selection_no"]), order)
        st, order = po("V100", 2, old, 20)
        self.assertEqual((st, order["supply_amount_minor"]), (201, 20 * 9_100), order)

    def test_detail_shows_selections_only_with_price_fix_read(self):
        """품의 상세·상태 변경 응답의 단가확정 건은 그 사업장 PRC_FIX/read 가 있을 때만 넣는다. 나머지 응답과 직원 발주등록 불러오기는 그대로."""
        path = self.request("t6")
        no = path.rsplit("/", 1)[1]
        sel = self.select(path, "t6-s1", "V100", "t6-q-V100", 1, 2)[1]["erp_registration_no"]
        st, buyer = self.staff["E2001"]("GET", path)
        self.assertEqual((st, [(x["request_line"], x["selection_no"]) for x in buyer["selections"]]), (200, [(1, sel), (2, sel)]))
        self.assertEqual(self.current(path), [(1, sel, "V100"), (2, sel, "V100")], "외부 게이트웨이도 권한이 있으면 보인다")
        expected = (200, {k: v for k, v in buyer.items() if k != "selections"})
        self.assertEqual(dodam_client(self.api.base, "E1001")("GET", path), expected)
        self.assertEqual(self.staff["E2002"]("GET", path), expected)

        pick = buyer["selections"][1]  # 발주등록 [단가확정 불러오기]: 상세의 확정 건으로 발주 행을 채운다
        st, order = self.po(pick["vendor_code"], no, (pick["request_line"], 5, {"selection_no": pick["selection_no"]}))
        self.assertEqual((st, order["lines"][0]["unit_price_minor"], order["lines"][0]["quote"]["selection_no"]), (201, pick["unit_price_minor"], sel), order)
        st, closed = self.staff["E2002"]("POST", path + "/close", {"reason": "시험 종결"})
        self.assertEqual((st, closed["closed"]["by"], "selections" in closed), (200, "E2002", False), "상태 변경 응답도 같은 규칙")

    def test_quote_without_price_or_validity_is_not_fixed(self):
        """발주에 필요한 단가·유효기한이 없는 견적행은 확정하지 않는다(422, 문서 전체 거절, 사유 기록). 외부 선정·직원 확정 모두."""
        path = self.request("t7", quotes=False)
        for vendor, valid_till, lines in (("V100", later(30), ((1, 9_000), (2, None))), ("V200", None, ((1, 8_800),))):
            st, q = self.api("POST", path + "/quotes", {"external_ref": f"t7-q-{vendor}", "vendor_code": vendor, "valid_till": valid_till, "lines": [
                {"request_line": n, "offered_qty_milli": 10_000, "quoted_total_minor": 90_000, "unit_price_minor": unit, "delivery_on": later(10)} for n, unit in lines]})
            self.assertEqual(st, 201, q)
        st, rejected = self.select(path, "t7-s1", "V100", "t7-q-V100", 1, 2)
        self.assertEqual((st, rejected["error"]["code"], rejected["error"]["request_line"], rejected["error"]["missing"]),
                         (422, "QUOTE_NOT_ORDERABLE", 2, ["unit_price_minor"]), rejected)
        self.assertEqual(self.api("GET", RESULTS + "t7-s1"), (200, rejected), "거절 사유가 접수 결과로 남는다")
        st, rejected = self.select(path, "t7-s2", "V200", "t7-q-V200", 1)
        self.assertEqual((st, rejected["error"]["code"], rejected["error"]["missing"]), (422, "QUOTE_NOT_ORDERABLE", ["valid_till"]))
        ids = self.responses(path)
        st, err = self.staff["E2001"]("POST", path + "/price-fixes", {"vendor_code": "V100", "lines": [
            {"request_line": n, "quote_response": ids["V100"], "quote_line": n, "reason": "직원 확정"} for n in (1, 2)]})
        self.assertEqual((st, err["error"]["code"], err["error"]["request_line"]), (422, "QUOTE_NOT_ORDERABLE", 2))
        self.assertEqual(self.current(path), [], "한 행이라도 못 쓰면 문서 전체를 저장하지 않는다")
        self.assertEqual(self.select(path, "t7-s3", "V100", "t7-q-V100", 1)[0], 201, "단가·유효기한이 있는 행은 확정된다")

    def test_selection_keeps_its_quote_revision(self):
        """확정은 확정한 때의 견적판(스냅샷, G2)을 가리킨다. 견적이 개정돼도 원래 확정 번호로 그 판 단가로 발주하고, 새 판은 직원이 정정해서 쓴다."""
        path = self.request("t8")
        no = path.rsplit("/", 1)[1]
        sel = self.select(path, "t8-s1", "V200", "t8-q-V200", 1)[1]["erp_registration_no"]
        old = self.responses(path)["V200"]
        st, q = self.api("POST", path + "/quotes", {"external_ref": "t8-q-V200-r2", "previous_external_ref": "t8-q-V200", "vendor_code": "V200", "quote_no": "Q-V200-2",
                                                    "valid_till": later(30), "lines": [{"request_line": 1, "offered_qty_milli": 10_000, "quoted_total_minor": 85_000,
                                                                                        "unit_price_minor": 8_500, "delivery_on": later(10)}]})
        self.assertEqual(st, 201, q)
        new = self.responses(path)["V200"]
        self.assertNotEqual(new, old, "같은 견적요청서의 2회차")
        self.assertEqual(self.current(path), [(1, sel, "V200")], "개정 뒤에도 확정은 유효")
        self.assertEqual(self.po("V200", no, (1, 1, {"quote_response": old, "quote_line": 1}))[0], 409, "확정 없이 옛 판을 직접 고르면 최신 판 규칙 그대로")
        st, order = self.po("V200", no, (1, 4, {"selection_no": sel}))
        self.assertEqual((st, order["lines"][0]["unit_price_minor"], order["lines"][0]["quote"]["response_id"]), (201, 8_800, old), order)
        st, fixed = self.staff["E2001"]("POST", path + f"/price-fixes/{sel}/corrections", {"vendor_code": "V200", "lines": [
            {"request_line": 1, "quote_response": new, "quote_line": 1, "reason": "2회차 견적으로 정정"}]})
        self.assertEqual((st, fixed["lines"][0]["revision"], fixed["lines"][0]["replaces"]), (201, 2, sel), fixed)
        self.assertEqual(self.po("V200", no, (1, 1, {"selection_no": sel}))[0], 409, "정정된 확정 번호는 더 못 쓴다")
        st, order = self.po("V200", no, (1, 6, {"selection_no": fixed["selection_no"]}))
        self.assertEqual((st, order["lines"][0]["unit_price_minor"]), (201, 8_500), order)

    def test_split_orders_share_quoted_qty(self):
        """같은 확정(같은 견적 응답 품목행)으로 여러 발주행·발주를 내도 합계는 견적 수량까지. 취소한 발주는 품의 잔량 규칙처럼 빼고 센다."""
        path = self.request("t9", quotes=False)
        no = path.rsplit("/", 1)[1]
        st, q = self.api("POST", path + "/quotes", {"external_ref": "t9-q-V100", "vendor_code": "V100", "quote_no": "Q-V100", "valid_till": later(30), "lines": [
            {"request_line": 1, "offered_qty_milli": 6_000, "quoted_total_minor": 54_000, "unit_price_minor": 9_000, "delivery_on": later(10)}]})
        self.assertEqual(st, 201, q)
        sel = {"selection_no": self.select(path, "t9-s1", "V100", "t9-q-V100", 1)[1]["erp_registration_no"]}
        st, err = self.po("V100", no, (1, 4, sel), (1, 4, sel))
        self.assertEqual((st, err["error"]["remaining"], err["error"]["requested"]), (409, 6, 8), f"견적 6개에 4+4, 품의 잔량 10은 넘지 않음: {err}")
        st, first = self.po("V100", no, (1, 4, sel))
        self.assertEqual(st, 201, first)
        self.assertEqual(self.po("V100", no, (1, 2, sel))[0], 201, "4 다음 2")
        st, err = self.po("V100", no, (1, 1, sel))
        self.assertEqual((st, err["error"]["remaining"]), (409, 0), "견적 수량을 다 썼다(품의 잔량은 4)")
        self.assertEqual(self.staff["E2001"]("POST", f"/purchase/sites/IC/purchase-orders/{first['order_no']}/cancel", {})[0], 200)
        self.assertEqual(self.po("V100", no, (1, 4, sel))[0], 201, "취소한 4개만큼 다시 발주")


if __name__ == "__main__":
    unittest.main()
