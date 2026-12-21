"""VDF디스플레이(B형): 인수인계서의 첫 공동 작업 확인 기준을 재현한다.

Ven:Fit 이 하는 일은 외부 API(gateway)로, ERP 담당자가 하는 일은 직원용 진입점(web)으로 부른다.
"""
import unittest

from tests.support import Client, eventually, later, start


class VdfFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.raw = Client(env["vdf"], {"X-Api-Key": "vdf-demo-key"})
        cls.sap = Client(env["vdf"].removesuffix("/api"), {"X-Api-Key": "vdf-demo-key"})
        cls.web = Client(env["vdf_web"], {})

    def vf(self, who, m, p, b=None): return self.raw(m, p, b, X_Erp_User=who)
    def kim(self, m, p, b=None): return self.web(m, p, b, X_Erp_User="C01/IC/kim")
    def vf_park(self, *a): return self.vf("C01/IC/park", *a)
    def park(self, m, p, b=None): return self.web(m, p, b, X_Erp_User="C01/IC/park")
    def choi(self, m, p, b=None): return self.web(m, p, b, X_Erp_User="C01/IC/choi")
    def jung(self, m, p, b=None): return self.web(m, p, b, X_Erp_User="C01/IC/jung")  # 설비팀 팀장(1차 승인)

    def lines(self):
        st, pr = self.park("GET", "/purchase/purchase-requests/PR-1042")
        self.assertEqual(st, 200, pr)
        return {ln["item_code"]: ln for ln in pr["lines"]}, pr

    def test_1_same_request_two_lines(self):
        lines, pr = self.lines()
        self.assertEqual(pr["request_key"], "PR-1042")
        self.assertEqual((lines["MAT-100101"]["requested"], lines["MAT-100102"]["requested"]), (10, 20))
        self.assertEqual(len(pr["lines"]), 2)
        st, mine = self.kim("GET", "/purchase/purchase-requests/PR-1042")
        self.assertEqual(st, 200, "요청자 본인은 열 수 있다")

    def test_2_scope(self):
        for who in ("C01/PT/lee", "C02/IC/han"):
            st, _ = self.sap("GET", "/sap/opu/odata/sap/API_PURCHASEREQ_PROCESS_SRV/A_PurchaseRequisitionHeader('0010001042')", X_Erp_User=who)
            self.assertEqual(st, 404, who)
        st, _ = self.raw("GET", "/purchase/purchase-requests/PR-1042", X_Erp_User="C01/IC/park", X_Api_Key="wrong")
        self.assertEqual(st, 401)
        st, _ = self.vf_park("GET", "/master/internal/members/C01/IC/park")
        self.assertEqual(st, 404, "내부 API는 게이트웨이 밖으로 안 나간다")
        for m, p in (("POST", "/purchase/purchase-requests/PR-1042/review"), ("POST", "/purchase/purchase-orders/1/award"),
                     ("GET", "/purchase/purchase-orders/1"), ("GET", "/master/stock")):
            self.assertEqual(self.vf_park(m, p, {})[0], 404, f"Ven:Fit 대응표 밖 경로: {m} {p}")
        self.assertEqual(self.park("GET", "/master/stock")[0], 200, "직원용 진입점은 연다")

    def test_3_full_flow_remaining(self):
        # 1차 승인은 요청 부서(설비팀) 팀장, 2차 승인은 구매팀 승인자. 단계마다 다른 기록
        self.assertEqual(self.choi("POST", "/purchase/purchase-requests/PR-1042/review", {})[0], 403, "구매팀 승인자는 1차 승인 불가")
        self.assertEqual(self.park("POST", "/purchase/purchase-requests/PR-1042/review", {})[0], 403, "구매 담당자는 승인 불가")
        st, pr = self.jung("POST", "/purchase/purchase-requests/PR-1042/review", {})
        self.assertEqual((st, pr["status"]["code"]), (200, "20"))
        self.assertEqual(self.jung("POST", "/purchase/purchase-requests/PR-1042/approve", {})[0], 403, "팀장은 2차 승인 불가")
        st, pr = self.choi("POST", "/purchase/purchase-requests/PR-1042/approve", {})
        self.assertEqual((pr["review"]["by"], pr["approval"]["by"]), ("jung", "choi"))

        # 공급사별 RFQ 문서 두 개
        st, rfq = self.park("POST", "/purchase/purchase-requests/PR-1042/rfqs", {"suppliers": [{"supplier": "V01"}, {"supplier": "V02"}]})
        self.assertEqual(st, 201, rfq)
        docs = {d["supplier"]: d for d in rfq["documents"]}
        v01, v02 = docs["V01"]["order_id"], docs["V02"]["order_id"]

        # 메일 초안 → 수정 → 낡은 버전 승인 거절 → 승인 → 실패 → 재시도 성공 → 문서 sent
        st, mail = self.park("POST", "/mail/documents", {"order_id": v01})
        self.assertEqual(st, 201, mail)
        self.assertIn("sales@hangyeol.example", mail["recipient"])
        st, mail2 = self.park("PUT", f"/mail/documents/{mail['id']}", {"body": mail["body"] + "\n급건입니다."})
        self.assertEqual(mail2["revision"], 2)
        self.assertEqual(self.park("POST", f"/mail/documents/{mail['id']}/approve", {"approval_key": "m-1", "revision": 1})[0], 409)
        self.assertEqual(self.park("POST", f"/mail/documents/{mail['id']}/approve", {"approval_key": "m-1", "revision": 2})[0], 200)
        st, d = self.park("POST", f"/mail/documents/{mail['id']}/dispatch", {"outcome": "failed"})
        self.assertEqual(d["deliveries"][0]["status"], "failed")
        st, d = self.park("POST", f"/mail/documents/{mail['id']}/dispatch", {"outcome": "accepted"})
        st, d = self.park("POST", f"/mail/documents/{mail['id']}/dispatch", {"outcome": "accepted"})
        self.assertEqual([a["outcome"] for a in d["attempts"]], ["failed", "accepted"], "성공한 수신자는 다시 보내지 않음")
        eventually(lambda: self.park("GET", f"/purchase/purchase-orders/{v01}")[1]["state"] == "sent")  # MailDispatched 이벤트

        # 회신 견적 두 건
        def offer(order, price):
            st, o = self.park("POST", f"/purchase/purchase-orders/{order}/offers", {
                "external_number": f"Q-{order}", "valid_till": "2026-12-31",
                "lines": [{"order_line": 1, "offered_qty": 10, "unit_minor": price, "tax_bp": 1000, "delivery_on": "2026-12-16"},
                          {"order_line": 2, "offered_qty": 20, "unit_minor": 3000, "tax_bp": 1000, "delivery_on": "2026-12-16"}]})
            self.assertEqual(st, 201, o)
            return o["offer_id"]
        o1, o2 = offer(v01, 120000), offer(v02, 115000)

        lines, pr = self.lines()
        self.assertEqual(sum(ln["ordered"] for ln in lines.values()), 0)
        self.assertFalse([d for d in pr["documents"] if d["state"] == "purchase"])

        # ERP에서 V01 도가니 6개만 발주 → 잔량 4 / 20, 합계 792,000원
        st, po = self.park("POST", f"/purchase/purchase-orders/{v01}/award", {"offer_id": o1, "lines": [{"order_line": 1, "qty": 6}]})
        self.assertEqual(st, 200, po)
        self.assertEqual(po["total"]["gross_minor"], 792000)
        self.assertEqual(po["lines"][0]["request_line"], "PR-1042/1")
        lines, _ = self.lines()
        self.assertEqual((lines["MAT-100101"]["remaining"], lines["MAT-100102"]["remaining"]), (4, 20))

        # 발주 확정된 문서의 RFQ 메일은 닫힌다(PurchaseOrderAwarded 이벤트) → 더 보낼 수 없음
        eventually(lambda: self.park("GET", f"/mail/documents/{mail['id']}")[1]["state"] == "closed")
        self.assertEqual(self.park("POST", f"/mail/documents/{mail['id']}/dispatch", {"outcome": "accepted"})[0], 409)

        # 잔량 초과 발주는 거절, 취소하면 잔량이 돌아온다
        st, err = self.park("POST", f"/purchase/purchase-orders/{v02}/award", {"offer_id": o2, "lines": [{"order_line": 1, "qty": 5}]})
        self.assertEqual(st, 409, err)
        st, err = self.park("POST", f"/purchase/purchase-orders/{v02}/award", {"offer_id": "abc"})
        self.assertEqual(st, 400, "숫자가 아닌 견적 ID는 연결이 끊기지 않고 400")
        self.assertEqual(self.park("POST", f"/purchase/purchase-orders/{v01}/cancel", {"reason": "테스트"})[0], 200)
        lines, _ = self.lines()
        self.assertEqual(lines["MAT-100101"]["remaining"], 10)

        # 같은 견적요청서를 같은 공급사에 다시 보내면 번호를 붙인 새 발송 건
        st, again = self.park("POST", f"/purchase/rfqs/{rfq['rfq_id']}/suppliers", {"suppliers": [{"supplier": "V01"}]})
        self.assertEqual((st, again["documents"][0]["name"]), (201, docs["V01"]["name"] + "-2"), again)
        # 수정 견적(rev2)이 오면 rev1으로는 발주할 수 없다
        offer(v02, 112000)
        st, err = self.park("POST", f"/purchase/purchase-orders/{v02}/award", {"offer_id": o2})
        self.assertEqual(st, 409, err)
        self.assertIn("최신 견적", err["error"]["message"])

    def test_5_confirm_without_quote_and_po_mail(self):
        """Odoo 18 RFQ의 Confirm Order: 회신 견적 없이 거래처 단가표로 바로 발주하고, 발주서를 메일로 보낸다."""
        st, pr = self.kim("POST", "/purchase/purchase-requests", {"need_by": later(), "reason": "단가 계약품 보충",
                                                                  "lines": [{"item_code": "MAT-100101", "qty": 2}, {"item_code": "MAT-100102", "qty": 10}]})
        key = pr["request_key"]
        self.assertEqual(self.jung("POST", f"/purchase/purchase-requests/{key}/review", {})[0], 200)
        self.assertEqual(self.choi("POST", f"/purchase/purchase-requests/{key}/approve", {})[0], 200)
        st, made = self.park("POST", f"/purchase/purchase-requests/{key}/rfqs", {"suppliers": [{"supplier": "V01"}]})
        oid = made["documents"][0]["order_id"]
        st, rfq_mail = self.park("POST", "/mail/documents", {"order_id": oid})
        self.assertEqual(self.vf_park("POST", f"/purchase/purchase-orders/{oid}/confirm", {})[0], 404, "Ven:Fit은 발주를 확정하지 못한다")

        st, po = self.park("POST", f"/purchase/purchase-orders/{oid}/confirm", {})
        self.assertEqual((st, po["state"], po["award"]), (200, "purchase", None), po)
        self.assertEqual([ln["unit_minor"] for ln in po["lines"]], [120000, 3000], "V01 단가표")
        self.assertEqual(po["total"]["gross_minor"], 297000)
        self.assertTrue(po["confirmed_at"])
        self.assertEqual(sum(ln["remaining"] for ln in self.park("GET", f"/purchase/purchase-requests/{key}")[1]["lines"]), 0)
        self.assertIn(oid, [h["order_id"] for h in self.park("GET", "/purchase/purchase-history?supplier=V01")[1]])

        # 견적요청 메일은 닫히고, 발주서 메일은 확정된 문서에만 쓸 수 있다 (Ven:Fit은 못 쓴다)
        eventually(lambda: self.park("GET", f"/mail/documents/{rfq_mail['id']}")[1]["state"] == "closed")
        self.assertEqual(self.park("POST", "/mail/documents", {"order_id": oid})[0], 409)
        self.assertEqual(self.vf_park("POST", "/mail/documents", {"kind": "PO", "external_ref": "po-denied"})[0], 403)
        st, po_mail = self.park("POST", "/mail/documents", {"order_id": oid, "template": "PO"})
        self.assertEqual(st, 201, po_mail)
        self.assertIn("MAT-100101 2EA × 120,000원", po_mail["body"])
        for step, b in (("approve", {"approval_key": "vf-po", "revision": 1}), ("dispatch", {"outcome": "accepted"})):
            self.assertEqual(self.vf_park("POST", f"/mail/documents/{po_mail['id']}/{step}", b)[0], 403, f"Ven:Fit은 발주서 메일 {step} 불가")
        st, sent = self.park("POST", f"/mail/documents/{po_mail['id']}/approve", {"approval_key": f"po-{oid}", "revision": 1})
        self.assertEqual(self.park("POST", f"/mail/documents/{po_mail['id']}/dispatch", {"outcome": "accepted"})[1]["state"], "queued")
        self.assertEqual(self.park("GET", f"/purchase/purchase-orders/{oid}")[1]["state"], "purchase", "발주서 메일은 상태를 되돌리지 않는다")
        # 발주를 취소하면 아직 안 보낸 발주서 메일도 닫힌다
        draft = self.park("POST", "/mail/documents", {"order_id": oid, "template": "PO"})[1]
        self.assertEqual(self.park("POST", f"/purchase/purchase-orders/{oid}/cancel", {"reason": "테스트"})[0], 200)
        eventually(lambda: self.park("GET", f"/mail/documents/{draft['id']}")[1]["state"] == "closed")

        # 최소 수량을 못 채우면 쓸 단가가 없다 → 회신 견적으로 확정하라는 안내
        st, pr = self.kim("POST", "/purchase/purchase-requests", {"need_by": later(), "reason": "소량", "lines": [{"item_code": "MAT-100102", "qty": 5}]})
        key = pr["request_key"]
        self.jung("POST", f"/purchase/purchase-requests/{key}/review", {}); self.choi("POST", f"/purchase/purchase-requests/{key}/approve", {})
        oid = self.park("POST", f"/purchase/purchase-requests/{key}/rfqs", {"suppliers": [{"supplier": "V01"}]})[1]["documents"][0]["order_id"]
        st, err = self.park("POST", f"/purchase/purchase-orders/{oid}/confirm", {})
        self.assertEqual(st, 409, err)
        self.assertIn("회신 견적", err["error"]["message"])

    def test_9_inbox(self):
        st, inbox = self.park("GET", "/mail/inbox")
        self.assertEqual(st, 200, inbox)
        self.assertGreater(len(inbox), 30, "시연 데이터의 공급사 회신")
        self.assertEqual(inbox, sorted(inbox, key=lambda m: m["received_at"], reverse=True), "최근 것부터")
        quote = next(m for m in inbox if m["reply_to_template"] == "RFQ" and m["attachment_name"])
        self.assertTrue(quote["subject"].startswith("RE: [VDF디스플레이] 견적 요청"))
        mine = self.park("GET", f"/mail/inbox?order_id={quote['order_id']}")[1]
        self.assertIn(quote["id"], [m["id"] for m in mine])
        self.assertTrue(all(m["order_id"] == quote["order_id"] for m in mine))
        unread = next(m for m in inbox if m["read_at"] is None)
        st, m = self.park("POST", f"/mail/inbox/{unread['id']}/read", {})
        self.assertTrue(m["read_at"])
        self.assertEqual(self.park("POST", f"/mail/inbox/{unread['id']}/read", {})[1]["read_at"], m["read_at"], "처음 읽은 시각 유지")
        self.assertEqual(self.web("GET", f"/mail/inbox/{unread['id']}", X_Erp_User="C01/PT/lee")[0], 404, "다른 사업장 메일은 안 보인다")
        st, sent = self.park("GET", "/mail/documents")
        self.assertEqual(st, 200, sent)
        original = next(m for m in sent if m["id"] == quote["reply_to"])
        self.assertEqual(original["replies"], sum(m["reply_to"] == original["id"] for m in inbox), "보낸 메일의 회신 수")
        self.assertTrue(any(m["replies"] == 0 for m in sent), "회신 없는 보낸 메일도 있다")

if __name__ == "__main__":
    unittest.main()
