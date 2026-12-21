"""VDF: PR 양식(문서유형·품목별 납기·미등록 자재·첨부·2단계 승인)과 RFQ 작성 정책(PR별 RFQ 분리, 공급사별 응답, 부분·대체 견적).

아산 제1공장(AS) 시연 데이터 위에서 돈다: 요청 M12345 김민준, 1차 승인 M10021 이성민(설비보전팀 팀장),
2차 승인 P10007 박지현(구매팀), 구매 담당 P10031 박민수.
"""
import base64
import unittest

from tests.support import StaffClients, later, start


class VdfRfqTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.web = StaffClients(env["vdf_web"])

    def as_(self, login, m, p, b=None): return self.web[login](m, p, b)
    def buyer(self, *a): return self.as_("P10031", *a)

    def new_pr(self, lines, **extra):
        st, pr = self.web["M12345"]("POST", "/purchase/purchase-requests", {"need_by": later(), "reason": "시험 요청", "lines": lines, **extra})
        self.assertEqual(st, 201, pr)
        return pr

    def approved_pr(self, lines):
        key = self.new_pr(lines)["request_key"]
        self.assertEqual(self.as_("M10021", "POST", f"/purchase/purchase-requests/{key}/review", {"comment": "확인"})[0], 200)
        self.assertEqual(self.as_("P10007", "POST", f"/purchase/purchase-requests/{key}/approve", {})[0], 200)
        return key

    def rfq(self, body):
        st, r = self.buyer("POST", "/purchase/rfqs", {"title": "시험 견적", "due_at": f"{later(3)} 18:00", **body})
        self.assertEqual(st, 201, r)
        return r

    def test_demo_pr_and_rfq_from_policy_example(self):
        st, pr = self.buyer("GET", "/purchase/purchase-requests/PR-1043")
        self.assertEqual(st, 200, pr)
        self.assertEqual((pr["title"], pr["doc_type"]["label"], pr["dept"], pr["purchasing_dept"]), ("TFE 증착기 정기 보전 부품 구매", "설비 유지보수 자재", "MNT", "P100"))
        self.assertEqual([(ln["line_no"], ln["item_code"], ln["need_by"]) for ln in pr["lines"]],
                         [(10, "MAT-100110", "2026-12-24"), (20, "MAT-300106", "2026-12-24"), (30, None, "2026-12-28")])
        self.assertEqual(pr["lines"][2]["item_name"], "피라니 진공 게이지", "미등록 자재는 적힌 품목명")
        self.assertEqual([(a["step"], a["by"], a["comment"]) for a in pr["approvals"]],
                         [("1차 승인(팀장)", "M10021", "요청 내용 확인, 승인합니다."), ("2차 승인(구매팀)", "P10007", "구매 진행 가능")])
        self.assertEqual([f["filename"] for f in pr["attachments"]], ["TFE증착기_PM부품사양서.pdf", "TFE라인A_설비배치도.png"])
        self.assertEqual([r["name"] for r in pr["rfqs"]], ["RFQ-20261207-001"])
        st, r = self.buyer("GET", f"/purchase/rfqs/{pr['rfqs'][0]['id']}")
        self.assertEqual((r["type_label"], r["partial_ok"], r["valid_days"], r["request_keys"]), ("일반 물품 견적", True, 30, ["PR-1043"]))
        self.assertEqual([s["supplier"] for s in r["suppliers"]], ["V14", "V16", "V07"])
        st, f = self.buyer("GET", f"/purchase/attachments/{pr['attachments'][0]['id']}")
        self.assertTrue(base64.b64decode(f["content_base64"]).startswith(b"%PDF"))
        self.assertEqual(self.web["P20101"]("GET", f"/purchase/attachments/{pr['attachments'][0]['id']}")[0], 404, "다른 사업장은 못 연다")

    def test_pr_form_fields_and_two_step_approval(self):
        pr = self.new_pr([{"item_code": "MAT-100110", "qty": 2, "line_no": 10, "need_by": later(10), "equipment": "TFE 증착기 A"},
                          {"item_name": "피라니 진공 게이지", "specification": "5×10⁻⁴~1,000 Torr, DC 24V", "uom": "EA", "qty": 1, "line_no": 20}],
                         title="증착기 PM 부품", doc_type="ZCON", remark="급하지 않음",
                         attachments=[{"filename": "사양.txt", "mime_type": "text/plain", "content_base64": base64.b64encode(b"spec").decode()}])
        key = pr["request_key"]
        self.assertEqual((pr["doc_type"]["code"], pr["lines"][1]["item_code"], pr["lines"][0]["equipment"]), ("ZCON", None, "TFE 증착기 A"))
        big = base64.b64encode(b"0" * (4 * 1024 * 1024 + 1)).decode()
        for body, status in (({"attachments": [{"filename": "큰.bin", "mime_type": "application/octet-stream", "content_base64": big}]}, 413),
                             ({"doc_type": "ZZZZ"}, 400)):
            st, _ = self.web["M12345"]("POST", "/purchase/purchase-requests", {"need_by": later(), "reason": "x", "lines": [{"item_code": "MAT-100110", "qty": 1}], **body})
            self.assertEqual(st, status, body)
        self.assertEqual(self.web["M12345"]("POST", "/purchase/purchase-requests", {"need_by": later(), "reason": "x", "lines": [{"item_name": "규격 없음", "qty": 1}]})[0], 400, "미등록 자재는 규격·단위가 있어야 한다")
        # 1차 승인 = 요청 부서 팀장, 2차 승인 = 구매 담당 조직(P100)
        self.assertEqual(self.as_("P10007", "POST", f"/purchase/purchase-requests/{key}/review", {})[0], 403)
        st, got = self.as_("M10021", "POST", f"/purchase/purchase-requests/{key}/review", {"comment": "확인했습니다"})
        self.assertEqual((st, got["status"]["label"]), (200, "1차 승인(팀장)"))
        self.assertEqual(self.as_("M10021", "POST", f"/purchase/purchase-requests/{key}/approve", {})[0], 403)
        st, got = self.as_("P10007", "POST", f"/purchase/purchase-requests/{key}/approve", {})
        self.assertEqual([a["comment"] for a in got["approvals"]], ["확인했습니다", "2차 승인(구매팀)"])

    def test_rfq_rejects_multiple_requisitions(self):
        a = self.approved_pr([{"item_code": "MAT-100110", "qty": 4, "line_no": 10},
                              {"item_code": "MAT-300106", "qty": 2, "line_no": 20}])
        b = self.approved_pr([{"item_code": "MAT-100110", "qty": 3, "line_no": 10}])
        status, error = self.buyer("POST", "/purchase/rfqs", {
            "rfq_type": "STANDARD", "title": "다중 PR", "due_at": later(3),
            "lines": [{"request_key": a, "request_line": 10}, {"request_key": b, "request_line": 10}],
            "suppliers": [{"supplier": "V14"}],
        })
        self.assertEqual((status, error["error"]["code"]), (422, "RFQ_INPUT_INVALID"))
        for item, supplier in ((10, "V14"), (20, "V16")):
            self.rfq({"rfq_type": "STANDARD", "lines": [{"request_key": a, "request_line": item}],
                      "suppliers": [{"supplier": supplier}]})
        self.assertEqual(len(self.buyer("GET", f"/purchase/purchase-requests/{a}")[1]["rfqs"]), 2)
        self.assertEqual(self.buyer("GET", f"/purchase/purchase-requests/{b}")[1]["rfqs"], [])

    def test_responses_partial_substitute_and_unregistered_award(self):
        key = self.approved_pr([{"item_code": "MAT-100110", "qty": 2, "line_no": 10},
                                {"item_name": "피라니 진공 게이지", "specification": "5×10⁻⁴~1,000 Torr, DC 24V, 0~10V", "uom": "EA", "qty": 1, "line_no": 20}])
        r = self.rfq({"rfq_type": "STANDARD", "partial_ok": False, "suppliers": [{"supplier": "V07"}],
                      "lines": [{"request_key": key, "request_line": 10, "substitute_ok": False}, {"request_key": key, "request_line": 20}]})
        doc = r["documents"][0]["order_id"]
        ln10 = {"order_line": 10, "offered_qty": 2, "unit_minor": 110000, "delivery_on": later(14)}
        ln20 = {"order_line": 20, "offered_qty": 1, "unit_minor": 55000, "delivery_on": later(14), "is_substitute": True, "offered_product": "피라니 게이지 PG-100", "maker": "가상센서"}
        post = lambda body: self.buyer("POST", f"/purchase/purchase-orders/{doc}/offers", {"external_number": "Q-7", "valid_till": later(30), **body})
        self.assertEqual(post({"lines": [ln20]})[0], 409, "부분 견적 불가")
        self.assertEqual(post({"lines": [{**ln10, "is_substitute": True, "offered_product": "다른 실린더"}, ln20]})[0], 409, "대체품 불가 품목")
        self.assertEqual(post({"lines": [ln10, ln20], "meets": False})[0], 400, "미충족이면 예외사항 필수")
        st, o = post({"lines": [ln10, ln20], "tax_included": True, "shipping_minor": 5000, "payment_terms": "월말 마감 30일"})
        self.assertEqual(st, 201, o)
        self.assertEqual(([ln["unit_minor"] for ln in o["lines"]], o["total"]["charges_minor"], o["lines"][1]["is_substitute"]), ([100000, 50000], 5000, True))
        # 미등록 자재는 기준정보에 등록한 자재코드를 지정해야 발주된다
        award = lambda body: self.buyer("POST", f"/purchase/purchase-orders/{doc}/award", {"offer_id": o["offer_id"], **body})
        st, err = award({})
        self.assertEqual(st, 409, err)
        self.assertIn("미등록 자재", err["error"]["message"])
        self.assertEqual(self.web["admin"]("PUT", "/master/admin/items", {"code": "MAT-500110", "name": "피라니 진공 게이지", "specification": "5×10⁻⁴~1,000 Torr, DC 24V, 0~10V", "uom_code": "EA"})[0], 200)
        st, po = award({"lines": [{"order_line": 10}, {"order_line": 20, "item_code": "MAT-500110"}]})
        self.assertEqual((st, [ln["item_code"] for ln in po.get("lines", [])]), (200, ["MAT-100110", "MAT-500110"]), po)
        self.assertIn("MAT-500110", [h["item_code"] for h in self.web["P10031"]("GET", "/purchase/purchase-history?supplier=V07")[1]])

    def test_capex_requirements_and_responses(self):
        key = self.approved_pr([{"item_code": "MAT-100110", "qty": 1, "line_no": 10}])
        line = {"request_key": key, "request_line": 10, "attrs": {"tech_spec": "사양서 참조"}, "applies": ["install"]}
        head = {"rfq_type": "CAPEX", "attrs": {"warranty": "2년", "acceptance": "시운전 후 검수", "cost_breakdown": True}}
        st, err = self.buyer("POST", "/purchase/rfqs", {**head, "title": "t", "due_at": later(3), "attrs": {"warranty": "2년"}, "lines": [line]})
        self.assertEqual((st, err["error"].get("missing")), (400, ["검수 기준", "세부 비용 명세 요청"]))
        st, err = self.buyer("POST", "/purchase/rfqs", {**head, "title": "t", "due_at": later(3), "lines": [line]})
        self.assertEqual((st, err["error"].get("missing")), (400, ["설치 및 시운전 요구사항"]), "설치가 해당 있으면 필수")
        r = self.rfq({**head, "lines": [{**line, "attrs": {"tech_spec": "사양서 참조", "install": "현장 설치·시운전 포함"}}], "suppliers": [{"supplier": "V14"}]})
        self.assertEqual(r["unit_label"], "장비 가격")
        doc = r["documents"][0]["order_id"]
        base = {"order_line": 10, "offered_qty": 1, "unit_minor": 9000000, "delivery_on": later(30)}
        post = lambda attrs: self.buyer("POST", f"/purchase/purchase-orders/{doc}/offers", {"external_number": "C-1", "valid_till": later(30), "lines": [{**base, "attrs": attrs}]})
        st, err = post({"performance_ok": True, "warranty_period": "2년"})
        self.assertEqual((st, err["error"].get("missing")), (400, ["설치비", "시운전 비용"]))
        st, o = post({"performance_ok": True, "warranty_period": "2년", "install_minor": 300000, "commissioning_minor": 200000})
        self.assertEqual((st, o["total"]["charges_minor"]), (201, 500000), o)
        from vdf.common import doc_no  # 서비스 주소를 읽는 모듈이라 start() 뒤에 가져온다
        history = [h["reason"] for h in self.buyer("GET", f"/purchase/purchase-orders/{doc}")[1]["history"]]
        self.assertEqual(history[0], f"{doc_no('RFQ', doc)} 발송 건 생성 (V14)", "변경 기록에는 내부 이름 대신 SAP RFQ 번호")

    def test_rfq_mail_body_follows_policy_and_hides_pr_link(self):
        st, mail = self.web["P10031"]("POST", "/mail/documents", {"order_id": 1})
        self.assertEqual(st, 201, mail)
        self.assertEqual(mail["subject"], "[VDF디스플레이] 견적 요청 7000000001", "내부 이름(RFQ-…-V14) 대신 SAP RFQ 번호")
        for text in ("견적요청서 7000000001 (일반 물품 견적)", "견적 제출 기한: 2026-12-10 18:00", "구매기업: VDF디스플레이", "30. 피라니 진공 게이지",
                     "[회신 항목]", "- 배송비 및 부가가치세 포함 여부 명시"):
            self.assertIn(text, mail["body"])
        self.assertNotIn("PR-", mail["body"], "PR 연결은 공급사에게 보이지 않는다")
        self.assertEqual(mail["recipient"], "sales@v14.example")


if __name__ == "__main__":
    unittest.main()
