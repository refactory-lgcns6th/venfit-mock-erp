"""도담푸드(K-ERP형): 권한, 단가 출처, 잔량 세 가지, 검사 필수·과입고 규칙을 확인한다.

Ven:Fit 이 하는 일은 외부 API(gateway)로, ERP 담당자가 하는 일은 직원용 진입점(web)으로 부른다.
"""
import unittest

from tests.support import StaffClients, Client, eventually, start

REQ = "QP20261201001"


class DodamFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.api = Client(env["dodam"], {"Authorization": "Bearer dodam-demo-token"})
        cls.web = StaffClients(env["dodam_web"])

    def as_(self, emp, m, p, b=None):
        return self.web[emp](m, p, b)

    def vf(self, emp, m, p, b=None):
        return self.api(m, p, b, X_Emp_No=emp)

    def buyer(self, *a): return self.as_("E2001", *a)
    def vf_buyer(self, *a): return self.vf("E2001", *a)

    def test_1_permissions(self):
        self.assertEqual(self.vf("E2001", "GET", f"/purchase/sites/IC/approval-requests/{REQ}")[0], 200)
        self.assertEqual(self.vf("E9001", "GET", f"/purchase/sites/IC/approval-requests/{REQ}")[0], 403, "안성 사번은 인천 품의를 못 봄")
        self.assertEqual(self.as_("E1001", "POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": "V100", "lines": []})[0], 403, "생산팀은 발주 권한 없음")
        self.assertEqual(self.api("GET", f"/purchase/sites/IC/approval-requests/{REQ}", X_Emp_No="E2001", Authorization="Bearer x")[0], 401)
        st, me = self.vf("E3001", "GET", "/master/sites/IC/me")
        self.assertIn({"menu": "RCV", "action": "post"}, me["permissions"])
        for m, p in (("POST", "/purchase/sites/IC/purchase-orders"), ("POST", f"/purchase/sites/IC/approval-requests/{REQ}/approve"),
                     ("POST", "/receiving/sites/IC/receipts"), ("GET", "/purchase/internal/orders/IC/x/lines/1")):
            self.assertEqual(self.vf("E2001", m, p, {})[0], 404, f"Ven:Fit 대응표 밖 경로: {m} {p}")

    def test_2_request_lifecycle(self):
        st, r = self.vf("E1001", "POST", "/purchase/sites/IC/approval-requests", {"reason": "예비품", "need_by": "2026-12-20", "lines": [{"item_code": "CL-50", "qty": 4}], "submit": True})
        self.assertEqual((st, r["approval_state"]), (201, "submitted"), r)
        no = r["request_no"]
        self.assertEqual(self.as_("E1001", "POST", f"/purchase/sites/IC/approval-requests/{no}/approve", {})[0], 403)
        st, r = self.as_("E2002", "POST", f"/purchase/sites/IC/approval-requests/{no}/approve", {})
        self.assertEqual((r["approval_state"], r["approved_by"]), ("approved", "E2002"))
        self.assertEqual(self.as_("E2002", "POST", f"/purchase/sites/IC/approval-requests/{no}/close", {"reason": "  "})[0], 400)
        st, r = self.as_("E2002", "POST", f"/purchase/sites/IC/approval-requests/{no}/close", {"reason": "다른 품의로 통합"})
        self.assertEqual((r["closed"]["by"], r["approval_state"]), ("E2002", "approved"), "승인 상태와 종결은 따로")
        st, err = self.buyer("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": "V100", "lines": [
            {"source_request": no, "source_line": 1, "qty": 1, "price_basis": "item", "price_id": "P-SV50-STD"}]})
        self.assertEqual(st, 409, "종결된 품의는 발주 불가")

    def test_3_flow_three_remainders(self):
        # 추천 견적 접수함은 없앴다(업체 선정은 단가확정으로 기록, test_dodam_selection). 외부·직원 경로 모두 없다
        for m in ("GET", "POST"):
            self.assertEqual(self.vf_buyer(m, "/purchase/sites/IC/quote-inbox", {} if m == "POST" else None)[0], 404)
            self.assertEqual(self.buyer(m, "/purchase/sites/IC/quote-inbox", {} if m == "POST" else None)[0], 404)
        self.assertEqual(self.vf_buyer("GET", f"/purchase/sites/IC/purchase-orders?request_no={REQ}")[1], [])

        # 단가 출처 규칙
        def po(lines, vendor="V100"):
            return self.buyer("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "ordered_on": "2026-12-07", "lines": lines})
        bad = [
            ({"price_basis": "vendor", "price_id": "P-SV50-V200"}, "다른 거래처 단가"),
            ({"price_basis": "item", "price_id": "P-SV50-V100"}, "거래처 단가를 공통 단가로"),
            ({"price_basis": "vendor", "price_id": "P-SV50-V100-25"}, "만료된 단가"),
            ({"price_basis": "vendor", "price_id": "P-FG50-V100"}, "다른 품목 단가"),
        ]
        for extra, why in bad:
            st, err = po([{"source_request": REQ, "source_line": 1, "qty": 6, **extra}])
            self.assertEqual(st, 409, f"{why}: {err}")
        st, err = po([{"source_request": REQ, "source_line": 1, "qty": 11, "price_basis": "vendor", "price_id": "P-SV50-V100"}])
        self.assertEqual(st, 409, "품의 수량 초과")

        st, order = po([{"source_request": REQ, "source_line": 1, "qty": 6, "price_basis": "vendor", "price_id": "P-SV50-V100"}])
        self.assertEqual((st, order["supply_amount_minor"], order["policy_version"]), (201, 570000, 1), order)
        no = order["order_no"]

        # 직전단가: 같은 품목·같은 거래처만
        st, err = po([{"source_request": REQ, "source_line": 1, "qty": 1, "price_basis": "last_vendor", "prior": {"order_no": no, "line": 1}}], vendor="V200")
        self.assertEqual(st, 409, "직전단가 거래처 불일치")
        st, err = po([{"source_request": REQ, "source_line": 2, "qty": 1, "price_basis": "last_item", "prior": {"order_no": no, "line": 1}}])
        self.assertEqual(st, 409, "직전단가 품목 불일치")
        st, err = po([{"source_request": REQ, "source_line": 1, "qty": 1, "price_basis": "last_item", "prior": {"site": "AS", "order_no": no, "line": 1}}])
        self.assertEqual(st, 403, f"안성 발주 조회 권한이 없으면 안성 직전단가를 참조하지 못함: {err}")

        # 입고 4 → 검사 전 재고 반영 거절 → 검사 3/1 → 반영 3
        st, rc = self.as_("E3001", "POST", "/receiving/sites/IC/receipts", {"order_no": no, "order_line": 1, "qty": 4})
        self.assertEqual((st, rc["inspection_required"]), (201, True), rc)
        path = f"/receiving/sites/IC/receipts/{no}/1/{rc['receipt_no']}"
        self.assertEqual(self.as_("E3001", "POST", path + "/post", {})[0], 409, "검사 필수 사업장")
        self.assertEqual(self.as_("E3002", "POST", path + "/inspection", {"accepted": 3, "rejected": 0})[0], 409, "합계 불일치")
        self.assertEqual(self.as_("E3002", "POST", path + "/inspection", {"accepted": 3, "rejected": 1, "reject_reason": "가스켓 홈 찍힘"})[0], 201)
        st, posted = self.as_("E3001", "POST", path + "/post", {})
        self.assertEqual((st, posted["posted"]), (201, 3))
        self.assertEqual(self.as_("E3001", "POST", path + "/post", {})[1]["replay"], True, "중복 반영 없음")
        # 구매 서비스는 입고 DB를 보지 않고 StockPosted 이벤트로 반영 수량을 안다
        eventually(lambda: self.buyer("GET", f"/purchase/sites/IC/purchase-orders/{no}")[1]["lines"][0]["posted"] == 3)
        st, err = self.as_("E3001", "POST", "/receiving/sites/IC/receipts", {"order_no": no, "order_line": 1, "qty": 3})
        self.assertEqual(st, 409, f"과입고: {err}")

        # 잔량 세 가지: 미발주 4, 미도착 2, 재고 반영 3
        st, r = self.as_("E2002", "GET", f"/purchase/sites/IC/approval-requests/{REQ}")
        self.assertEqual(r["lines"][0]["remaining"], 4)
        st, s = self.as_("E3001", "GET", f"/receiving/sites/IC/orders/{no}/lines/1/status")
        self.assertEqual((s["not_arrived"], s["posted"], s["rejected"], s["inspection_required"]), (2, 3, 1, True))

        # 입고가 있는 발주는 취소할 수 없다(취소하면 같은 수량을 또 발주할 수 있게 됨) → 종결로 끝낸다
        self.assertEqual(self.buyer("POST", f"/purchase/sites/IC/purchase-orders/{no}/cancel", {})[0], 409)
        # 발주 종결 뒤 입고 불가, 이력에는 남음
        self.assertEqual(self.buyer("POST", f"/purchase/sites/IC/purchase-orders/{no}/close", {"reason": "잔량 2개 다음 달 재발주"})[0], 200)
        self.assertEqual(self.as_("E3001", "POST", "/receiving/sites/IC/receipts", {"order_no": no, "order_line": 1, "qty": 1})[0], 409)
        st, hist = self.buyer("GET", "/purchase/sites/IC/purchase-history?item=SV-50")
        self.assertEqual((hist[0]["unit_price_minor"], hist[0]["price_basis"]), (95000, "vendor"))
        self.assertEqual((hist[0]["received"], hist[0]["last_received_at"] is not None), (3, True), "재고 반영된 3개가 납기 실적에")

    def test_4_pr_interface_key(self):
        """응답을 못 받은 Ven:Fit 이 같은 interface_key 로 다시 보내도 청구품의는 하나만 생긴다."""
        path = "/purchase/sites/IC/approval-requests"
        body = {"reason": "연계 키", "interface_key": "vf-pr-1", "lines": [{"item_code": "CL-50", "qty": 1}]}
        st, r = self.vf("E1001", "POST", path, body)
        self.assertEqual(st, 201, r)
        st, err = self.vf("E1001", "POST", path, body)
        self.assertEqual((st, err["error"]["request_no"]), (409, r["request_no"]), "재전송은 새 품의 없이 처음 번호")
        st, err = self.vf("E9002", "POST", path.replace("/IC/", "/AS/"), body)
        self.assertEqual((st, "request_no" in err["error"], "site" in err["error"]), (409, False, False), f"다른 사업장 품의 번호는 알려 주지 않음(B18): {err}")
        st, found = self.vf("E2001", "GET", f"{path}?interface_key=vf-pr-1")
        self.assertEqual((st, [x["request_no"] for x in found]), (200, [r["request_no"]]), "응답을 못 받으면 연계 키로 먼저 찾는다(E.6)")
        self.assertEqual(self.vf("E2001", "GET", f"{path}?interface_key=vf-none")[1], [])
        self.assertEqual(self.vf("E1001", "POST", f"{path}/{r['request_no']}/submit", {})[0], 404, "Ven:Fit 상신은 등록 때 submit=true 로만")
        st, s = self.as_("E1001", "POST", f"{path}/{r['request_no']}/submit", {})
        self.assertEqual((st, s["approval_state"]), (200, "submitted"), "직원 상신 경로는 그대로")
        body.pop("interface_key")
        a, b = (self.vf("E1001", "POST", path, body)[1]["request_no"] for _ in range(2))
        self.assertNotEqual(a, b, "키 없이 보내면 예전처럼 따로 등록")

    def test_5_venfit_reads(self):
        """Ven:Fit 이 PR 등록 전·업체 추천 때 읽는 기준정보와 거래 실적(수행계획서 v1.0 §3.4)."""
        st, items = self.vf_buyer("GET", "/master/sites/IC/items")
        pack = {i["item_code"]: (i["pack_uom_code"], i["pack_qty_milli"]) for i in items}
        self.assertEqual((st, pack["FG-50"], pack["SV-50"]), (200, ("BX", 50000), (None, None)), "입수량 50, 포장 정보 없으면 낱개")
        use = {v["vendor_code"]: v["use_yn"] for v in self.vf_buyer("GET", "/master/sites/IC/vendors")[1]}
        self.assertEqual((use["V100"], use["V470"]), ("Y", "N"), "거래를 멈춘 거래처도 목록에 남고 사용여부로 구분")
        rows = lambda item: [(h["order_no"], h["ordered"], h["received"], h["last_received_at"])  # 고정 발주만 본다(시연 이력은 생성기가 바꾼다)
                             for h in self.vf_buyer("GET", f"/purchase/sites/IC/purchase-history?item={item}")[1] if h["order_no"] in ("PO20261117001", "PO20261110001")]
        self.assertEqual(rows("BOX-A4"), [("PO20261117001", 15, 7.5, "2026-11-21 09:00:00")], "일부 입고")
        self.assertEqual(rows("HOSE-FD-25"), [("PO20261110001", 7.5, 0, None)], "아직 입고 없음")

    def test_6_bad_shapes_are_400(self):
        """배열·객체 자리가 틀린 입력은 500이 아니라 400(#79 D1·D2·D3·D15 청구품의, D12 발주). 비었거나 거짓값인 lines 도 400(청구품의·발주·견적요청서)."""
        path, line = "/purchase/sites/IC/approval-requests", {"item_code": "CL-50", "qty": 1}
        empty = ({"lines": []}, {"lines": {}}, {"lines": False}, {"lines": 0})
        before = len(self.as_("E1001", "GET", path)[1])
        for bad in ({"lines": ["x"]}, {"lines": {"item_code": "CL-50", "qty": 1}}, {"reason": ["x"]}, {"attachments": ["x"]},
                    {"attachments": [{"filename": ["a"], "mime_type": "text/plain", "content_base64": ""}]}, {"lines": [{**line, "note": ["x"]}]}, *empty):
            st, err = self.vf("E1001", "POST", path, {"reason": "형식 검사", "lines": [line], **bad})
            self.assertEqual(st, 400, (bad, err))
        self.assertEqual(len(self.as_("E1001", "GET", path)[1]), before, "빈 헤더 품의를 만들지 않는다")
        st, r = self.vf("E1001", "POST", path, {"reason": "발주 형식 검사", "submit": True, "lines": [{"item_code": "SV-50", "qty": 2}]})
        self.assertEqual(self.as_("E2002", "POST", f"{path}/{r['request_no']}/approve", {})[0], 200)
        src = {"source_request": r["request_no"], "source_line": 1, "qty": 1}
        for bad in ({"lines": ["x"]}, {"lines": [{"source_request": [REQ], "source_line": 1, "qty": 1}]}, {"ordered_on": ["2026-12-07"]}, *empty,
                    {"lines": [{**src, "price_basis": "last_item", "prior": ["x"]}]}, {"lines": [{**src, "price_basis": "last_item", "prior": {"order_no": ["x"], "line": 1}}]}):
            st, err = self.buyer("POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": "V100", "lines": [src], **bad})
            self.assertEqual(st, 400, (bad, err))
        rfqs = len(self.buyer("GET", "/purchase/sites/IC/rfqs")[1])
        for bad in ({"lines": {"a": 1}}, {"lines": ["x"]}, *empty):
            st, err = self.buyer("POST", "/purchase/sites/IC/rfqs", {"rfq_type": "STANDARD", "title": "형식 검사", "due_at": "2026-12-31 18:00",
                                                                      "lines": [{"source_request": r["request_no"], "source_line": 1}], **bad})
            self.assertEqual(st, 400, (bad, err))
        self.assertEqual(len(self.buyer("GET", "/purchase/sites/IC/rfqs")[1]), rfqs, "품목 없는 견적요청서를 만들지 않는다")

    def test_7_receipt_lines(self):
        """입고 행 조회(C2): 입고일·수량·검사·재고 반영과 발주 행 참조. 거래처·품목은 구매 서비스 /internal 로 확인해 붙인다."""
        st, got = self.vf_buyer("GET", "/receiving/sites/IC/receipts?order_no=PO20261117001")
        self.assertEqual(st, 200, got)
        self.assertEqual([(r["receipt_no"], r["order_no"], r["order_line"], r["vendor_code"], r["item_code"], r["recorded_at"], r["received_qty_milli"],
                           r["accepted_qty_milli"], r["rejected_qty_milli"], r["posted_qty_milli"], r["posted_at"]) for r in got],
                         [("GR20261120004", "PO20261117001", 1, "V310", "BOX-A4", "2026-11-20 10:03:00", 7500, 7500, 0, 7500, "2026-11-21 09:00:00"),
                          ("GR20261120005", "PO20261117001", 2, "V310", "LBL-100", "2026-11-20 10:04:00", 16000, 15000, 1000, 15000, "2026-11-21 09:00:00")])
        st, got = self.vf_buyer("GET", "/receiving/sites/IC/receipts?order_no=PO20261110001")
        self.assertEqual([(r["receipt_no"], r["accepted_qty_milli"], r["posted_qty_milli"], r["posted_at"]) for r in got],
                         [("GR20261113002", None, None, None)], "검사·재고 반영 전 입고")
        st, everything = self.vf_buyer("GET", "/receiving/sites/IC/receipts")
        self.assertTrue(st == 200 and {r["receipt_no"] for r in everything} >= {"GR20261108001", "GR20261125007"}, everything)
        self.assertNotIn("GR20261128008", {r["receipt_no"] for r in everything}, "다른 사업장(안성) 입고는 안 보인다")
        self.assertEqual(self.vf("E1001", "GET", "/receiving/sites/IC/receipts")[0], 403, "입고 조회 권한 없음")


if __name__ == "__main__":
    unittest.main()
