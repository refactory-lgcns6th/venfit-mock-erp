import json
import sqlite3
import unittest
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import date
from threading import Barrier, local
from urllib.parse import urlencode
from unittest.mock import patch

from tests.support import StaffClients, later, start, vdf_client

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
        cls.api = vdf_client(cls.url, "P20101")
        cls.staff = StaffClients(env["vdf_web"])
        cls.db_path = env["data"] / "vdf.purchase.sqlite3"

    def post_with_etag(self, path, body=None, match=None, method="POST"):
        headers = {"Content-Type": "application/json", **self.api.headers}
        if method == "POST":
            headers.update(self.api.csrf_headers(path))
        if match:
            headers["If-Match"] = match
        req = urllib.request.Request(self.url + path, None if body is None else json.dumps(body).encode(),
                                     headers, method=method)
        with urllib.request.urlopen(req) as response:
            return response.status, json.load(response), response.headers["ETag"]

    def create_pr(self, ref):
        from vdf.common import doc_id  # 서비스 주소를 읽는 모듈이라 start() 뒤에 가져온다
        status, body = vdf_client(self.url, "M20101")("POST", PR_HEADER, pr_body(ref))
        self.assertEqual(status, 201, body)
        pr = body["d"]["PurchaseRequisition"]
        for step, user in (("review", "M20102"), ("approve", "P20103")):
            status, response = self.staff[user]("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/{step}", {})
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
        from vdf.common import doc_id, doc_no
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
        with closing(sqlite3.connect(self.db_path)) as db:
            self.assertEqual(db.execute("SELECT note FROM quotation_selection WHERE order_id=?", (doc_id("QTN", qtn),)).fetchone(), ("납기 충족",))
        st, po = self.staff["P20101"]("POST", f"/purchase/purchase-orders/{doc_id('RFQ', rfq)}/award",
                            {"offer_id": int(revised["SnapshotKey"])})
        self.assertEqual((st, po["total"]["net_minor"]), (200, 330000))
        po_no = doc_no("PO", doc_id("RFQ", rfq))
        st, history = self.api("GET", filtered(MOCK + "/A_PurchaseOrderHistory", PurchaseOrder=po_no))
        self.assertEqual((st, [(item["OrderQuantity"], item["PriceBasisQuantity"]) for item in history["d"]["results"]]),
                         (200, [("6", "2")]))
        self.assertEqual(len({pr, rfq, qtn, po_no}), 4, "같은 발송 건이라도 PR·RFQ·견적·PO 번호 범위가 다르다")
        self.assertEqual((pr[:3], rfq[0], qtn[0], po_no[:2]), ("001", "7", "8", "45"))
        old = f"{doc_id('RFQ', rfq):010d}"
        for path in (RFQ + f"/A_RequestForQuotation('{old}')", QTN + f"/A_SupplierQuotation('{rfq}')"):
            self.assertEqual(self.api("GET", path)[0], 404, f"범위 밖 번호는 없음: {path}")

    def test_staff_revision_keeps_price_basis(self):
        """10개당 단가로 받은 견적을 직원이 고쳐 저장해도 합계·발주 금액이 열 배가 되지 않는다."""
        from vdf.common import doc_id, doc_no
        staff = self.staff["P20101"]
        pr = self.create_pr("sap-basis-pr")
        rfq = self.sent_rfq(pr, "sap-basis-mail")
        order_id = doc_id("RFQ", rfq)
        path = f"/purchase/purchase-orders/{order_id}"
        quote = self.quote(pr, rfq, "sap-basis")
        for item in quote["Items"]:
            item.update(PriceBasisQuantity="10", NetPriceAmount="10000", QuotedTotalAmount="10000")
        self.assertEqual(self.api("POST", QUOTE, quote)[0], 201)
        st, offers = staff("GET", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/offers")
        self.assertEqual(st, 200, offers)

        def body(**extra):
            return {"external_number": "V01-Q1", "valid_till": later(30), "lines": [
                {"order_line": n, "offered_qty": 10, "unit_minor": 10000, "delivery_on": later(10), **extra} for n in (1, 2)]}
        for bad in (0, -1, 1_000_001, "x"):
            with self.subTest(bad=bad):
                self.assertEqual(staff("POST", path + "/offers", body(basis_qty=bad))[0], 400)
        st, fixed = staff("POST", path + "/offers", body(basis_qty=10))
        self.assertEqual((st, fixed["total"]["net_minor"], [ln["price_basis_milli"] for ln in fixed["lines"]]), (201, 20000, [10000, 10000]), fixed)
        qtn = doc_no("QTN", order_id)
        st, items = self.api("GET", filtered(QTN + "/A_SupplierQuotationItem", SupplierQuotation=qtn))
        self.assertEqual((st, [(ln["NetPriceAmount"], ln["NetPriceQuantity"]) for ln in items["d"]["results"]]), (200, [("10000", "10")] * 2))
        st, po = staff("POST", path + "/award", {"offer_id": fixed["offer_id"]})
        self.assertEqual((st, po["total"]["net_minor"], [ln["basis_qty_milli"] for ln in po["lines"]]), (200, 20000, [10000, 10000]), po)
        st, mail = staff("POST", "/mail/documents", {"order_id": order_id, "template": "PO"})
        self.assertEqual((st, mail["body"].count("10,000원 / 10단위")), (201, 2), mail)

    def test_quote_only_award_and_missing_price_or_delivery(self):
        """낙찰 기록 없이 견적만으로 직원이 발주한다. 단가·납기일이 빠진 견적은 기록하되 직원이 채워야 발주된다."""
        from vdf.common import doc_id
        staff = self.staff["P20101"]
        pr = self.create_pr("sap-minimal-pr")
        rfq = self.sent_rfq(pr, "sap-minimal-mail")
        path = f"/purchase/purchase-orders/{doc_id('RFQ', rfq)}"
        full = self.quote(pr, rfq, "sap-minimal")
        minimal = {k: v for k, v in full.items() if k != "SupplierQuotationExternalID"}
        minimal["Items"] = [{**{k: v for k, v in item.items() if k not in ("NetPriceAmount", "PriceBasisQuantity", "ScheduleLineDeliveryDate")},
                             "LeadDays": 7} for item in full["Items"]]
        for bad in ({"LeadDays": None}, {"LeadDays": "7"}, {"LeadDays": True}, {"LeadDays": -1}, {"NetPriceAmount": "1"}, {"PriceBasisQuantity": "1"}):
            with self.subTest(bad=bad):
                self.assertEqual(self.api("POST", QUOTE, {**minimal, "Items": [{**minimal["Items"][0], **bad}]})[0], 400)
        st, saved = self.api("POST", QUOTE, minimal)
        self.assertEqual(st, 201, saved)
        self.assertEqual(self.api("POST", QUOTE, minimal), (200, saved), "같은 견적 재전송")
        st, items = self.api("GET", filtered(QTN + "/A_SupplierQuotationItem", SupplierQuotation=saved["SupplierQuotation"]))
        self.assertEqual((st, items["d"]["results"][0]["NetPriceAmount"], items["d"]["results"][0]["ScheduleLineDeliveryDate"]), (200, None, None))
        st, err = staff("POST", path + "/award", {"offer_id": int(saved["SnapshotKey"])})
        self.assertEqual((st, "단가와 납기일" in err["error"]["message"]), (409, True), err)
        st, fixed = staff("POST", path + "/offers", {"external_number": "V01-Q1", "valid_till": later(30), "lines": [
            {"order_line": n, "offered_qty": 10, "unit_minor": 120000, "delivery_on": later(10)} for n in (1, 2)]})
        self.assertEqual(st, 201, fixed)
        st, po = staff("POST", path + "/award", {"offer_id": fixed["offer_id"]})
        self.assertEqual((st, po["state"], po["total"]["net_minor"]), (200, "purchase", 2400000), po)

        pr = self.create_pr("sap-quote-only-pr")
        rfq = self.sent_rfq(pr, "sap-quote-only-mail")
        quote = self.api("POST", QUOTE, self.quote(pr, rfq, "sap-quote-only"))[1]
        st, po = staff("POST", f"/purchase/purchase-orders/{doc_id('RFQ', rfq)}/award", {"offer_id": int(quote["SnapshotKey"])})
        self.assertEqual((st, po["state"], po["total"]["net_minor"]), (200, "purchase", 2400000), po)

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
        self.assertEqual(vdf_client(self.url, "P30101")("GET", filtered(MOCK + "/A_IntegrationDocument", ExternalReference="sap-atomic"))[0], 404)
        self.assertEqual(vdf_client(self.url, "M20101")("POST", QUOTE, quote)[0], 403)

    def test_concurrent_replay(self):
        pr = self.create_pr("sap-concurrent-pr")
        rfq = self.sent_rfq(pr, "sap-concurrent-mail")
        quote = self.quote(pr, rfq, "sap-concurrent")
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = sorted(pool.map(lambda _: self.api("POST", QUOTE, quote), (1, 2)))
        self.assertEqual([r[0] for r in responses], [200, 201])
        self.assertEqual(responses[0][1], responses[1][1])

    def test_staff_award_cannot_exceed_other_suppliers_open_selection(self):
        from vdf.common import doc_id
        for external_qty, staff_qty, expected in ((10, 10, 409), (6, 4, 200)):
            with self.subTest(external_qty=external_qty, staff_qty=staff_qty):
                pr = self.create_pr(f"sap-split-pr-{external_qty}")
                rfq = self.sent_rfq(pr, f"sap-split-mail-{external_qty}")
                status, quote = self.api("POST", QUOTE, self.quote(pr, rfq, f"sap-split-quote-{external_qty}"))
                self.assertEqual(status, 201, quote)
                award = {"ExternalReference": f"sap-split-award-{external_qty}", "ApprovalReference": "split",
                         "SupplierQuotation": quote["SupplierQuotation"], "Revision": 1, "Note": "선정",
                         "Items": [{"SupplierQuotationItem": "00001", "PurchaseRequisition": pr,
                                    "PurchaseRequisitionItem": "00001", "AwardedQuantity": str(external_qty)}]}
                self.assertEqual(self.api("POST", AWARD, award, If_Match='"rev-1"')[0], 200)
                staff = self.staff["P20101"]
                status, made = staff("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/rfqs",
                                     {"suppliers": [{"supplier": "V02"}], "line_nos": [1]})
                self.assertEqual(status, 201, made)
                order = made["documents"][0]["order_id"]
                path = f"/purchase/purchase-orders/{order}"
                status, offer = staff("POST", path + "/offers",
                                      {"external_number": "SPLIT", "valid_till": later(30),
                                       "lines": [{"order_line": 1, "offered_qty": staff_qty,
                                                  "unit_minor": 100, "delivery_on": later(10)}]})
                self.assertEqual(status, 201, offer)
                status, result = staff("POST", path + "/award", {"offer_id": offer["offer_id"]})
                self.assertEqual(status, expected, result)
                if expected == 200:
                    self.assertEqual(result["lines"][0]["qty_milli"], 4000)
                    own_order = f"/purchase/purchase-orders/{doc_id('RFQ', rfq)}/award"
                    self.assertEqual(staff("POST", own_order, {"offer_id": int(quote["SnapshotKey"])})[0], 200)
                else:
                    self.assertEqual(result["error"]["remaining"], 0)

    def test_quote_currency_precision_is_a_format_error_without_receipt(self):
        pr = self.create_pr("sap-currency-pr")
        rfq = self.sent_rfq(pr, "sap-currency-mail")
        draft = self.quote(pr, rfq, "sap-currency-precision")
        for currency, field, value in (("USD", "NetPriceAmount", "12.345"), ("USD", "NetPriceAmount", "12.3401"),
                                       ("KRW", "QuotedTotalAmount", "1000.5")):
            with self.subTest(currency=currency, field=field):
                quote = {**draft, "Currency": currency, "Items": [{**draft["Items"][0], field: value}]}
                status, error = self.api("POST", QUOTE, quote)
                self.assertEqual((status, error["error"]["code"]), (400, "INVALID_REQUEST"))
                receipt_path = filtered(MOCK + "/A_IntegrationDocument", ExternalReference=draft["ExternalReference"])
                self.assertEqual(self.api("GET", receipt_path)[0], 404)
        self.assertEqual(self.api("POST", QUOTE, draft)[0], 201)
        from vdf.purchase.sap import normalized_decimal
        self.assertEqual((normalized_decimal("12.340", "x", 2), normalized_decimal("120000.00", "x", 0)), ("12.34", "120000"), "끝자리 0은 자릿수가 아니다")

    def test_staff_mail_cannot_be_approved_through_external_api(self):
        from vdf.common import doc_id
        pr = self.create_pr("sap-staff-mail-pr")
        staff = self.staff["P20101"]
        st, made = staff("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/rfqs", {"suppliers": [{"supplier": "V01"}]})
        self.assertEqual(st, 201, made)
        st, doc = staff("POST", "/mail/documents", {"order_id": made["documents"][0]["order_id"]})
        self.assertEqual(st, 201, doc)
        path = f"/mail/documents/{doc['id']}"
        approval = {"approval_key": "staff-mail-key", "revision": 1}
        self.assertEqual(self.api("POST", "/api" + path + "/approve", approval)[0], 409)
        self.assertEqual(staff("GET", path)[1]["state"], "draft")
        self.assertEqual(staff("POST", path + "/approve", approval)[0], 200)

    def test_purchase_checks_do_not_lock_mail_and_concurrent_dispatch_sends_once(self):
        from vdf.mail import sap_outbound

        pr = self.create_pr("sap-mail-concurrent-pr")
        approval = {"approval_key": "sap-mail-concurrent", "revision": 1}
        purchase_call = sap_outbound.purchase_call
        write = sap_outbound.store.write
        preparing = Barrier(2, timeout=5)
        transaction = local()

        @contextmanager
        def track_write():
            with write() as c:
                transaction.active = True
                try:
                    yield c
                finally:
                    transaction.active = False

        def check(user, method, path, data=None):
            self.assertFalse(getattr(transaction, "active", False), path)
            if path == "prepare":
                preparing.wait()
            return purchase_call(user, method, path, data)

        with (
            patch.object(sap_outbound.store, "write", track_write),
            patch.object(sap_outbound, "purchase_call", side_effect=check),
            patch.object(sap_outbound, "smtp_send", return_value=("accepted", None)) as send,
        ):
            st, doc = self.api("POST", "/api/mail/documents", self.draft(pr, "sap-mail-concurrent"))
            self.assertEqual(st, 201, doc)
            path = f"/api/mail/documents/{doc['id']}"
            self.assertEqual(self.api("POST", path + "/approve", approval)[0], 200)
            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(pool.map(lambda _: self.api("POST", path + "/dispatch", approval), (1, 2)))
            self.assertTrue(all(status in (200, 202) for status, _ in responses), responses)
            send.assert_called_once()
        self.assertEqual(self.api("GET", path)[1]["attempt_count"], 1)

    def test_mail_only_publishes_after_confirmed_delivery(self):
        from vdf.common import doc_id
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
        old = {**reminder, "external_ref": "sap-reminder-old", "request_for_quotation": f"{doc_id('RFQ', rfq):010d}"}
        self.assertEqual(self.api("POST", "/api/mail/documents", old)[0], 404, "범위 밖 RFQ 번호는 없음")

    def test_pr_keys_filters_scope_and_bad_input(self):
        body = pr_body("sap-pr-test")
        requester = vdf_client(self.url, "M20101")
        status, result = requester("POST", PR_HEADER, body)
        self.assertEqual(status, 201)
        pr = result["d"]["PurchaseRequisition"]
        st, error = requester("POST", PR_HEADER, body)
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
                          {**body, "PurReqnDescription": "가" * 41},
                          {**body, "to_PurchaseReqnItem": [{**body["to_PurchaseReqnItem"][0], "PurchaseRequisitionItemText": "가" * 41}]},
                          {**body, "to_PurchaseReqnItem": [{**body["to_PurchaseReqnItem"][0], "PurReqnItemExternalReference": "a" * 11}]},
                          {**body, "attachments": ["x"]}):
            self.assertEqual(requester("POST", PR_HEADER, malformed)[0], 400)
        self.assertEqual(self.api("GET", PR_HEADER + "?$filter=Plant+eq+%27IC%27")[0], 400)
        self.assertEqual(vdf_client(self.url, "P30101")("GET", PR_HEADER + f"('{pr}')")[0], 404)

    def test_purchase_history_and_master_arrangements(self):
        st, output = self.api("GET", filtered(MOCK + "/A_PurchaseOrderHistory", Material="MAT-100142"))
        self.assertEqual(st, 200, output)
        self.assertIn(("V12", "6", "98000", odata_date("2026-11-25")),
                      [(row["Supplier"], row["OrderQuantity"], row["NetPriceAmount"], row["AgreedDeliveryDate"])
                       for row in output["d"]["results"]])
        st, output = vdf_client(self.url, "P10031")("GET", MOCK + "/A_PurchaseOrderHistory")
        ic = self.api("GET", MOCK + "/A_PurchaseOrderHistory")[1]["d"]["results"]
        self.assertEqual({row["Plant"] for row in ic}, {"IC"})
        self.assertEqual({row["Plant"] for row in output["d"]["results"]}, {"AS"})
        receipts = [row["GoodsReceipts"] for row in ic + output["d"]["results"]]
        self.assertTrue(any(any(rec["IsReversal"] and rec["GoodsMovementType"] == "102" for rec in group) for group in receipts))
        self.assertTrue(any(not group for group in receipts))
        products = ODATA + "/API_PRODUCT_SRV"
        st, data = self.api("GET", products + "/A_Product?$top=1")
        self.assertEqual((st, len(data["d"]["results"])), (200, 1))
        for invalid in ("0", "-1", "abc"):
            self.assertEqual(self.api("GET", products + "/A_Product?$top=" + invalid)[0], 400)
        st, data = self.api("GET", products + "/A_Product('MAT-100102')")
        self.assertEqual((st, data["d"]), (200, {"Product": "MAT-100102", "BaseUnit": "EA"}))
        st, data = self.api("GET", filtered(products + "/A_ProductUnitsOfMeasure", Product="MAT-100102", AlternativeUnit="BOX"))
        self.assertEqual((st, data["d"]["results"][0]["QuantityNumerator"], data["d"]["results"][0]["QuantityDenominator"]),
                         (200, "10", "1"))
        partner = ODATA + "/API_BUSINESS_PARTNER"
        st, data = self.api("GET", filtered(partner + "/A_BusinessPartnerTaxNumber", BPTaxNumber="0000001001"))
        self.assertEqual((st, data["d"]["results"]), (200, [{"BusinessPartner": "V01", "BPTaxType": "KR2", "BPTaxNumber": "0000001001"}]))
        st, data = self.api("GET", partner + "/A_BusinessPartnerTaxNumber(BusinessPartner='V01',BPTaxType='KR2')")
        self.assertEqual((st, data["d"]["BPTaxNumber"]), (200, "0000001001"))
        self.assertEqual(self.api("GET", filtered(partner + "/A_BusinessPartnerTaxNumber", BPTaxNumber="0000009999"))[1]["d"]["results"], [])
        self.assertEqual(self.api("GET", MOCK + "/A_SupplierContact")[0], 400)
        self.assertEqual(self.api("GET", filtered(MOCK + "/A_SupplierContact", Supplier="V01"))[1]["d"]["results"][0]["EmailAddress"],
                         "sales@hangyeol.example")
        for method, path in (("GET", "/api/master/me"), ("GET", "/api/purchase/purchase-requests"),
                             ("POST", "/api/purchase/quote-handoffs"), ("POST", RFQ + "/A_RequestForQuotation"),
                             ("PATCH", QTN + "/A_SupplierQuotation('0000000001')"), ("GET", products + "/$metadata")):
            self.assertEqual(self.api(method, path)[0], 404, path)

    def test_document_number_ranges_round_trip_and_out_of_range(self):
        from vdf.common import doc_id, doc_no
        numbers = {kind: doc_no(kind, 75) for kind in ("PR", "RFQ", "QTN", "PO")}
        self.assertEqual(numbers, {"PR": "0010000075", "RFQ": "7000000075", "QTN": "8000000075", "PO": "4500000075"})
        self.assertEqual({doc_id(kind, no) for kind, no in numbers.items()}, {75}, "만들기·풀기 왕복")
        self.assertEqual((doc_id("RFQ", "0000000075"), doc_id("PR", "0010000000")), (0, 0), "범위 밖은 없는 id")
