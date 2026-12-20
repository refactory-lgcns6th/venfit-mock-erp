import json
import sqlite3
import unittest
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import urlencode
from unittest.mock import patch

from tests.support import Client, later, start

ODATA = "/sap/opu/odata/sap"
PR = ODATA + "/API_PURCHASEREQ_PROCESS_SRV"
PR_HEADER = PR + "/A_PurchaseRequisitionHeader"
RFQ = ODATA + "/API_RFQ_PROCESS_SRV"
QTN = ODATA + "/API_QTN_PROCESS_SRV"
MOCK = ODATA + "/ZMOCK_PROCUREMENT_SRV"
QUOTE = MOCK + "/SupplierQuotationS4Request_In"
AWARD = MOCK + "/RecordAward"


def filtered(path, **values):
    return path + "?" + urlencode({"$filter": " and ".join(f"{k} eq '{v}'" for k, v in values.items())})


def odata_date(value):
    return f"/Date({(date.fromisoformat(value) - date(1970, 1, 1)).days * 86400000})/"


def pr_body(ref, materials=(("MAT-100101", "EA"), ("MAT-100102", "EA"))):
    return {"PurchaseRequisitionType": "ZMNT", "PurReqnDescription": "견적 테스트 구매요청",
            "to_PurchaseReqnItem": [
                {"PurchaseRequisitionItem": f"{n:05d}", "Material": material, "BaseUnit": uom, "RequestedQuantity": "10",
                 "DeliveryDate": odata_date(later(20)), "PurReqnExternalReference": ref,
                 "PurReqnExternalSystemId": "procurement-test", "PurReqnItemExternalReference": str(n)}
                for n, (material, uom) in enumerate(materials, 1)
            ]}


class SapPurchaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.url = env["vdf"].removesuffix("/api")
        cls.headers = {"X-Api-Key": "vdf-demo-key", "X-Erp-User": "C01/IC/park"}
        cls.api = Client(cls.url, cls.headers)
        cls.staff = Client(env["vdf_web"], {})
        cls.db_path = env["data"] / "vdf.purchase.sqlite3"

    def post_with_etag(self, path, body=None, match=None, method="POST"):
        headers = {"Content-Type": "application/json", **self.headers}
        if match:
            headers["If-Match"] = match
        req = urllib.request.Request(self.url + path, None if body is None else json.dumps(body).encode(),
                                     headers, method=method)
        with urllib.request.urlopen(req) as response:
            return response.status, json.load(response), response.headers["ETag"]

    def create_pr(self, ref):
        status, body = self.api("POST", PR_HEADER, pr_body(ref), X_Erp_User="C01/IC/kim")
        self.assertEqual(status, 201, body)
        pr = body["d"]["PurchaseRequisition"]
        for step, user in (("review", "jung"), ("approve", "choi")):
            status, response = self.staff("POST", f"/purchase/purchase-requests/PR-{int(pr)}/{step}", {},
                                          X_Erp_User=f"C01/IC/{user}")
            self.assertEqual(status, 200, response)
        return pr

    def draft(self, pr, ref, **changes):
        return {"external_ref": ref, "kind": "RFQ", "purchase_requisition": pr, "items": ["00001", "00002"],
                "supplier": "V01", "contact_code": "S1", "currency": "KRW", "submission_deadline": later(4),
                "subject": "견적 요청", "body": "납기와 단가를 확인해 주세요.", "recipient": "sales@hangyeol.example",
                **changes}

    def sent_rfq(self, pr, ref):
        draft = self.draft(pr, ref)
        status, mail = self.api("POST", "/api/mail/documents", draft)
        self.assertEqual(status, 201, mail)
        approval = {"approval_key": ref, "revision": 1}
        self.assertEqual(self.api("POST", f"/api/mail/documents/{mail['id']}/approve", approval)[0], 200)
        with patch("vdf.mail.sap_outbound.smtp_send", return_value=("accepted", None)):
            status, dispatched = self.api("POST", f"/api/mail/documents/{mail['id']}/dispatch", approval)
        self.assertEqual((status, dispatched["delivery_status"]), (200, "accepted"), dispatched)
        return dispatched["request_for_quotation"]

    def quote(self, pr, rfq, ref):
        items = [
            {"ExternalItemID": str(n), "RequestForQuotationItem": f"{n:05d}", "PurchaseRequisition": pr,
             "PurchaseRequisitionItem": f"{n:05d}", "ScheduleLineOrderQuantity": "10", "OrderQuantityUnit": "EA",
             "PriceBasisQuantity": "1", "NetPriceAmount": "120000", "QuotedTotalAmount": "1200000",
             "ScheduleLineDeliveryDate": later(10)}
            for n in (1, 2)
        ]
        return {"ExternalReference": ref, "ApprovalReference": "approved:" + ref, "RequestForQuotation": rfq,
                "Supplier": "V01", "SupplierQuotationExternalID": "V01-Q1", "Currency": "KRW",
                "QuotationSubmissionDate": date.today().isoformat(), "SourceReference": "docs/quotation.pdf",
                "BindingPeriodValidityEndDate": later(30), "Items": items}

    def receipt(self, ref):
        status, result = self.api("GET", filtered(MOCK + "/A_IntegrationDocument", ExternalReference=ref))
        self.assertEqual(status, 200, result)
        return result["d"]["results"][0]

    def test_quote_revision_replay_history_and_award_without_po(self):
        pr = self.create_pr("sap-quote-pr")
        rfq = self.sent_rfq(pr, "sap-quote-mail")
        first = self.quote(pr, rfq, "sap-quote-r1")
        initial_pos = self.api("GET", MOCK + "/A_PurchaseOrderHistory")[1]
        st, accepted, etag = self.post_with_etag(QUOTE, first)
        self.assertEqual((st, accepted["Revision"], etag), (201, 1, '"rev-1"'))
        qtn = accepted["SupplierQuotation"]
        second = self.quote(pr, rfq, "sap-quote-r2")
        second["SupplierQuotation"] = qtn
        second["Items"][0]["NetPriceAmount"] = "110000"
        second["Items"][0]["PriceBasisQuantity"] = "2"
        st, revised, new_etag = self.post_with_etag(QUOTE, second, etag)
        self.assertEqual((st, revised["SupplierQuotation"], revised["Revision"], new_etag), (200, qtn, 2, '"rev-2"'))
        self.assertNotEqual(accepted["SnapshotKey"], revised["SnapshotKey"])
        self.assertEqual(self.api("POST", QUOTE, first), (200, accepted))
        conflict = {**first, "ApprovalReference": "different"}
        st, err = self.api("POST", QUOTE, conflict)
        self.assertEqual((st, err["error"]["code"]), (409, "EXTERNAL_REFERENCE_CONFLICT"))
        stale = {**second, "ExternalReference": "sap-quote-stale"}
        st, err = self.api("POST", QUOTE, stale, If_Match=etag)
        self.assertEqual((st, err["error"]["code"]), (409, "STALE_REVISION"))
        self.assertEqual(self.receipt(first["ExternalReference"]), accepted)
        st, hist = self.api("GET", filtered(MOCK + "/A_SupplierQuotationHistory", ExternalReference=first["ExternalReference"]))
        archived = hist["d"]["results"][0]
        self.assertEqual((st, archived["SnapshotKey"], archived["Items"][0]["NetPriceAmount"]),
                         (200, accepted["SnapshotKey"], "120000"))
        award = {"ExternalReference": "sap-award", "ApprovalReference": "approved:award", "SupplierQuotation": qtn,
                 "Revision": 2, "Note": "납기 충족", "Items": [{"SupplierQuotationItem": "00001", "PurchaseRequisition": pr,
                                                             "PurchaseRequisitionItem": "00001", "AwardedQuantity": "6"}]}
        st, awarded, last_etag = self.post_with_etag(AWARD, award, new_etag)
        self.assertEqual((st, awarded["Operation"], awarded["SnapshotKey"], last_etag),
                         (200, "AWARD", revised["SnapshotKey"], '"rev-3"'))
        self.assertEqual(self.api("POST", AWARD, award, If_Match=new_etag), (200, awarded))
        self.assertEqual(self.receipt("sap-award"), awarded)
        st, header, got_tag = self.post_with_etag(QTN + f"/A_SupplierQuotation('{qtn}')", method="GET")
        self.assertEqual((st, header["d"]["QTNLifecycleStatus"], got_tag), (200, "Awarded", last_etag))
        st, items = self.api("GET", filtered(QTN + "/A_SupplierQuotationItem", SupplierQuotation=qtn))
        self.assertEqual((st, [ln["AwardedQuantity"] for ln in items["d"]["results"]]), (200, ["6", "0"]))
        self.assertEqual(self.api("GET", MOCK + "/A_PurchaseOrderHistory")[1], initial_pos)
        with sqlite3.connect(self.db_path) as db:
            self.assertEqual(db.execute("SELECT note FROM quotation_selection WHERE order_id=?", (int(qtn),)).fetchone(), ("납기 충족",))
        st, po = self.staff("POST", f"/purchase/purchase-orders/{int(rfq)}/award",
                            {"offer_id": int(revised["SnapshotKey"])}, X_Erp_User="C01/IC/park")
        self.assertEqual((st, po["total"]["net_minor"]), (200, 330000))
        st, history = self.api("GET", filtered(MOCK + "/A_PurchaseOrderHistory", PurchaseOrder=rfq))
        self.assertEqual((st, [(item["OrderQuantity"], item["PriceBasisQuantity"]) for item in history["d"]["results"]]),
                         (200, [("6", "2")]))

    def test_absent_rfq_and_atomic_rejection(self):
        pr = self.create_pr("sap-reject-pr")
        absent = self.quote(pr, "9999999999", "sap-rfq-absent")
        st, denied = self.api("POST", QUOTE, absent)
        self.assertEqual((st, denied["error"]["code"]), (422, "RFQ_NOT_PUBLISHED"))
        self.assertEqual(self.receipt("sap-rfq-absent"), denied["error"]["details"]["receipt"])
        self.assertEqual(self.api("POST", QUOTE, absent), (st, denied))
        rfq = self.sent_rfq(pr, "sap-reject-mail")
        quote = self.quote(pr, rfq, "sap-atomic")
        quote["Items"][1]["PurchaseRequisitionItem"] = "00009"
        st, denied = self.api("POST", QUOTE, quote)
        self.assertEqual((st, denied["error"]["code"]), (422, "RFQ_ITEM_MISMATCH"))
        self.assertEqual(self.receipt("sap-atomic")["Items"], [])
        self.assertEqual(self.api("GET", filtered(QTN + "/A_SupplierQuotation", RequestForQuotation=rfq))[1]["d"]["results"], [])
        self.assertEqual(self.api("GET", filtered(MOCK + "/A_SupplierQuotationHistory", ExternalReference="sap-atomic"))[0], 404)
        self.assertEqual(self.api("GET", filtered(MOCK + "/A_IntegrationDocument", ExternalReference="sap-atomic"),
                                  X_Erp_User="C01/PT/lee")[0], 404)
        self.assertEqual(self.api("POST", QUOTE, quote, X_Erp_User="C01/IC/kim")[0], 403)

    def test_concurrent_replay(self):
        pr = self.create_pr("sap-concurrent-pr")
        rfq = self.sent_rfq(pr, "sap-concurrent-mail")
        quote = self.quote(pr, rfq, "sap-concurrent")
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = sorted(pool.map(lambda _: self.api("POST", QUOTE, quote), (1, 2)))
        self.assertEqual([r[0] for r in responses], [200, 201])
        self.assertEqual(responses[0][1], responses[1][1])

    def test_mail_only_publishes_after_confirmed_delivery(self):
        pr = self.create_pr("sap-mail-pr")
        draft = self.draft(pr, "sap-mail-ref", attachments=[{"filename": "spec.txt", "mime_type": "text/plain", "content_base64": "MTIz"}])
        status, mail = self.api("POST", "/api/mail/documents", draft)
        self.assertEqual((status, mail["state"], mail["request_for_quotation"], mail["attachments"][0]["bytes"]),
                         (201, "draft", None, 3))
        self.assertEqual(self.api("POST", "/api/mail/documents", draft), (201, mail))
        self.assertEqual(self.api("POST", "/api/mail/documents", {**draft, "body": "변경"})[0], 409)
        approval = {"approval_key": "sap-mail-ref", "revision": 1}
        path = f"/api/mail/documents/{mail['id']}"
        self.assertEqual(self.api("POST", path + "/dispatch", approval)[0], 409)
        self.assertEqual(self.api("POST", path + "/approve", approval)[0], 200)
        with patch("vdf.mail.sap_outbound.smtp_send", return_value=("failed", "SMTPDataError")):
            status, result = self.api("POST", path + "/dispatch", approval)
        rfq = result["request_for_quotation"]
        rfq_path = RFQ + f"/A_RequestForQuotation('{rfq}')"
        self.assertEqual((status, result["delivery_status"]), (200, "failed"))
        self.assertEqual(self.api("GET", rfq_path)[1]["d"]["RFQLifecycleStatus"], "InPreparation")
        self.assertEqual(self.api("POST", QUOTE, self.quote(pr, rfq, "sap-mail-failed-quote"))[0], 422)
        with patch("vdf.mail.sap_outbound.smtp_send", return_value=("unknown", "TimeoutError")) as send:
            self.assertEqual(self.api("POST", path + "/dispatch", approval)[0], 202)
            with patch("vdf.mail.sap_outbound.acknowledged", side_effect=[False, True]):
                self.assertEqual(self.api("POST", path + "/dispatch", approval)[0], 202)
                status, result = self.api("POST", path + "/dispatch", approval)
            send.assert_called_once()
        self.assertEqual((status, result["delivery_status"], result["attempt_count"], result["request_for_quotation"]),
                         (200, "accepted", 2, rfq))
        self.assertEqual(self.api("POST", path + "/dispatch", approval), (200, result))
        self.assertEqual(self.api("GET", rfq_path)[1]["d"]["RFQLifecycleStatus"], "Published")
        self.assertEqual(self.api("GET", filtered(RFQ + "/A_RequestForQuotationBidder", RequestForQuotation=rfq))[1]["d"]["results"],
                         [{"RequestForQuotation": rfq, "Supplier": "V01"}])
        self.assertEqual(len(self.api("GET", filtered(RFQ + "/A_RequestForQuotationItem", RequestForQuotation=rfq))[1]["d"]["results"]), 2)
        reminder = {"external_ref": "sap-reminder", "kind": "REMINDER", "subject": "독촉", "body": "확인 요청",
                    "recipient": draft["recipient"], "request_for_quotation": rfq}
        status, followup = self.api("POST", "/api/mail/documents", reminder)
        self.assertEqual((status, followup["request_for_quotation"]), (201, rfq))

    def test_pr_keys_filters_scope_and_bad_input(self):
        body = pr_body("sap-pr-test")
        status, result = self.api("POST", PR_HEADER, body, X_Erp_User="C01/IC/kim")
        self.assertEqual(status, 201)
        pr = result["d"]["PurchaseRequisition"]
        st, error = self.api("POST", PR_HEADER, body)
        self.assertEqual((st, error["error"]["code"], error["error"]["details"]), (409, "PR_EXTERNAL_REFERENCE_EXISTS",
                                                                                  {"PurchaseRequisition": pr}))
        items = result["d"]["to_PurchaseReqnItem"]["results"]
        self.assertEqual([row["PurReqnExternalReference"] for row in items], ["sap-pr-test", "sap-pr-test"])
        st, result = self.api("GET", filtered(PR + "/A_PurchaseRequisitionItem", PurReqnExternalReference="sap-pr-test",
                                             PurReqnExternalSystemId="procurement-test"))
        self.assertEqual((st, result["d"]["results"]), (200, items))
        st, result = self.api("GET", PR + f"/A_PurchaseRequisitionItem(PurchaseRequisition='{pr}',PurchaseRequisitionItem='00001')")
        self.assertEqual((st, result["d"]), (200, items[0]))
        for malformed in ({**body, "to_PurchaseReqnItem": ["x"]},
                          {**body, "to_PurchaseReqnItem": [{**body["to_PurchaseReqnItem"][0], "DeliveryDate": []}]},
                          {**body, "attachments": ["x"]}):
            self.assertEqual(self.api("POST", PR_HEADER, malformed)[0], 400)
        self.assertEqual(self.api("GET", PR_HEADER + "?$filter=Plant+eq+%27IC%27")[0], 400)
        self.assertEqual(self.api("GET", PR_HEADER + f"('{pr}')", X_Erp_User="C01/PT/lee")[0], 404)
        self.assertEqual(self.api("GET", PR_HEADER, X_Erp_User="C01/IC/no-user")[0], 401)

    def test_purchase_history_and_master_arrangements(self):
        st, output = self.api("GET", filtered(MOCK + "/A_PurchaseOrderHistory", Material="MAT-100142"))
        self.assertEqual(st, 200, output)
        self.assertIn(("V12", "6", "98000", odata_date("2026-11-25")),
                      [(row["Supplier"], row["OrderQuantity"], row["NetPriceAmount"], row["AgreedDeliveryDate"])
                       for row in output["d"]["results"]])
        st, output = self.api("GET", MOCK + "/A_PurchaseOrderHistory", X_Erp_User="C01/AS/P10031")
        ic = self.api("GET", MOCK + "/A_PurchaseOrderHistory")[1]["d"]["results"]
        receipts = [row["GoodsReceipts"] for row in ic + output["d"]["results"]]
        self.assertTrue(any(any(rec["IsReversal"] and rec["GoodsMovementType"] == "102" for rec in group) for group in receipts))
        self.assertTrue(any(not group for group in receipts))
        products = ODATA + "/API_PRODUCT_SRV"
        st, data = self.api("GET", products + "/A_Product('MAT-100102')")
        self.assertEqual((st, data["d"]), (200, {"Product": "MAT-100102", "BaseUnit": "EA"}))
        st, data = self.api("GET", filtered(products + "/A_ProductUnitsOfMeasure", Product="MAT-100102", AlternativeUnit="BOX"))
        self.assertEqual((st, data["d"]["results"][0]["QuantityNumerator"], data["d"]["results"][0]["QuantityDenominator"]),
                         (200, "10", "1"))
        self.assertEqual(self.api("GET", MOCK + "/A_SupplierContact")[0], 400)
        self.assertEqual(self.api("GET", filtered(MOCK + "/A_SupplierContact", Supplier="V01"))[1]["d"]["results"][0]["EmailAddress"],
                         "sales@hangyeol.example")
        for method, path in (("GET", "/api/master/me"), ("GET", "/api/purchase/purchase-requests"),
                             ("POST", "/api/purchase/quote-handoffs"), ("POST", RFQ + "/A_RequestForQuotation"),
                             ("PATCH", QTN + "/A_SupplierQuotation('0000000001')"), ("GET", products + "/$metadata")):
            self.assertEqual(self.api(method, path)[0], 404, path)
