"""도담푸드: 청구품의 양식 항목·결재 이력, 견적요청서(RFQ) → 공급사 응답 → 견적 단가(quote) 발주, 미등록 품목 지정,
관리자가 바꾸는 견적요청 작성 정책(버전).

정책 표는 VDF와 같아서(test_rfq_policy) 여기서는 도담의 흐름과 규칙만 본다. 직원 일은 직원용 진입점(web)으로 부른다.
"""
import base64
import unittest

from dodam.purchase import policy
from tests.support import StaffClients, Client, later, start

POLICY = "/purchase/sites/HQ/admin/rfq-policy"  # 기준정보 관리자 E0001 은 본사(HQ)에서 관리 권한이 있다


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def levels(p: dict) -> dict:
    """정책 응답을 저장할 때 보내는 모양 {require: {키: 'OROO'}, respond: {...}} 로."""
    return {side: {f["key"]: "".join(f["levels"].values()) for f in p[side]} for side in ("require", "respond")}


class DodamRfqTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.web = StaffClients(env["dodam_web"])
        cls.api = Client(env["dodam"], {"Authorization": "Bearer dodam-demo-token"})

    def as_(self, emp, m, p, b=None):
        return self.web[emp](m, p, b)

    def request(self, **extra) -> dict:
        """생산팀이 올리고 결재권자가 승인한 청구품의: 1 등록 품목(SV-50 4개), 2 미등록 품목(위생 압력계 3개)."""
        body = {"reason": "CIP 라인 계측 보강", "title": "CIP 라인 밸브·압력계 교체", "doc_type": "ZMNT", "need_by": later(20), "remark": "위생 등급 필수",
                "lines": [{"item_code": "SV-50", "qty": 4, "equipment": "CIP 1라인", "note": "기존 사양 동일"},
                          {"item_name": "위생 압력계", "spec": "0~10 bar, 클램프 50A", "uom_code": "EA", "qty": 3, "need_by": later(25)}],
                "attachments": [{"filename": "계측 사양.txt", "mime_type": "text/plain", "content_base64": b64(b"0~10 bar")}], "submit": True, **extra}
        st, r = self.as_("E1001", "POST", "/purchase/sites/IC/approval-requests", body)
        self.assertEqual(st, 201, r)
        st, r = self.as_("E2002", "POST", f"/purchase/sites/IC/approval-requests/{r['request_no']}/approve", {"comment": "계측 보강 필요 확인"})
        self.assertEqual(st, 200, r)
        return r

    def rfq(self, no: str, **extra) -> dict:
        body = {"rfq_type": "STANDARD", "title": "CIP 라인 부품 견적 요청", "due_at": later(3) + " 18:00", "vendors": ["V100", "V200"],
                "lines": [{"source_request": no, "source_line": 1}, {"source_request": no, "source_line": 2}], **extra}
        st, r = self.as_("E2001", "POST", "/purchase/sites/IC/rfqs", body)
        self.assertEqual(st, 201, r)
        return r

    def respond(self, rfq_no, vendor, lines, **extra):
        return self.as_("E2001", "POST", f"/purchase/sites/IC/rfqs/{rfq_no}/vendors/{vendor}/responses",
                        {"quote_no": f"Q-{vendor}", "valid_till": later(30), "lines": lines, **extra})

    def save_policy(self, require=None, respond=None, note="테스트"):
        """지금 수준표에서 준 항목만 바꿔 새 버전으로 저장한다."""
        body = levels(self.as_("E0001", "GET", POLICY)[1])
        body["require"].update(require or {})
        body["respond"].update(respond or {})
        return self.as_("E0001", "PUT", POLICY, {"note": note, **body})

    def test_policy_admin(self):
        """견적요청정책은 기준정보 관리자만 바꾸고, 모든 항목을 4글자로, 응답의 조건부는 기준 항목이 있을 때만, 바뀐 것이 있을 때만 새 버전."""
        self.assertEqual(self.as_("E2001", "GET", "/purchase/sites/IC/admin/rfq-policy")[0], 403, "구매팀은 정책을 못 바꾼다")
        st, v1 = self.as_("E2001", "GET", "/purchase/sites/IC/rfq-policy?version=1")
        self.assertEqual((st, levels(v1)["require"]), (200, {f[0]: f[4] for f in policy.REQUIRE}), "버전 1은 정책 문서 기본값")
        st, cur = self.as_("E0001", "GET", POLICY)
        self.assertEqual((st, cur["history"][-1]["version"], cur["history"][-1]["created_by"]), (200, 1, "SYSTEM"))
        full = levels(cur)
        for bad in ({**full, "require": {k: v for k, v in full["require"].items() if k != "warranty"}},  # 빠진 항목
                    {**full, "require": {**full["require"], "warranty": "OORX"}},  # R·O·C·- 아님
                    {**full, "require": {**full["require"], "nope": "OOOO"}},  # 없는 항목
                    {**full, "respond": {**full["respond"], "maintenance": "--C-"}},  # 기준 항목 없는 응답 조건부
                    full):  # 바뀐 것 없음
            self.assertEqual(self.as_("E0001", "PUT", POLICY, bad)[0], 400, bad)

    def test_policy_version_applies(self):
        """정책을 바꾸면 새 견적요청서부터 새 버전으로 검사하고, 이미 만든 견적요청서는 만든 때의 버전으로 응답을 받는다."""
        no = self.request()["request_no"]
        line = {"source_request": no, "source_line": 1}
        capex = dict(rfq_type="CAPEX", attrs={"warranty": "1년", "acceptance": "시운전 확인", "cost_breakdown": True},
                     lines=[{**line, "attrs": {"tech_spec": "도면 참조"}}])
        old = self.rfq(no, **capex)
        st, v2 = self.save_policy(require={"warranty": "RORR"}, respond={"maintenance": "--R-"}, note="설비 유지보수 조건 필수")
        self.assertEqual((st, v2["version"], v2["history"][0]["note"]), (200, old["policy_version"] + 1, "설비 유지보수 조건 필수"), v2)
        self.addCleanup(lambda: self.assertEqual(self.save_policy(require={"warranty": "OORR"}, respond={"maintenance": "--O-"}, note="되돌림")[0], 200))
        st, err = self.as_("E2001", "POST", "/purchase/sites/IC/rfqs", {"rfq_type": "STANDARD", "title": "견적", "due_at": later(3), "lines": [line]})
        self.assertEqual((st, err["error"]["missing"]), (400, ["품질보증 요구사항"]), "새 버전: 일반 물품도 품질보증 필수")
        self.assertEqual(self.rfq(no, attrs={"warranty": "1년"}, lines=[line])["policy_version"], v2["version"])
        resp = [{"line_no": 10, "offered_qty": 4, "unit_price_minor": 100000, "delivery_on": later(20), "attrs": {"performance_ok": True, "warranty_period": "2년"}}]
        self.assertEqual(self.respond(old["rfq_no"], "V100", resp)[0], 201, "만든 때(v1)의 정책: 유지보수 조건은 선택")
        st, err = self.respond(self.rfq(no, **capex)["rfq_no"], "V100", resp)
        self.assertEqual((st, err["error"]["missing"]), (400, ["유지보수 조건"]), "새 버전으로 만든 설비 견적은 유지보수 조건 필수")

    def test_request_form_and_history(self):
        r = self.request()
        self.assertEqual((r["title"], r["doc_type"]["label"], r["dept"], r["purchasing_org"], r["remark"]),
                         ("CIP 라인 밸브·압력계 교체", "설비 유지보수 자재", "생산팀", "구매팀", "위생 등급 필수"))
        l1, l2 = r["lines"]
        self.assertEqual((l1["item_code"], l1["equipment"], l1["need_by"]), ("SV-50", "CIP 1라인", r["need_by"]), "라인 납기를 비우면 최종 납기")
        self.assertEqual((l2["item_code"], l2["item_name"], l2["uom_code"], l2["need_by"]), (None, "위생 압력계", "EA", later(25)))
        self.assertEqual([(h["label"], h["emp"]) for h in r["history"]], [("작성", "E1001"), ("상신", "E1001"), ("승인", "E2002")])
        self.assertEqual(r["history"][-1]["comment"], "계측 보강 필요 확인")
        att = r["attachments"][0]
        st, f = self.as_("E2002", "GET", f"/purchase/sites/IC/attachments/{att['id']}")
        self.assertEqual((st, base64.b64decode(f["content_base64"])), (200, b"0~10 bar"))
        self.assertEqual(self.as_("E9001", "GET", f"/purchase/sites/IC/attachments/{att['id']}")[0], 403, "안성 사번은 인천 첨부를 못 봄")
        for bad, status in (({"doc_type": "ZZZ"}, 400), ({"lines": [{"item_name": "압력계", "qty": 1}]}, 400),
                            ({"attachments": [{"filename": "big.bin", "mime_type": "x", "content_base64": b64(b"0" * (4 * 1024 * 1024 + 1))}]}, 413)):
            st, err = self.as_("E1001", "POST", "/purchase/sites/IC/approval-requests", {"reason": "x", "lines": [{"item_code": "SV-50", "qty": 1}], **bad})
            self.assertEqual(st, status, (bad, err))
        st, seeded = self.as_("E2002", "GET", "/purchase/sites/IC/approval-requests/QP20261201001")
        self.assertEqual([h["label"] for h in seeded["history"]], ["작성", "상신", "승인"], "시드 품의에도 결재 이력이 있다")

    def test_rfq_response_and_quote_order(self):
        r = self.request()
        no = r["request_no"]
        self.assertEqual(self.as_("E1001", "POST", "/purchase/sites/IC/rfqs", {"rfq_type": "STANDARD", "title": "x", "due_at": later(3), "lines": []})[0], 403,
                         "생산팀은 견적요청 권한 없음")
        self.assertEqual(self.api("POST", "/purchase/sites/IC/rfqs", {}, X_Emp_No="E2001")[0], 404, "Ven:Fit 외부 API 에는 견적요청 경로가 없다")
        st, err = self.as_("E2001", "POST", "/purchase/sites/IC/rfqs", {"rfq_type": "STANDARD", "title": "x", "due_at": later(3),
                                                                       "lines": [{"source_request": no, "source_line": 1, "qty": 5}]})
        self.assertEqual(st, 409, "잔량(4)보다 많이 견적요청할 수 없다")
        q = self.rfq(no)
        self.assertRegex(q["rfq_no"], r"^RFQ-\d{8}-\d{3}$")
        self.assertEqual([(ln["line_no"], ln["item_code"], ln["item_name"], ln["ship_to"]) for ln in q["lines"]],
                         [(10, "SV-50", "위생 버터플라이 밸브", "인천 1공장"), (20, None, "위생 압력계", "인천 1공장")])
        st, after = self.as_("E2001", "GET", f"/purchase/sites/IC/approved-requests/{no}")
        self.assertEqual([x["rfq_no"] for x in after["rfqs"]], [q["rfq_no"]])

        sent = self.as_("E2001", "POST", f"/purchase/sites/IC/rfqs/{q['rfq_no']}/vendors/V100/sent", {})[1]
        first = next(v for v in sent["vendors"] if v["vendor_code"] == "V100")["sent_at"]
        again = self.as_("E2001", "POST", f"/purchase/sites/IC/rfqs/{q['rfq_no']}/vendors/V100/sent", {})[1]
        self.assertEqual(next(v for v in again["vendors"] if v["vendor_code"] == "V100")["sent_at"], first, "다시 눌러도 처음 발송 기록")
        self.assertEqual(self.as_("E2001", "POST", f"/purchase/sites/IC/rfqs/{q['rfq_no']}/vendors/V999/sent", {})[0], 404)

        # 응답: V100 은 두 품목(압력계는 대체품), V200 은 밸브만(부분 견적), 세금 포함 단가로 받음
        st, v100 = self.respond(q["rfq_no"], "V100", [{"line_no": 10, "offered_qty": 4, "unit_price_minor": 93000, "delivery_on": later(10)},
                                                    {"line_no": 20, "offered_qty": 3, "unit_price_minor": 52000, "delivery_on": later(12),
                                                     "is_substitute": True, "offered_product": "위생 압력계 SG-10 (동등품)"}], shipping_minor=20000)
        self.assertEqual(st, 201, v100)
        self.assertEqual((v100["supply_amount_minor"], v100["charges_minor"]), (4 * 93000 + 3 * 52000, 20000))
        st, v200 = self.respond(q["rfq_no"], "V200", [{"line_no": 10, "offered_qty": 4, "unit_price_minor": 99000, "delivery_on": later(9)}], tax_included=True)
        self.assertEqual((st, v200["lines"][0]["unit_price_minor"], [ln["line_no"] for ln in v200["lines"]]), (201, 90000, [10]))
        for n, bad in ((30, {}), (10, {"meets": False})):  # RFQ 에 없는 품목, 요구조건 미충족인데 예외사항 없음
            self.assertEqual(self.respond(q["rfq_no"], "V200", [{"line_no": n, "offered_qty": 1, "unit_price_minor": 1, "delivery_on": later(9)}], **bad)[0], 400, (n, bad))

        def po(vendor, lines):
            return self.as_("E2001", "POST", "/purchase/sites/IC/purchase-orders", {"vendor_code": vendor, "lines": lines})
        quote10 = {"source_request": no, "source_line": 1, "qty": 4, "price_basis": "quote", "quote_response": v200["response_id"], "quote_line": 10}
        self.assertEqual(po("V100", [quote10])[0], 409, "다른 거래처의 견적")
        self.assertEqual(po("V200", [{**quote10, "qty": 5}])[0], 409, "견적·잔량보다 많이")
        self.assertEqual(po("V200", [{**quote10, "source_line": 2, "qty": 1}])[0], 409, "다른 품의 라인의 견적")
        st, order = po("V200", [quote10])
        self.assertEqual(st, 201, order)
        ln = order["lines"][0]
        self.assertEqual((ln["price_basis"], ln["unit_price_minor"], ln["quote"]["rfq_no"], order["supply_amount_minor"]), ("quote", 90000, q["rfq_no"], 360000))

        # 미등록 품목(압력계)은 품목코드를 지정해야 발주된다
        quote20 = {"source_request": no, "source_line": 2, "qty": 3, "price_basis": "quote", "quote_response": v100["response_id"], "quote_line": 20}
        st, err = po("V100", [quote20])
        self.assertEqual(st, 409, err)
        self.assertIn("미등록", err["error"]["message"])
        self.assertEqual(self.as_("E0001", "PUT", "/master/sites/HQ/admin/items", {"item_code": "PG-10", "name": "위생 압력계", "spec": "SG-10, 0~10 bar", "uom_code": "EA"})[0], 200)
        st, v100b = self.respond(q["rfq_no"], "V100", [{"line_no": 20, "offered_qty": 3, "unit_price_minor": 51000, "delivery_on": later(12)}])
        self.assertEqual((st, v100b["revision"]), (201, 2))
        self.assertEqual(po("V100", [{**quote20, "item_code": "PG-10"}])[0], 409, "지난 회차 응답으로는 발주하지 않는다")
        st, order = po("V100", [{**quote20, "item_code": "PG-10", "quote_response": v100b["response_id"]}])
        self.assertEqual((st, order["lines"][0]["item_code"], order["lines"][0]["unit_price_minor"]), (201, "PG-10", 51000), order)
        st, r = self.as_("E2001", "GET", f"/purchase/sites/IC/approved-requests/{no}")
        self.assertEqual(([x["remaining"] for x in r["lines"]], r["lines"][1]["item_code"], r["history"][-1]["label"]), ([0, 0], "PG-10", "자재지정"))
        hist = self.api("GET", "/purchase/sites/IC/purchase-history?item=PG-10", X_Emp_No="E2001")[1]
        self.assertEqual((hist[0]["price_basis"], hist[0]["unit_price_minor"]), ("quote", 51000), "Ven:Fit 이 보는 이력에도 견적 단가가 남는다")

    def test_capex_rules(self):
        no = self.request()["request_no"]
        line = {"source_request": no, "source_line": 1}
        st, err = self.as_("E2001", "POST", "/purchase/sites/IC/rfqs", {"rfq_type": "CAPEX", "title": "설비 견적", "due_at": later(3), "lines": [line]})
        self.assertEqual((st, err["error"]["missing"]), (400, ["품질보증 요구사항", "검수 기준", "세부 비용 명세 요청"]))
        q = self.rfq(no, rfq_type="CAPEX", partial_ok=False, attrs={"warranty": "1년", "acceptance": "시운전 확인", "cost_breakdown": True},
                     lines=[{**line, "attrs": {"tech_spec": "도면 참조", "install": "현장 설치 포함"}}])
        self.assertEqual((q["unit_label"], q["lines"][0]["attrs"]["install"]), ("장비 가격", "현장 설치 포함"))
        base = {"line_no": 10, "offered_qty": 4, "unit_price_minor": 100000, "delivery_on": later(20), "attrs": {"performance_ok": True, "warranty_period": "2년"}}
        st, err = self.respond(q["rfq_no"], "V100", [base])
        self.assertEqual((st, err["error"]["missing"]), (400, ["설치비", "시운전 비용"]), "설치 요구가 있으면 설치비·시운전비가 필수")
        self.assertEqual(self.respond(q["rfq_no"], "V100", [{**base, "offered_qty": 2, "attrs": {**base["attrs"], "install_minor": 0, "commissioning_minor": 0}}])[0], 409,
                         "부분 견적 불가")
        st, ok = self.respond(q["rfq_no"], "V100", [{**base, "attrs": {**base["attrs"], "install_minor": 300000, "commissioning_minor": 100000}}])
        self.assertEqual((st, ok["charges_minor"]), (201, 400000))


if __name__ == "__main__":
    unittest.main()
