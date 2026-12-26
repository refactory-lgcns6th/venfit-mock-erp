"""VDF 직원 화면용 읽기 경로: 인터페이스 처리 결과 목록, 견적판 이력, 연계 메일 표시와 승인 차단."""
import shutil
import sqlite3
import subprocess
import unittest
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from tests.support import StaffClients, later, start, vdf_client
from tests.test_vdf_sap import AWARD, MOCK, PR_HEADER, QUOTE, filtered, pr_body

RECEIPTS = "/purchase/integration-documents"


class StaffViewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.api = vdf_client(env["vdf"].removesuffix("/api"), "P20101")
        cls.staff = StaffClients(env["vdf_web"])
        cls.park, cls.lee, cls.kim = (cls.staff[user] for user in ("P20101", "P30101", "M20101"))
        cls.db_path = env["data"] / "vdf.purchase.sqlite3"

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_integration_documents_use_server_numbers_in_search_and_display(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        numbers = next(line for line in screen.splitlines() if line.startswith("const NO = "))
        msg_list = screen[screen.index("const OPS = "):screen.index("async function orderList(")]
        run = r"""
const assert = require("node:assert/strict");
const view = {};
const $ = () => view;
const esc = String;
const today = () => "2026-12-21";
const api = async () => [{
  ExternalReference: "Q", SupplierQuotation: "8000000042", Revision: 1,
  Items: [{PurchaseRequisition: "0010001042", PurchaseRequisitionItem: "00010"}],
  ReceivedAt: "2026-12-21T12:00:00", Operation: "QUOTE", Status: "accepted", LogMessage: []
}];
const match = (q, ...values) => values.some(value => value?.includes(q));
const searchBox = () => {};
const tbar = () => "";
const table = (columns, rows) => rows.map(row => columns.map(([, cell]) => cell(row)).join("")).join("");
const empty = () => "";
msgList({q: "0010001042"}).then(() => {
  assert.match(view.innerHTML, /0010001042\/10/);
  assert.match(view.innerHTML, /data-order="42" data-open="1">8000000042</);
});
"""
        subprocess.run(["node", "-"], input="\n".join((numbers, msg_list, run)), text=True,
                       encoding="utf-8", check=True)

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_send_all_skips_old_draft_when_line_deleted(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        start_at = screen.index("async function sendAll(")
        run = r"""
const assert = require("node:assert/strict");
let calls;
const cache = {}, staffDraft = () => true;
let latest;
const api = async (method, path) => { if (path === "/purchase/rfqs/9") return latest; calls.push(`${method} ${path}`); return method === "GET" ? [{ id: "old", revision: 2 }] : { id: "new", revision: 1 }; };
const send = async deleted => {
  calls = []; cache.rfq = { id: 9, lines: [{ deleted: false }, { deleted: false }], suppliers: [{ state: "draft", order_id: 1 }, { state: "sent", order_id: 2 }] };
  latest = { lines: [{ deleted }, { deleted: false }], suppliers: [...cache.rfq.suppliers, { state: "draft", order_id: 3 }] };  // 창을 연 뒤 삭제된 품목과 추가된 공급사
  await sendAll(); return calls;
};
(async () => {
  assert.deepEqual(await send(false), ["GET /mail/documents?order_id=1", "POST /mail/documents/old/approve", "POST /mail/documents/old/dispatch"]);
  assert.deepEqual(await send(true), ["POST /mail/documents", "POST /mail/documents/new/approve", "POST /mail/documents/new/dispatch"]);
})().catch(e => { console.error(e); process.exit(1); });
"""
        subprocess.run(["node", "-"], input=screen[start_at:screen.index("async function supDialog(", start_at)] + run,
                       text=True, encoding="utf-8", check=True)

    def create_pr(self, ref):
        from vdf.common import doc_id  # 서비스 주소를 읽는 모듈이라 start() 뒤에 가져온다
        status, body = vdf_client(self.api.base, "M20101")("POST", PR_HEADER, pr_body(ref))
        self.assertEqual(status, 201, body)
        pr = body["d"]["PurchaseRequisition"]
        for step, user in (("review", "M20102"), ("approve", "P20103")):
            self.assertEqual(self.staff[user]("POST", f"/purchase/purchase-requests/PR-{doc_id('PR', pr)}/{step}", {})[0], 200)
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
        # 접수일 조회는 UTC 기준이라 오늘도 UTC 날짜로 본다
        self.assertEqual(mine & set(self.refs(self.park, f"?from={datetime.now(timezone.utc).date()}&operation=QUOTE&status=accepted")), {"staff-receipt-q1"})
        self.assertFalse(mine & set(self.refs(self.lee)))
        self.assertFalse(mine & set(self.refs(self.staff["P50101"])))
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
