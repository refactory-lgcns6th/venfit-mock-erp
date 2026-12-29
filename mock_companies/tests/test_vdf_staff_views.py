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
    def test_staff_screen_helpers_badges_totals_lowest_and_mail_retry(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        self.assertNotIn("@keyframes live", screen)
        self.assertNotIn("const ongoing", screen)
        script = screen[screen.index("<script>") + 8:screen.rindex("</script>")]
        slice_a = script[script.index("const NO = "):script.index("const ROLES = ")]
        slice_b = script[script.index("const esc = "):script.index("const files = ")]
        slice_c = script[script.index("const prOverdue = "):script.index("async function prList(")]
        slice_d = script[script.index("const grandTotal = "):script.index("async function rfqForm(")]
        slice_e = script[script.index("async function sendMail("):script.index("async function dlgAct(")]
        run = r"""
const assert = require("node:assert/strict");
let me = {}, accounts = [], suppliers = [{ code: "V05", name: "청정필터텍" }];
const quoteAmount = (n, currency) => n == null ? "미확인" : currency === "KRW" ? won(n) : `${n.toLocaleString("ko-KR")} ${esc(currency)} (최소 단위)`;
const prevDay = new Date(Date.now() - 864e5).toISOString().slice(0, 10);
// 1. 공급사명
assert.equal(supName("V05"), "V05 청정필터텍");
assert.equal(supName("V99"), "V99");
// 2. 상태 배지 (SAP 영문 + 한글 설명, live 없음)
assert.match(badge("pr", "10"), /Awaiting Approval.*<small>1차 승인 대기<\/small>/);
assert.match(badge("pr", "20"), /Awaiting Approval.*<small>2차 승인 대기<\/small>/);
assert.match(badge("pr", "30"), /Approved.*<small>승인 완료<\/small>/);
assert.match(badge("pr", "done"), /Follow on Document Created.*<small>발주 완료<\/small>/);
assert.match(badge("rfq", "draft"), /In Preparation.*<small>발송 전<\/small>/);
assert.match(badge("rfq", "sent"), /Published.*<small>발송됨<\/small>/);
assert.match(badge("rfq", "purchase"), /Completed.*<small>발주됨<\/small>/);
assert.match(badge("rfq", "cancel"), /Deleted.*<small>취소<\/small>/);
assert.match(badge("qt", "Submitted"), /Submitted.*<small>제출됨<\/small>/);
assert.match(badge("qt", "Awarded"), /Awarded.*<small>낙찰<\/small>/);
assert.match(badge("qt", "Cancelled"), /Completed.*<small>닫힘<\/small>/);
assert.match(badge("po", "unsent"), /Not Yet Sent.*<small>발주서 미발송<\/small>/);
assert.match(badge("po", "sent"), /Sent.*<small>발주서 발송<\/small>/);
assert.match(badge("po", "cancel"), /Deleted.*<small>취소<\/small>/);
assert.doesNotMatch(badge("pr", "10"), /\blive\b/);
// 7. 비교표 총액 및 최저가
assert.equal(grandTotal({ currency: "KRW", total: { gross_minor: 110000, net_minor: 100000, charges_minor: 5000 } }), "115,000원");
assert.equal(grandTotal({ currency: "KRW", total: { gross_minor: null, net_minor: 100000, charges_minor: 5000 } }), "105,000원 <small>부가세 별도</small>");
assert.equal(grandTotal({ currency: "KRW", total: { gross_minor: null, net_minor: null, charges_minor: 5000 } }), "미확인");
assert.equal(grandTotal({ currency: "USD", total: { gross_minor: 1000, net_minor: 1000, charges_minor: 50 } }), "1,050 USD (최소 단위)");
const ln = { line_no: 10, qty_milli: 10000 };
const mk = (state, currency, offered_milli, is_substitute, net_minor) =>
  ({ state, offer: { currency, lines: [{ order_line: 10, offered_milli, is_substitute, net_minor }] } });
const tied = [mk("sent", "KRW", 10000, false, 50000), mk("sent", "KRW", 10000, false, 50000),
  mk("sent", "KRW", 10000, true, 10000), mk("sent", "USD", 10000, false, 10000),
  mk("sent", "KRW", 5000, false, 10000), mk("cancel", "KRW", 10000, false, 10000)];
assert.equal(lowestNet(ln, tied), 50000);
assert.deepEqual(tied.map(s => eligibleLine(ln, s, s.offer.lines[0]) && s.offer.lines[0].net_minor === 50000), [true, true, false, false, false, false]);
assert.equal(lowestNet(ln, [tied[0], tied[2], tied[3]]), null);
// 11. 납기 경과
assert.equal(prOverdue({ deleted: false, status: { code: "10" }, lines: [{ remaining: 1 }], need_by: prevDay }), true);
assert.equal(prOverdue({ deleted: false, status: { code: "30" }, lines: [{ remaining: 0 }], need_by: prevDay }), false);
assert.equal(prOverdue({ deleted: true, status: { code: "10" }, lines: [{ remaining: 1 }], need_by: prevDay }), false);
assert.equal(prOverdue({ deleted: false, status: { code: "10" }, lines: [{ remaining: 1 }], need_by: today() }), false);
// 견적 제출 기한: 연동 값은 한국 시각, 직원이 넣은 값은 그대로
assert.equal(dueAt("2027-01-03T04:55:25.162017400Z"), "2027-01-03 13:55");
assert.equal(dueAt("2027-01-03T20:00:00+09:00"), "2027-01-03 20:00");
assert.equal(dueAt("2027-01-03 18:00"), "2027-01-03 18:00");
assert.equal(dueAt("2027-01-03"), "2027-01-03");
// 9. 메일 수정 후 승인·발송 실패 시 revision/state 재시도
const calls = [];
let failApprove = true, failDispatch = true;
const api = async (m, p, b) => {
  calls.push([m, p, b?.revision]);
  if (m === "PUT") return { ...f.mail, ...b, revision: b.revision + 1 };
  if (p.endsWith("/approve")) { if (failApprove) { failApprove = false; throw new Error("approve fail"); } return { ...f.mail, state: "queued" }; }
  if (p.endsWith("/dispatch")) { if (failDispatch) { failDispatch = false; throw new Error("dispatch fail"); } return { ...f.mail, state: "queued" }; }
};
const f = { recipient: { value: "a@b.c" }, subject: { value: "새제목" }, body: { value: "본문" },
  mail: { id: 7, recipient: "a@b.c", subject: "구제목", body: "본문", revision: 1, state: "draft" } };
(async () => {
  await assert.rejects(sendMail(f), /approve fail/);
  assert.equal(f.mail.revision, 2);
  await assert.rejects(sendMail(f), /dispatch fail/);
  assert.equal(f.mail.state, "queued");
  await sendMail(f);
  assert.deepEqual(calls, [
    ["PUT", "/mail/documents/7", 1],
    ["POST", "/mail/documents/7/approve", 2],
    ["POST", "/mail/documents/7/approve", 2],
    ["POST", "/mail/documents/7/dispatch", undefined],
    ["POST", "/mail/documents/7/dispatch", undefined],
  ]);
})().catch(e => { console.error(e); process.exit(1); });
"""
        subprocess.run(["node", "-"], input="\n".join((slice_a, slice_b, slice_c, slice_d, slice_e, run)), text=True,
                       encoding="utf-8", check=True)

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_mail_composer_keeps_its_draft_after_another_dispatch(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        compose = screen[screen.index("const compose = "):screen.index("// ---------- 기준정보 (관리자) ----------")]
        submit_at = screen.index('  if (f.id === "dlg-form" && kind === "mail")')
        submit = screen[submit_at:screen.index('  if (f.id === "m-form")', submit_at)]
        run = r"""
const assert = require("node:assert/strict");
const esc = String, HANDLED = Symbol();
const dlg = { open: false, dataset: {}, close() { this.open = false; } };
let form;
const $ = sel => sel === "#dlg" ? dlg : form;
const dialog = kind => {
  if (form) form.isConnected = false;
  const button = { disabled: false }, alert = {};
  form = { id: "dlg-form", isConnected: true, button, alert, querySelectorAll: () => [button], querySelector: () => alert };
  dlg.dataset.kind = kind;
  dlg.open = true;
};
const act = async fn => { try { await fn(); } catch (e) { if (e !== HANDLED) throw e; } };
const a = { id: 142, template: "RFQ", state: "draft", revision: 1, recipient: "a@example.test", subject: "A", body: "A 본문" };
let b = { ...a, id: 143, revision: 4, subject: "B" };
let finishA, failApprove = true;
const calls = [];
const api = async (method, path, data) => {
  calls.push([method, path, data.revision]);
  if (path.endsWith("/142/dispatch") && !finishA) {
    return new Promise(resolve => { finishA = () => resolve({ ...a, state: "queued" }); });
  }
  if (path.includes("/142/")) return { ...a, state: "queued" };
  if (method === "PUT") return b = { ...b, ...data, revision: b.revision + 1 };
  if (path.endsWith("/approve") && failApprove) { failApprove = false; throw new Error("승인 실패"); }
  return b = { ...b, state: "queued" };
};
const openDraft = mail => {
  compose(mail);
  for (const k of ["recipient", "subject", "body"]) form[k] = { value: mail[k], readOnly: false };
  return form;
};
const settled = () => new Promise(setImmediate);
(async () => {
  submit(openDraft(a)); await settled();
  dlg.close();
  const draft = openDraft(b);
  draft.body.value = "B에 입력한 본문";
  finishA(); await settled();
  assert.equal(dlg.open, true);
  assert.equal(draft.body.value, "B에 입력한 본문");
  submit(draft); await settled();
  assert.deepEqual(calls.slice(2), [["PUT", "/mail/documents/143", 4], ["POST", "/mail/documents/143/approve", 5]]);
  assert.equal(dlg.open, true);
  assert.equal(draft.alert.textContent, "승인 실패");
  assert.equal(draft.button.disabled, false);
  assert.equal(draft.body.readOnly, false);
  assert.equal(draft.body.value, "B에 입력한 본문");
  submit(draft); await settled();
  assert.deepEqual(calls.slice(4), [["POST", "/mail/documents/143/approve", 5], ["POST", "/mail/documents/143/dispatch", undefined]]);
  assert.equal(b.body, "B에 입력한 본문");
  assert.equal(dlg.open, false);
})().catch(e => { console.error(e); process.exit(1); });
"""
        handler = 'const submit = f => { const kind = $("#dlg").dataset.kind;\n' + submit + "}"
        subprocess.run(["node", "-"], input="\n".join(("const cache = {};", compose, handler, run)),
                       text=True, encoding="utf-8", check=True)

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_rfq_rows_counts_and_compare_summary(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        cut = lambda a, b: screen[screen.index(a):screen.index(b, screen.index(a))]
        run = r"""
const assert = require("node:assert/strict");
const offer = { currency: "KRW" }, rfqs = [
  { id: 1, suppliers: [{ order_id: 1, state: "sent", offer }, { order_id: 2, state: "sent", offer }, { order_id: 3, state: "draft" }] },
  { id: 2, suppliers: [{ order_id: 4, state: "sent" }, { order_id: 5, state: "purchase", offer }] }, { id: 3, suppliers: [] }];
// 목록 한 줄 = RFQ 번호 하나, 타일 건수 = 그 타일로 거른 목록 건수
assert.deepEqual(rfqRows(rfqs).map(x => [x.r.id, x.s?.order_id]), [[1, 1], [1, 2], [1, 3], [2, 4], [2, 5], [3, undefined]]);
for (const [k, n] of [["draft", 1], ["sent", 1], ["compare", 2]]) assert.deepEqual([stageCount(rfqs, k), rfqRows(rfqs).filter(inStage(k)).length], [n, n]);
assert.equal(within("2026-12-18 18:00", { from: "2026-12-18", to: "2026-12-18" }), true);
assert.equal(within("2026-12-18", { from: "2026-12-19" }), false);
assert.equal(within(null, { to: "2026-12-19" }), false);
assert.equal(within(null, {}), true);
const l = (order_line, offered_milli, net_minor) => ({ order_line, offered_milli, net_minor });
const s = (lines, gross_minor, charges_minor = 0) => ({ state: "sent", offer: { currency: "KRW", lines, total: { gross_minor, charges_minor } } });
const r = { lines: [{ line_no: 1, qty_milli: 1000 }, { line_no: 2, qty_milli: 2000 }, { line_no: 3, qty_milli: 1000, deleted: { at: "x" } }] };
const a = s([l(1, 1000, 100), l(2, 2000, 300)], 440, 50), b = s([l(1, 1000, 120), l(2, 2000, 300)], 462), part = s([l(1, 1000, 10)], 11);
let got = compareSummary(r, [a, b, part]);
assert.deepEqual([got.lines, got.min, got.per.map(p => [p.full, p.low])], [2, 462, [[2, 1], [2, 1], [1, 1]]]);  // 일부만 견적한 곳은 최저 총액에서 뺀다
assert.equal(compareSummary(r, [a, part]).min, null);
// 삭제된 3번 품목은 품목별 비용까지 합계에서 빠져, 남은 품목이 싼 쪽이 최저 총액이다
const g = (order_line, offered_milli, net_minor, attrs = {}) => ({ ...l(order_line, offered_milli, net_minor), tax_minor: net_minor / 10, attrs });
const cheapGone = s([g(1, 1000, 1000), g(2, 2000, 2000), g(3, 1000, 100)], 3410, 50), dearGone = s([g(1, 1000, 800), g(2, 2000, 2000), g(3, 1000, 9000, { mold_minor: 70 })], 12980, 120);
got = compareSummary(r, [cheapGone, dearGone].map(x => liveOffer(r, x)));
assert.deepEqual([got.min, got.per.map(p => p.sum)], [3130, [3350, 3130]]);
assert.equal(dearGone.offer.total.gross_minor, 12980);
// 모두 삭제되면 배송비만으로 순위를 매기지 않고 금액은 미확인으로 둔다
const none = { lines: r.lines.map(x => ({ ...x, deleted: { at: "x" } })) }, left0 = [cheapGone, dearGone].map(x => liveOffer(none, x));
assert.deepEqual([compareSummary(none, left0).min, left0[0].offer.total.net_minor, left0[0].offer.total.gross_minor], [null, null, null]);
assert.equal(compareSummary(none, [cheapGone, dearGone]).min, null);
"""
        subprocess.run(["node", "-"], input="\n".join((cut("const pendingReply = ", "const unreadMailCount"), cut("const within = ", "const supField"),
                       cut("const eligibleLine = ", "async function rfqForm("), run)), text=True, encoding="utf-8", check=True)

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_csv_for_excel(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        run = r"""
const assert = require("node:assert/strict");
const text = csvText([["공급사", "금액"], ["한결 \"부품\", 1공장", "-500"], ["=1+1", "-1,200.5"], ["-1+1", "@SUM(A1)"], ["+82-2", "\tx"], ["두\n줄", null], ["-", "0"]]);
assert.equal(text.charCodeAt(0), 0xFEFF);  // 엑셀이 한글을 UTF-8 로 읽게 하는 표시
assert.deepEqual(text.slice(1).split("\r\n"), ["공급사,금액", '"한결 ""부품"", 1공장",-500', `'=1+1,"-1,200.5"`, "'-1+1,'@SUM(A1)", "'+82-2,'\tx", '"두\n줄",', "-,0"]);
"""
        subprocess.run(["node", "-"], input=screen[screen.index("const csvCell = "):screen.index("const plain = ")] + run, text=True, encoding="utf-8", check=True)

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

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_approve_dialog_keeps_the_last_clicked_request(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        start_at = screen.index("async function approveDialog(")
        run = r"""
const assert = require("node:assert/strict");
const cache = {}, trail = [{}], PR_STEPS = [["20", "1차 승인"], ["30", "2차 승인"]], esc = String, prText = String, form = { dataset: {} }, $ = () => form;
const answer = {}, api = (method, path) => new Promise(done => answer[path.split("/").at(-1)] = () => done({ title: "", lines: [] }));
let shown = [];
const dialog = (kind, title, body) => { shown.push(body.match(/PR-./)[0]); form.dataset = {}; };
(async () => {
  for (const order of [["PR-B", "PR-A"], ["PR-A", "PR-B"]]) {  // 응답 순서와 상관없이 마지막에 누른 요청만 연다
    shown = [];
    const both = [approveDialog("approve", "PR-A"), approveDialog("approve", "PR-B")];
    for (const k of order) { answer[k](); await new Promise(setImmediate); }
    await Promise.all(both);
    assert.deepEqual([shown, form.dataset.pr], [["PR-B"], "PR-B"]);
  }
  shown = [];
  const first = approveDialog("approve", "PR-A"), late = answer["PR-A"], second = approveDialog("approve", "PR-A");
  answer["PR-A"](); await second; late(); await first;
  assert.deepEqual(shown, ["PR-A"]);  // 같은 요청을 두 번 눌러도 늦은 응답이 적던 의견을 지우지 않는다
})().catch(e => { console.error(e); process.exit(1); });
"""
        subprocess.run(["node", "-"], input=screen[start_at:screen.index("// 안 보낸 공급사에", start_at)] + run, text=True, encoding="utf-8", check=True)

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_retype_restores_type_only_fields(self):
        screen = (Path(__file__).resolve().parents[1] / "vdf/web/index.html").read_text(encoding="utf-8")
        start_at = screen.index("async function retypeRfq(")
        run = r"""
const assert = require("node:assert/strict");
const only = { STANDARD: "a_std", CUSTOM: "a_custom" }, trail = [{}], cache = { cand: ["쓰던 목록"] };
let form;
const make = type => {
  const elements = ["title", only[type]].map(name => ({ name, type: "text", value: "" }));
  for (const e of [...elements]) elements[e.name] = e;
  return { elements };
};
const $ = () => form, render = async () => { assert.equal(trail[0].cand, cache.cand); form = make(trail[0].type); };
const retype = value => retypeRfq({ form, value });
(async () => {
  form = make("STANDARD"); form.elements.title.value = "제목"; form.elements.a_std.value = "규격";
  await retype("CUSTOM"); form.elements.a_custom.value = "도면"; form.elements.title.value = "새 제목";
  await retype("STANDARD"); assert.deepEqual([form.elements.title.value, form.elements.a_std.value], ["새 제목", "규격"]);
  await retype("CUSTOM"); assert.equal(form.elements.a_custom.value, "도면");
  assert.equal("cand" in trail[0], false);  // 유형을 바꾸는 동안만 쓰던 목록을 씀
})().catch(e => { console.error(e); process.exit(1); });
"""
        subprocess.run(["node", "-"], input=screen[start_at:screen.index('document.addEventListener("invalid"', start_at)] + run,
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
