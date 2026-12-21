"""VDF 직원 화면용 읽기 경로: 인터페이스 처리 결과 목록, 견적판 이력, 연계 메일 표시와 승인 차단."""
import sqlite3
import unittest
from contextlib import closing
from datetime import date
from unittest.mock import patch

from tests.support import Client, later, start
from tests.test_vdf_sap import AWARD, MOCK, PR_HEADER, QUOTE, filtered, pr_body

RECEIPTS = "/purchase/integration-documents"


class StaffViewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.api = Client(env["vdf"].removesuffix("/api"), {"X-Api-Key": "vdf-demo-key", "X-Erp-User": "C01/IC/park"})
        cls.park = Client(env["vdf_web"], {"X-Erp-User": "C01/IC/park"})
        cls.lee = Client(env["vdf_web"], {"X-Erp-User": "C01/PT/lee"})
        cls.kim = Client(env["vdf_web"], {"X-Erp-User": "C01/IC/kim"})
        cls.db_path = env["data"] / "vdf.purchase.sqlite3"

    def create_pr(self, ref):
        from vdf.common import doc_id  # 서비스 주소를 읽는 모듈이라 start() 뒤에 가져온다
        status, body = self.api("POST", PR_HEADER, pr_body(ref), X_Erp_User="C01/IC/kim")
        self.assertEqual(status, 201, body)
        pr = body["d"]["PurchaseRequisition"]
        for step, user in (("review", "jung"), ("approve", "choi")):
            self.assertEqual(self.park("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/{step}", {}, X_Erp_User=f"C01/IC/{user}")[0], 200)
        return pr

    def mail_draft(self, pr, ref):
        status, mail = self.api("POST", "/api/mail/documents", {
            "external_ref": ref, "kind": "RFQ", "purchase_requisition": pr, "items": ["00001", "00002"], "supplier": "V01",
            "contact_code": "S1", "currency": "KRW", "submission_deadline": later(4), "subject": "견적 요청",
            "body": "납기와 단가를 확인해 주세요.", "recipient": "sales@hangyeol.example"})
        self.assertEqual(status, 201, mail)
        return mail

    def sent_rfq(self, pr, ref):
        mail = self.mail_draft(pr, ref)
        approval = {"approval_key": ref, "revision": 1}
        self.assertEqual(self.api("POST", f"/api/mail/documents/{mail['id']}/approve", approval)[0], 200)
        with patch("vdf.mail.sap_outbound.smtp_send", return_value=("accepted", None)):
            status, sent = self.api("POST", f"/api/mail/documents/{mail['id']}/dispatch", approval)
        self.assertEqual(status, 200, sent)
        return sent["request_for_quotation"]

    def quote(self, pr, rfq, ref, **changes):
        items = [{"ExternalItemID": str(n), "RequestForQuotationItem": f"{n:05d}", "PurchaseRequisition": pr,
                  "PurchaseRequisitionItem": f"{n:05d}", "ScheduleLineOrderQuantity": "10", "OrderQuantityUnit": "EA",
                  "PriceBasisQuantity": "1", "NetPriceAmount": "120000", "QuotedTotalAmount": "1200000",
                  "ScheduleLineDeliveryDate": later(10)} for n in (1, 2)]
        return {"ExternalReference": ref, "ApprovalReference": "approved:" + ref, "RequestForQuotation": rfq, "Supplier": "V01",
                "SupplierQuotationExternalID": "V01-Q1", "Currency": "KRW", "QuotationSubmissionDate": date.today().isoformat(),
                "BindingPeriodValidityEndDate": later(30), "Items": items, **changes}

    def refs(self, client, query=""):
        status, body = client("GET", RECEIPTS + query)
        self.assertEqual(status, 200, body)
        return {r["ExternalReference"]: r for r in body}

    def test_integration_documents_list_scope_filters_and_bad_input(self):
        from vdf.common import doc_id, doc_no
        pr = self.create_pr("staff-receipt-pr")
        rfq = self.sent_rfq(pr, "staff-receipt-mail")
        status, accepted = self.api("POST", QUOTE, self.quote(pr, rfq, "staff-receipt-q1"))
        self.assertEqual(status, 201, accepted)
        self.assertEqual(self.api("POST", QUOTE, self.quote(pr, "9999999999", "staff-receipt-bad"))[0], 422)
        award = {"ExternalReference": "staff-receipt-award", "ApprovalReference": "ok", "SupplierQuotation": accepted["SupplierQuotation"], "Revision": 1,
                 "Note": "납기 충족", "Items": [{"SupplierQuotationItem": "00001", "PurchaseRequisition": pr,
                                              "PurchaseRequisitionItem": "00001", "AwardedQuantity": "6"}]}
        self.assertEqual(self.api("POST", AWARD, award, If_Match='"rev-1"')[0], 200)
        with closing(sqlite3.connect(self.db_path)) as db, db:  # #67 시절 구형 거절 접수. 바깥은 닫기, 안쪽은 커밋
            db.execute("INSERT INTO integration_document(company,site,document_type,external_ref,request_no,vendor,content_hash,status,http_status,error_json,processed_at) "
                       "VALUES ('C01','IC','quote','staff-receipt-legacy','PR-1','V01','x','rejected',409,'{\"code\":\"OLD\",\"message\":\"구형 거절\"}','2026-01-02 03:04:05')")
        mine = {"staff-receipt-q1", "staff-receipt-bad", "staff-receipt-award", "staff-receipt-legacy"}

        found = self.refs(self.park)
        self.assertLessEqual(mine, set(found))
        gateway = self.api("GET", filtered(MOCK + "/A_IntegrationDocument", ExternalReference="staff-receipt-q1"))[1]
        self.assertEqual(found["staff-receipt-q1"], gateway["d"]["results"][0])
        self.assertEqual(found["staff-receipt-q1"]["SupplierQuotation"], doc_no("QTN", doc_id("RFQ", rfq)), "직원 목록도 견적 번호 범위")
        self.assertEqual((found["staff-receipt-bad"]["Status"], found["staff-receipt-bad"]["LogMessage"][0]["LogMessageCode"]), ("rejected", "RFQ_NOT_PUBLISHED"))
        self.assertEqual((found["staff-receipt-legacy"]["ReceivedAt"], found["staff-receipt-legacy"]["LogMessage"][0]["LogMessageText"]),
                         ("2026-01-02T03:04:05Z", "구형 거절"))
        self.assertEqual(mine & set(self.refs(self.park, "?operation=AWARD")), {"staff-receipt-award"})
        self.assertEqual(mine & set(self.refs(self.park, "?status=rejected")), {"staff-receipt-bad", "staff-receipt-legacy"})
        self.assertEqual(mine & set(self.refs(self.park, "?from=2026-01-02&to=2026-01-02")), {"staff-receipt-legacy"})
        self.assertEqual(mine & set(self.refs(self.park, f"?from={date.today()}&operation=QUOTE&status=accepted")), {"staff-receipt-q1"})
        self.assertFalse(mine & set(self.refs(self.lee)))
        self.assertFalse(mine & set(self.refs(Client(self.park.base, {"X-Erp-User": "C02/IC/han"}))))
        for bad in ("?from=2026-13-01", "?to=20261220", "?operation=quote", "?status=ok"):
            self.assertEqual(self.park("GET", RECEIPTS + bad)[0], 400, bad)
        self.assertEqual(self.kim("GET", RECEIPTS)[0], 403)
        self.assertEqual(self.api("GET", "/api/purchase/integration-documents")[0], 404)  # 게이트웨이에는 없다

    def test_quotation_history_for_staff(self):
        from vdf.common import doc_id, doc_no
        pr = self.create_pr("staff-history-pr")
        rfq = self.sent_rfq(pr, "staff-history-mail")
        status, first = self.api("POST", QUOTE, self.quote(pr, rfq, "staff-history-r1"))
        self.assertEqual(status, 201, first)
        revised = self.quote(pr, rfq, "staff-history-r2", SupplierQuotation=first["SupplierQuotation"])
        revised["Items"][0]["NetPriceAmount"] = "110000"
        self.assertEqual(self.api("POST", QUOTE, revised, If_Match='"rev-1"')[0], 200)
        path = f"/purchase/purchase-orders/{doc_id('RFQ', rfq)}/quotation-history"
        status, history = self.park("GET", path)
        self.assertEqual(status, 200, history)
        self.assertEqual([(h["Revision"], h["ExternalReference"], h["Items"][0]["NetPriceAmount"], h["SupplierQuotation"]) for h in history],
                         [(1, "staff-history-r1", "120000", first["SupplierQuotation"]), (2, "staff-history-r2", "110000", first["SupplierQuotation"])])
        self.assertEqual(self.lee("GET", path)[0], 404)
        self.assertEqual(self.kim("GET", path)[0], 403)
        status, made = self.park("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/rfqs", {"suppliers": [{"supplier": "V02"}], "line_nos": [1]})
        self.assertEqual(status, 201, made)
        order = made["documents"][0]["order_id"]
        self.assertEqual(self.park("GET", f"/purchase/purchase-orders/{order}/quotation-history"), (200, []))
        status, offer = self.park("POST", f"/purchase/purchase-orders/{order}/offers", {"external_number": "STAFF-1", "valid_till": later(30),
                                  "lines": [{"order_line": 1, "offered_qty": 4, "unit_minor": 100, "delivery_on": later(10)}]})
        self.assertEqual((status, offer["quotation_no"]), (201, doc_no("QTN", order)), offer)
        history = self.park("GET", f"/purchase/purchase-orders/{order}/quotation-history")[1]
        self.assertEqual([(h["Revision"], h["ExternalReference"], h["SupplierQuotationExternalID"]) for h in history], [(1, None, "STAFF-1")])

    def test_linked_mail_shows_reference_and_staff_cannot_approve(self):
        from vdf.common import doc_id
        pr = self.create_pr("staff-linked-mail-pr")
        linked = self.mail_draft(pr, "staff-linked-mail")
        path = f"/mail/documents/{linked['id']}"
        self.assertEqual(self.park("GET", path)[1]["external_ref"], "staff-linked-mail")
        status, err = self.park("POST", path + "/approve", {"approval_key": "staff-key", "revision": 1})
        self.assertEqual(status, 409, err)
        self.assertEqual(self.park("GET", path)[1]["state"], "draft")
        self.assertEqual(self.api("POST", f"/api{path}/approve", {"approval_key": "staff-linked-mail", "revision": 1})[0], 200)
        status, made = self.park("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/rfqs", {"suppliers": [{"supplier": "V02"}]})
        self.assertEqual(status, 201, made)
        status, own = self.park("POST", "/mail/documents", {"order_id": made["documents"][0]["order_id"]})
        self.assertEqual((status, own["external_ref"]), (201, None))


if __name__ == "__main__":
    unittest.main()
