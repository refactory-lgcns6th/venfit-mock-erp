"""구매요청 품목 삭제, 접수 재전송, 잔량 및 스키마 갱신."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from kit.web import HttpError, Store
from tests import test_vdf_sap as sap
from tests.support import StaffClients, dodam_client, later, start, vdf_client

VDF_PR = "/purchase/purchase-requests"
SITE = "/purchase/sites/IC"
DODAM_PR = SITE + "/approval-requests"
REASON = {"reason": "요청 변경"}
DELETE_10 = {**REASON, "line_nos": [10]}


class PurchaseDeleteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.vdf = StaffClients(env["vdf_web"])
        cls.dodam = StaffClients(env["dodam_web"])
        cls.api = vdf_client(env["vdf"].removesuffix("/api"), "P20101")
        cls.dodam_api = dodam_client(env["dodam"], "E2001")
        cls.data = env["data"]

    def call(self, expected, client, method, path, body=None, **headers):
        st, result = client(method, path, body, **headers)
        self.assertEqual(st, expected, result)
        return result

    def vdf_request(self, steps=()):
        lines = [{"line_no": n, "item_code": f"MAT-10010{i}", "qty": 10} for i, n in enumerate((10, 20), 1)]
        pr = self.call(201, self.vdf["M20101"], "POST", VDF_PR, {**REASON, "need_by": later(), "lines": lines})
        path = VDF_PR + "/" + pr["request_key"]
        for action, login in steps:
            self.call(200, self.vdf[login], "POST", path + "/" + action, {})
        return path

    def vdf_approved(self):
        return self.vdf_request((("review", "M20102"), ("approve", "P20103")))

    def dodam_request(self, state="approved"):
        owner = self.dodam["E1001"]
        lines = [{"line_no": 10, "item_code": "SV-50", "qty": 10}, {"line_no": 20, "item_code": "FG-50", "qty": 10}]
        pr = self.call(201, owner, "POST", DODAM_PR, {**REASON, "submit": state != "draft", "lines": lines})
        path = DODAM_PR + "/" + pr["request_no"]
        if state in ("approved", "rejected"):
            self.call(200, self.dodam["E2002"], "POST", path + ("/approve" if state == "approved" else "/reject"), {})
        return path

    def draft(self, pr, ref, **changes):
        return sap.SapPurchaseTest.draft(self, pr, ref, items=["00010", "00020"], **changes)

    def vdf_number(self, path):
        from vdf.common import doc_no

        return doc_no("PR", int(path.rsplit("-", 1)[-1]))

    def test_vdf_delete_access_and_transitions(self):
        owner = self.vdf["M20101"]
        path = self.vdf_request()
        for client, status in ((self.vdf["M20201"], 404), (self.vdf["P20101"], 403), (self.api, 404)):
            self.call(status, client, "POST", path + "/delete", DELETE_10)
        for data in ({}, {"reason": " "}, {**REASON, "line_nos": [10, 999]}, {**REASON, "line_nos": [True]}):
            self.call(400, owner, "POST", path + "/delete", data)
        one = self.call(200, owner, "POST", path + "/delete", DELETE_10)
        self.assertEqual([(ln["remaining_milli"], bool(ln["deleted"])) for ln in one["lines"]], [(0, True), (10000, False)])
        self.assertEqual(one["lines"][0]["deleted"]["by"], "M20101")
        self.assertIn("10", one["history"][-1]["reason"])
        self.assertIn(REASON["reason"], one["history"][-1]["reason"])
        self.call(409, owner, "POST", path + "/delete", {**REASON, "line_nos": [10, 20]})
        items = self.call(200, self.api, "GET", sap.filtered(sap.PR + "/A_PurchaseRequisitionItem",
                                                            PurchaseRequisition=self.vdf_number(path)))
        self.assertEqual([ln["IsDeleted"] for ln in items["d"]["results"]], ["X", ""])
        self.assertTrue(self.call(200, owner, "POST", path + "/delete", REASON)["deleted"])
        self.call(409, owner, "POST", path + "/delete", REASON)
        self.call(409, self.vdf["M20102"], "POST", path + "/review", {})
        reviewed = self.vdf_request((("review", "M20102"),))
        self.call(200, owner, "POST", reviewed + "/delete", REASON)
        self.call(409, self.vdf["P20103"], "POST", reviewed + "/approve", {})

    def test_dodam_delete_access_and_transitions(self):
        owner, approver = self.dodam["E1001"], self.dodam["E2002"]
        path = self.dodam_request("draft")
        other = self.dodam_request("draft")
        with closing(sqlite3.connect(self.data / "dodam.purchase.sqlite3")) as db, db:
            db.execute("UPDATE approval_request SET requested_by='E2001' WHERE site_code='IC' AND request_no=?",
                       (other.rsplit("/", 1)[-1],))
        self.call(403, owner, "POST", other + "/delete", DELETE_10)
        self.call(403, approver, "POST", path + "/delete", DELETE_10)
        self.call(404, self.dodam_api, "POST", path + "/delete", DELETE_10)
        for data in ({}, {"reason": " "}, {**REASON, "line_nos": [10, 999]}, {**REASON, "line_nos": []}):
            self.call(400, owner, "POST", path + "/delete", data)
        one = self.call(200, owner, "POST", path + "/delete", DELETE_10)
        self.assertIsNone(one["deleted"])
        self.assertEqual([(ln["remaining"], bool(ln["deleted"])) for ln in one["lines"]], [(0, True), (10, False)])
        self.assertEqual(one["history"][-1]["action"], "delete")
        self.assertIn("10", one["history"][-1]["comment"])
        self.assertIn(REASON["reason"], one["history"][-1]["comment"])
        self.call(409, owner, "POST", path + "/delete", {**REASON, "line_nos": [10, 20]})
        all_deleted = self.call(200, owner, "POST", path + "/delete", {"reason": "나머지 취소"})
        self.assertEqual(all_deleted["deleted"], all_deleted["lines"][1]["deleted"])
        self.call(409, owner, "POST", path + "/submit", {})
        submitted = self.dodam_request("submitted")
        self.call(200, owner, "POST", submitted + "/delete", REASON)
        for action in ("approve", "reject", "close"):
            self.call(409, approver, "POST", submitted + "/" + action, REASON)
        rejected = self.dodam_request("rejected")
        self.call(200, owner, "POST", rejected + "/delete", REASON)
        closed = self.dodam_request()
        self.call(200, approver, "POST", closed + "/close", REASON)
        self.call(409, owner, "POST", closed + "/delete", REASON)

    def test_vdf_replays_quote_and_award_after_delete(self):
        path = self.vdf_approved()
        pr = self.vdf_number(path)
        rfq = sap.SapPurchaseTest.sent_rfq(self, pr, "delete-mail")
        quote = sap.SapPurchaseTest.quote(self, pr, rfq, "delete-quote")
        for n, ln in zip(("00010", "00020"), quote["Items"]):
            ln.update(RequestForQuotationItem=n, PurchaseRequisitionItem=n)
        accepted = self.call(201, self.api, "POST", sap.QUOTE, quote)
        award = {"ExternalReference": "delete-award", "ApprovalReference": "approved:delete-award",
                 "SupplierQuotation": accepted["SupplierQuotation"], "Revision": 1, "Note": "납기 충족",
                 "Items": [{"SupplierQuotationItem": n, "PurchaseRequisition": pr,
                            "PurchaseRequisitionItem": n, "AwardedQuantity": "10"} for n in ("00010", "00020")]}
        selected = self.call(200, self.api, "POST", sap.AWARD, award, If_Match='"rev-1"')
        self.call(200, self.vdf["M20101"], "POST", path + "/delete", DELETE_10)
        for route, body, original, headers in ((sap.QUOTE, quote, accepted, {}), (sap.AWARD, award, selected, {"If_Match": '"rev-1"'})):
            self.assertEqual(self.call(200, self.api, "POST", route, body, **headers), original)
            ref = body["ExternalReference"] + "-new"
            err = self.call(422, self.api, "POST", route, {**body, "ExternalReference": ref}, **headers)["error"]
            self.assertEqual(err["code"], "PR_ITEM_DELETED")
            self.assertIn("10", err["message"]["value"])
            self.assertIn("10", sap.SapPurchaseTest.receipt(self, ref)["LogMessage"][0]["LogMessageText"])
        from vdf.common import doc_id

        buyer = self.vdf["P20101"]
        order = f"/purchase/purchase-orders/{doc_id('RFQ', rfq)}"
        payload = {"offer_id": int(accepted["SnapshotKey"])}
        self.call(409, buyer, "POST", order + "/award", {**payload, "lines": [{"order_line": 10}]})
        po = self.call(200, buyer, "POST", order + "/award", payload)
        self.assertEqual([ln["qty_milli"] for ln in po["lines"]], [0, 10000])

    def test_vdf_new_quote_mail_skips_deleted_lines(self):
        buyer, owner = self.vdf["P20101"], self.vdf["M20101"]
        path = self.vdf_approved()
        key = path.rsplit("/", 1)[-1]
        rfq = self.call(201, buyer, "POST", "/purchase/rfqs",
                        {"rfq_type": "STANDARD", "title": "삭제 품목 메일", "due_at": later(), "partial_ok": True,
                         "lines": [{"request_key": key, "request_line": n, "line_no": n} for n in (10, 20)],
                         "suppliers": [{"supplier": "V01"}]})
        draft = {"order_id": rfq["suppliers"][0]["order_id"]}
        names = [f"{ln['line_no']}. {ln['item_name']}" for ln in rfq["lines"]]
        body = self.call(201, buyer, "POST", "/mail/documents", draft)["body"]
        self.assertTrue(all(name in body for name in names))
        self.call(200, owner, "POST", path + "/delete", DELETE_10)
        body = self.call(201, buyer, "POST", "/mail/documents", draft)["body"]
        self.assertEqual([name in body for name in names], [False, True])
        self.call(200, owner, "POST", path + "/delete", REASON)
        self.call(409, buyer, "POST", "/mail/documents", draft)

    def test_vdf_rfq_stops_when_every_line_is_deleted(self):
        buyer, owner, path = self.vdf["P20101"], self.vdf["M20101"], self.vdf_approved()
        rfq = self.call(201, buyer, "POST", "/purchase/rfqs",
                        {"rfq_type": "STANDARD", "title": "전체 삭제 시험", "due_at": later(),
                         "lines": [{"request_key": path.rsplit("/", 1)[-1], "request_line": n, "line_no": n} for n in (10, 20)],
                         "suppliers": [{"supplier": "V01"}]})
        suppliers = f"/purchase/rfqs/{rfq['id']}/suppliers"
        self.call(200, owner, "POST", path + "/delete", DELETE_10)
        added = self.call(201, buyer, "POST", suppliers, {"suppliers": [{"supplier": "V02"}]})["documents"][0]["order_id"]
        self.call(200, buyer, "POST", f"/purchase/purchase-orders/{added}/sent", {})
        self.call(200, owner, "POST", path + "/delete", REASON)
        self.call(409, buyer, "POST", suppliers, {"suppliers": [{"supplier": "V01"}]})
        order = f"/purchase/purchase-orders/{rfq['suppliers'][0]['order_id']}"
        self.call(409, buyer, "POST", order + "/sent", {})
        self.assertEqual(self.call(200, buyer, "GET", order)["state"], "draft")

    def test_dodam_saves_even_if_site_lookup_fails(self):
        from dodam.purchase import app as purchase
        master, owner, approver = purchase.master, self.dodam["E1001"], self.dodam["E2002"]
        steps = (("draft", owner, "submit", {}, lambda pr: pr["approval_state"] == "submitted"),
                 ("submitted", approver, "approve", {}, lambda pr: pr["approval_state"] == "approved"),
                 ("submitted", approver, "reject", {}, lambda pr: pr["approval_state"] == "rejected"),
                 ("approved", approver, "close", REASON, lambda pr: pr["closed"]),
                 ("approved", owner, "delete", DELETE_10, lambda pr: pr["lines"][0]["deleted"]))
        failures = {502: {"return_value": (502, {})}, 503: {"side_effect": HttpError(503, "연결 실패")}}
        for status, failure in failures.items():
            for state, client, action, body, saved in steps:
                with self.subTest(action=action, status=status):
                    path, site = self.dodam_request(state), Mock(**failure)
                    with patch.object(purchase, "master", lambda p: site() if p.startswith("/internal/sites/") else master(p)):
                        self.assertTrue(saved(self.call(200, client, "POST", path + "/" + action, body)))
                        self.call(status, client, "GET", path)
                    self.assertTrue(saved(self.call(200, client, "GET", path)))

    def test_dodam_rfq_stops_when_every_line_is_deleted(self):
        buyer, owner, path = self.dodam["E2001"], self.dodam["E1001"], self.dodam_request()
        codes = [v["vendor_code"] for v in self.call(200, buyer, "GET", "/master/sites/IC/vendors")][:3]
        rfq = self.call(201, buyer, "POST", SITE + "/rfqs",
                        {"rfq_type": "STANDARD", "title": "전체 삭제 시험", "due_at": later(),
                         "lines": [{"source_request": path.rsplit("/", 1)[-1], "source_line": n, "line_no": n} for n in (10, 20)], "vendors": codes[:1]})
        vendors = f"{SITE}/rfqs/{rfq['rfq_no']}/vendors"
        self.call(200, owner, "POST", path + "/delete", DELETE_10)
        self.call(200, buyer, "POST", vendors, {"vendors": codes[1:2]})
        self.call(200, buyer, "POST", f"{vendors}/{codes[1]}/sent", {})
        self.call(200, owner, "POST", path + "/delete", REASON)
        self.call(409, buyer, "POST", vendors, {"vendors": codes[2:]})
        self.call(409, buyer, "POST", f"{vendors}/{codes[0]}/sent", {})
        got = self.call(200, buyer, "GET", f"{SITE}/rfqs/{rfq['rfq_no']}")["vendors"]
        self.assertEqual({v["vendor_code"]: bool(v["sent_at"]) for v in got}, {codes[0]: False, codes[1]: True})

    def test_vdf_partial_quote_confirm_and_cancel(self):
        buyer, owner = self.vdf["P20101"], self.vdf["M20101"]
        for action in ("offers", "confirm"):
            with self.subTest(action=action):
                path = self.vdf_approved()
                key = path.rsplit("/", 1)[-1]
                r = self.call(201, buyer, "POST", "/purchase/rfqs",
                              {"rfq_type": "STANDARD", "title": "품목 삭제 시험", "due_at": later(), "partial_ok": False,
                               "lines": [{"request_key": key, "request_line": n, "line_no": n} for n in (10, 20)],
                               "suppliers": [{"supplier": "V01"}]})
                order = f"/purchase/purchase-orders/{r['suppliers'][0]['order_id']}"
                body = {"external_number": "삭제 시험", "valid_till": later(),
                        "lines": [{"order_line": 20, "offered_qty": 10, "unit_minor": 100, "delivery_on": later()}]}
                if action == "offers":
                    self.call(409, buyer, "POST", order + "/offers", body)
                self.call(200, owner, "POST", path + "/delete", DELETE_10)
                if action == "offers":
                    deleted = {**body["lines"][0], "order_line": 10}
                    err = self.call(409, buyer, "POST", order + "/offers", {**body, "lines": [deleted, *body["lines"]]})
                    self.assertIn("10번", err["error"]["message"])
                    offer = self.call(201, buyer, "POST", order + "/offers", body)
                    po = self.call(200, buyer, "POST", order + "/award", {"offer_id": offer["offer_id"]})
                else:
                    po = self.call(200, buyer, "POST", order + "/confirm", {})
                self.assertEqual([ln["qty_milli"] for ln in po["lines"]], [0, 10000])
                self.call(409, owner, "POST", path + "/delete", REASON)
                self.call(200, buyer, "POST", order + "/cancel", REASON)
                self.assertTrue(self.call(200, owner, "POST", path + "/delete", REASON)["deleted"])

    def test_vdf_inquiry_and_pending_rfq_mail(self):
        path = self.vdf_approved()
        pr = self.vdf_number(path)
        rfq = sap.SapPurchaseTest.sent_rfq(self, pr, "delete-published-mail")
        draft = self.draft(pr, "delete-pending-mail")
        mail = self.call(201, self.api, "POST", "/api/mail/documents", draft)
        route = f"/api/mail/documents/{mail['id']}"
        approval = {"approval_key": draft["external_ref"], "revision": 1}
        self.call(200, self.api, "POST", route + "/approve", approval)
        self.call(200, self.vdf["M20101"], "POST", path + "/delete", DELETE_10)
        self.call(201, self.api, "POST", "/api/mail/documents",
                  {"external_ref": "delete-inquiry", "kind": "INQUIRY", "subject": "품목 취소 통지", "body": "10번 품목은 취소되었습니다.",
                   "recipient": draft["recipient"], "request_for_quotation": rfq})
        with patch("vdf.mail.sap_outbound.smtp_send") as send:
            self.call(422, self.api, "POST", route + "/dispatch", approval)
            send.assert_not_called()

    def test_dodam_replays_quote_selection_and_correction_after_delete(self):
        path = self.dodam_request()
        quote = {"external_ref": "delete-dodam-quote", "vendor_code": "V100", "quote_no": "취소 시험",
                 "valid_till": later(), "lines": [{"request_line": n, "offered_qty_milli": 10000, "quoted_total_minor": 1000,
                                                  "unit_price_minor": 100, "delivery_on": later()} for n in (10, 20)]}
        selection = {"external_ref": "delete-dodam-selection", "vendor_code": "V100",
                     "lines": [{"request_line": n, "quote_external_ref": quote["external_ref"], **REASON} for n in (20, 10)]}
        correction = {**selection, "external_ref": "delete-dodam-correction"}
        accepted = self.call(201, self.dodam_api, "POST", path + "/quotes", quote)
        selected = self.call(201, self.dodam_api, "POST", path + "/selections", selection)
        corrections = path + f"/selections/{selected['erp_registration_no']}/corrections"
        corrected = self.call(201, self.dodam_api, "POST", corrections, correction)
        selected = self.call(200, self.dodam_api, "POST", path + "/selections", selection)
        self.call(200, self.dodam["E1001"], "POST", path + "/delete", DELETE_10)
        for route, body, original in ((path + "/quotes", quote, accepted), (path + "/selections", selection, selected),
                                      (corrections, correction, corrected)):
            self.assertEqual(self.call(200, self.dodam_api, "POST", route, body), original)
            err = self.call(422, self.dodam_api, "POST", route, {**body, "external_ref": body["external_ref"] + "-new"})["error"]
            self.assertEqual((err["code"], err["request_line"]), ("PR_ITEM_DELETED", 10))

    def test_dodam_partial_quote_order_and_cancel(self):
        path = self.dodam_request()
        no = path.rsplit("/", 1)[-1]
        buyer, owner = self.dodam["E2001"], self.dodam["E1001"]
        rfq = self.call(201, buyer, "POST", SITE + "/rfqs",
                        {"rfq_type": "STANDARD", "title": "품목 삭제 시험", "due_at": later(), "partial_ok": False, "vendors": ["V100"],
                         "lines": [{"source_request": no, "source_line": n, "line_no": n} for n in (10, 20)]})
        response_path = SITE + f"/rfqs/{rfq['rfq_no']}/vendors/V100/responses"
        body = {"quote_no": "품목 삭제 시험", "valid_till": later(),
                "lines": [{"line_no": 20, "offered_qty": 10, "unit_price_minor": 100, "delivery_on": later()}]}
        self.call(409, buyer, "POST", response_path, body)
        self.call(200, owner, "POST", path + "/delete", DELETE_10)
        updated = self.call(200, buyer, "GET", SITE + f"/rfqs/{rfq['rfq_no']}")
        self.assertEqual([ln["deleted"] for ln in updated["lines"]], [True, False])
        deleted = {**body["lines"][0], "line_no": 10}
        err = self.call(409, buyer, "POST", response_path, {**body, "lines": [deleted, *body["lines"]]})
        self.assertIn("10번", err["error"]["message"])
        quote = self.call(201, buyer, "POST", response_path, body)
        order = SITE + "/purchase-orders"
        line = {"source_request": no, "source_line": 20, "qty": 10, "price_basis": "quote",
                "quote_response": quote["response_id"], "quote_line": 20}
        self.call(409, buyer, "POST", order, {"vendor_code": "V100", "lines": [{**line, "source_line": 10}]})
        po = self.call(201, buyer, "POST", order, {"vendor_code": "V100", "lines": [line]})
        self.call(409, owner, "POST", path + "/delete", REASON)
        self.call(200, buyer, "POST", order + f"/{po['order_no']}/cancel", {})
        self.assertTrue(self.call(200, owner, "POST", path + "/delete", REASON)["deleted"])


class PurchaseDeleteMigrationTest(unittest.TestCase):
    def test_upgrade_preserves_rows_and_matches_fresh_schema(self):
        root = Path(__file__).resolve().parents[2]
        deleted_columns = ("deleted_at TEXT, deleted_by TEXT, deletion_reason TEXT "
                           "CHECK ((deleted_at IS NULL) = (deleted_by IS NULL) AND (deleted_at IS NULL) = (deletion_reason IS NULL)),")
        for erp, head, line, events in (("vdf", "purchase_request", "purchase_request_line", "audit_event"),
                                         ("dodam", "approval_request", "approval_request_line", "approval_request_event")):
            with self.subTest(erp=erp), tempfile.TemporaryDirectory() as temp:
                part = Path("mock_companies", erp, "purchase")
                store = Store("TEST_DELETE_DB", root / part, str(Path(temp) / "old.db"), "TEST_DELETE_SEED")
                fresh = Store("TEST_DELETE_DB", root / part, str(Path(temp) / "fresh.db"), "TEST_DELETE_SEED")
                with closing(sqlite3.connect(store.path)) as c:
                    schema = store.schema.replace(deleted_columns, "").replace(", 'delete'", "")
                    c.executescript(schema + store.bootstrap + store.seed)
                    c.execute("PRAGMA user_version=2")
                    counts = [c.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in (head, line, events)]
                    self.assertTrue(all(counts))
                fresh.init()
                objects = "SELECT type,name,tbl_name FROM sqlite_master WHERE type IN ('table','index','trigger') ORDER BY type,name"
                with fresh.read() as c:
                    expected = c.execute(objects).fetchall()
                for _ in range(2):
                    store.init()
                    with store.read() as c:
                        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 3)
                        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
                        self.assertEqual(c.execute(objects).fetchall(), expected)
                        self.assertEqual([c.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in (head, line, events)], counts)
                    with store.write() as c, self.assertRaises(sqlite3.IntegrityError):
                        c.execute(f"UPDATE {line} SET deleted_at=CURRENT_TIMESTAMP")
                if erp == "dodam":
                    with store.write() as c:
                        c.execute("UPDATE approval_request_event SET action='delete'")
                        with self.assertRaises(sqlite3.IntegrityError):
                            c.execute("UPDATE approval_request_event SET action='unknown'")
