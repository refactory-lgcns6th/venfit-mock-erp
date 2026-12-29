"""도담 직원 화면(#77): 추천견적 접수·직접 발주·외부 시스템 이름을 지우고(B3·B4·B6, D-01), 단가확정과 확정 건 불러오기 경로를 부른다. 서비스는 띄우지 않는다."""

import shutil
import subprocess
import unittest
from pathlib import Path

PAGE = (Path(__file__).resolve().parents[1] / "dodam" / "web" / "index.html").read_text(encoding="utf-8")


class DodamWebTest(unittest.TestCase):
    def test_removed_inbox_direct_order_and_system_name(self):
        for token in ("Ven:Fit", "QT_IN", "quote-inbox", "이 견적으로 발주"):
            self.assertNotIn(token, PAGE)

    def test_price_fix_and_order_load(self):
        for token in ("PRC_FIX", "/price-fixes", "/corrections", 'price_basis: "quote", selection_no'):
            self.assertIn(token, PAGE)

    def test_ux_structure_and_guards(self):
        for token in (
            ".split.list > .pane:first-child .grid-wrap",
            ".status b { display: inline-block;",
            ".status.bad",
            "fnHome.append(fnEl)",
            "visibleSaveForm",
            "isSameForm",
            "const queue = fn =>",
            '$("#screen").inert = true',
            "form.inert = true",
            'details:not([open])',
            "liveSum(v, t => t.charges)",
            "배송비 포함 금액(부가세 별도)",
            "납기 초과",
            "단가확정/저장",
            "발주 저장",
            "응답 저장",
            "입고 등록",
            "새 버전으로 저장",
        ):
            self.assertIn(token, PAGE)
        self.assertNotIn("최저가", PAGE)
        self.assertNotIn('<button class="btn" type="submit">저장</button>', PAGE)

    def test_list_column_order(self):
        req_cols = [PAGE.index(c, PAGE.index("청구품의")) for c in ('["품의번호"', '["요청 제목"', '["결재"', '["요청일"', '["잔량/요청"', '["문서유형"')]
        self.assertEqual(req_cols, sorted(req_cols))
        rfq_start = PAGE.index("견적요청서 (")
        rfq_cols = [PAGE.index(c, rfq_start) for c in ('["RFQ번호"', '["제목"', '["제출기한"', '["발송/응답"', '["유형"', '["청구품의"')]
        self.assertEqual(rfq_cols, sorted(rfq_cols))

    def node(self, *parts):
        """화면 스크립트 조각을 Node.js 로 실행한다. 조각은 (시작 표식, 끝 표식) 또는 코드 문자열."""
        code = [p if isinstance(p, str) else PAGE[PAGE.index(p[0]):PAGE.index(p[1], PAGE.index(p[0]))] for p in parts]
        subprocess.run(["node", "-"], input="\n".join(['const assert = require("node:assert/strict");', *code]), text=True, encoding="utf-8", check=True)

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_period_and_code_filters(self):
        self.node(("const esc = ", "const won = "), 'let now = "2026-12-26"; const today = () => now, cache = {}, accounts = { employees: [] };',
                  ("function period(", "const LOOK = "), """
const docs = ["2026-06-01", "2026-09-20 10:00:00", "2026-12-13"];
assert.deepEqual(period(docs), { from: "2026-09-13", to: "2026-12-26" });
now = "2027-06-20";  // 시연 데이터보다 6개월 뒤에 띄워도 최근 문서가 나온다
assert.deepEqual(docs.filter(d => inPeriod(d, period(docs))), docs.slice(1));
now = "2026-07-01";  // 오늘보다 뒤 날짜의 문서도 나온다
assert.deepEqual(docs.filter(d => inPeriod(d, period(docs))), docs);
assert.equal(period(docs, {}, true).from, "2026-04-01");
now = "2027-06-20";
assert.equal(period(docs, {}, true).from, "2026-06-01");  // 승인 대기는 오래된 것도 빠지지 않는다
assert.deepEqual(period(docs, { from: "2026-01-01", to: "2026-02-01" }), { from: "2026-01-01", to: "2026-02-01" });
assert.deepEqual(period([]), { from: "2027-03-20", to: "2027-06-20" });
const vendors = [{ vendor_code: "V10", name: "한길호스" }, { vendor_code: "V100", name: "동해포장" }], find = q => ["V10", "V100"].filter(codeHit(q, vendors, "vendor_code"));
assert.deepEqual(find(""), ["V10", "V100"]);
assert.deepEqual(find("v10"), ["V10"]);  // 등록된 코드와 같으면 그 코드만
assert.deepEqual(find("V1"), ["V10", "V100"]);
assert.deepEqual(find("동해"), ["V100"]);
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_grid_total_row(self):
        self.node(("const esc = ", "const quoteAmount = "), ("function grid(", "const fields = "), r"""
const rows = [{ n: 0.1 }, { n: 0.2 }, { n: 1200 }], cols = [["이름", () => "x"], ["수량", r => r.n, "num", r => r.n]];
assert.match(grid(cols, rows, r => r.n), /<tfoot>.*<td class="num">1,200\.3<\/td>/);
assert.match(grid(cols, [...rows, { n: NaN }], r => r.n), /<tfoot>.*<td class="num"><\/td><\/tr><\/tfoot>/);  // 다른 통화가 섞이면 합계를 비운다
assert.doesNotMatch(grid(cols, [], r => r.n), /tfoot/);
assert.doesNotMatch(grid(cols.slice(0, 1), rows, r => r.n), /tfoot/);
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_order_total_excludes_cancelled_orders(self):
        self.node(("const orderTotal = ", ";"), """
const order = (order_state, supply_amount_minor, currency) => ({ order_state, supply_amount_minor, lines: [{ currency }] });
const active = order("open", 120000, "KRW"), cancelled = order("cancelled", 583600, "KRW");
assert.equal([active, cancelled].reduce((sum, o) => sum + orderTotal(o), 0), 120000);
assert.equal(orderTotal(order("cancelled", 42, "USD")), 0);
assert.equal(orderTotal(order("open", 42, "USD")), NaN);
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_apply_and_bulk_preserve_drafts(self):
        self.node("""
let click, dirty, s;
const events = [], cur = "test", S_ = () => s, S = () => "/AS";
const document = { addEventListener: (_, fn) => { click = fn; } };
const $ = selector => selector === "#dlg" ? { close: () => events.push("close") } : dirty;
const say = (_, bad) => { if (bad) events.push("notice"); };
const bulkDialog = nos => events.push(...nos), rcvDialog = () => events.push("rcv");
const draw = () => events.push("draw");
const lookDialog = () => {}, deleteReqDialog = () => {};
""", ("const LOOSE = ", "const isSameForm"), ("function draftBlocks(", "// 날짜는"),
                  ('document.addEventListener("click", e => {', 'document.addEventListener("input", e => {'), """
const press = act => click({ target: { closest: selector => selector === "button[data-act]"
  ? { dataset: { act, no: "QP2", fix: "V1" }, closest: () => null } : null } });

for (const [act, blocked, allowed] of [
  ["req-pick", ["close", "notice"], ["close", "draw"]],
  ["bulk", ["notice"], ["QP1"]],
  ["ord-apply", ["notice"], ["rcv"]],
]) {
  s = { sel: "QP1", checks: new Set(["QP1"]), snap: { qty: 7 } };
  dirty = true;
  press(act);
  assert.deepEqual(events.splice(0), blocked);
  assert.equal(s.sel, "QP1");
  assert.deepEqual(s.snap, { qty: 7 });
  dirty = false;
  press(act);
  assert.deepEqual(events.splice(0), allowed);
  if (act === "req-pick") {
    assert.equal(s.sel, "new");
    assert.deepEqual(s.prefill, { request: "QP2", fix: "V1" });
  }
}
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_site_switch_never_saves_the_old_form_to_the_new_site(self):
        self.node("""
const site = { value: "IC" }, tools = {}, other = {}, fnEl = {}, fnHome = { append() {} }, layout = {}, checks = [];
let forms = [], load, saved;
const screen = { set innerHTML(_) { forms = []; } };
const dlg = { open: false, close() { this.open = false; } };
const $ = s => s === "#site" ? site : s === "#screen" ? screen : s === "#dlg" ? dlg : s.startsWith(".tools") ? tools[s] ||= {} : other;
const document = { activeElement: null, querySelectorAll: s => s === "#screen form.save" ? forms : [] };
const localStorage = { setItem: (_, v) => { saved = v; } };
const SCREENS = { rcv: 1 }, MNAME = {}, NEW = {}, can = () => true, has = () => false, nameOf = x => x, say = () => {}, guide = () => {}, fail = assert.fail;
const api = (_, path) => new Promise((ok, no) => checks.push({ path, ok: () => ok({ permissions: [] }), no }));
const scrRcv = async () => { await load; forms = [{ drawn: S(), closest: () => null }]; };
const scrReq = null, scrRfq = null, scrOrd = null;
""", "let me, st = {}, opened = [], cur = 'rcv', cache = {};", ("let siteTurn = ", "const empName = "), ("async function switchSite(", "function profile("),
                  ("const visibleSaveForm = ", "function stash("), ("let drawing = ", "const openScreen = "), ("async function render(", "async function run("), """
const save = $(".tools [data-tool=save]"), tick = () => new Promise(r => setImmediate(r));
const change = to => { site.value = to; return switchSite(); };
(async () => {
  const first = switchSite(); checks.shift().ok(); await first;
  assert.deepEqual([S(), forms[0].drawn, save.disabled], ["/sites/IC", "/sites/IC", false]);

  let moving = change("AS");
  assert.equal(checks[0].path, "/master/sites/AS/me");
  assert.equal(S(), "/sites/IC");  // 권한을 묻는 동안 보이는 양식은 보이던 사업장으로 저장한다
  checks.shift().no(new Error("조회 실패"));
  await assert.rejects(moving, /조회 실패/);
  assert.deepEqual([site.value, S(), saved, forms.length, save.disabled], ["IC", "/sites/IC", "IC", 1, false]);

  let drawn; load = new Promise(r => { drawn = r; });
  moving = change("AS"); dlg.open = true; checks.shift().ok(); await tick();
  assert.deepEqual([S(), forms.length, save.disabled, dlg.open], ["/sites/AS", 0, true, false]);  // 그리는 동안 옛 양식과 창이 남지 않는다
  drawn(); await moving;
  assert.deepEqual([forms[0].drawn, saved, save.disabled], ["/sites/AS", "AS", false]);

  const slow = change("HQ"), last = change("IC"), [a, b] = checks.splice(0);
  b.ok(); await last; a.ok(); await slow;
  assert.deepEqual([S(), site.value, saved], ["/sites/IC", "IC", "IC"]);  // 늦게 온 앞 응답이 마지막 선택을 되돌리지 않는다

  const early = change("AS"), back = change("IC"), again = change("AS"), [x, y, z] = checks.splice(0);
  z.ok(); await again; forms[0].typed = "새 입력"; dlg.open = true;
  x.ok(); y.ok(); await Promise.all([early, back]);
  assert.deepEqual([S(), forms[0].typed, dlg.open], ["/sites/AS", "새 입력", true]);  // 같은 사업장의 늦은 앞 응답이 새 입력과 창을 지우지 않는다
  const failed = change("IC"), middle = change("AS"), latest = change("IC"), [p, q, r] = checks.splice(0);
  p.no(new Error("조회 실패")); await assert.rejects(failed, /조회 실패/);
  assert.equal(site.value, "IC");  // 같은 사업장의 앞 실패가 마지막 선택을 되돌리지 않는다
  q.ok(); r.ok(); await Promise.all([middle, latest]);
  assert.deepEqual([S(), site.value], ["/sites/IC", "IC"]);

  let free; queue(() => new Promise(r => { free = r; }));  // 앞 화면을 아직 그리는 중
  const waits = change("AS"); checks.shift().ok(); await tick();
  const fails = change("HQ"); checks.shift().no(new Error("조회 실패"));
  await assert.rejects(fails, /조회 실패/); free(); await waits;
  assert.deepEqual([S(), site.value], ["/sites/IC", "IC"]);  // 기다리던 전환이 되돌린 선택과 다른 사업장을 열지 않는다
})().catch(e => { console.error(e); process.exit(1); });
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_advice_sent_once(self):
        self.node("""
const s = { sel: "PO1/1" }, cur = "rcv", no = "PO1", line = "1", form = { qty: { value: "2" }, dataset: {} }, sent = [], said = [];
let cache = {}, same = true, draft = true, renders = 0, reply;
const $ = () => form, S = () => "/AS", S_ = () => s, syncTools = () => {}, isSameForm = () => same, hasDraft = () => draft;
const queue = async fn => fn(), render = async () => { renders++; }, say = m => said.push(m), fail = e => said.push(e.message);
const api = (...a) => { sent.push(a); return new Promise((ok, no) => { reply = { ok, no }; }); };
const tick = () => new Promise(r => setTimeout(r, 5));
""", ("async function run(", "// 여러 건을"), "const acts = {", ("    advice: () =>", "    revoke: () =>"), """};
(async () => {
  acts.advice(); acts.advice();
  assert.equal(sent.length, 1);  // 저장 중에는 다시 보내지 않는다
  reply.no(new Error("거절")); await tick();
  assert.deepEqual([form.inert, form.qty.value, said.pop(), cache.advice], [false, "2", "거절", undefined]);  // 실패하면 입력을 두고 잠금을 푼다
  acts.advice(); same = false;  // 응답 전에 다른 라인을 고른다
  assert.equal(sent.length, 2);
  reply.ok({ advice_no: "RA1" }); await tick();
  assert.deepEqual(cache.advice, { sel: "PO1/1", no: "RA1", qty: "2" });
  assert.ok(said.pop().includes("RA1"));
  assert.equal(renders, 0);  // 새로 고른 라인의 입력은 건드리지 않는다
  form.inert = draft = false; acts.advice();  // 응답 전에 [조회]로 양식이 새로 그려지고 쓰던 입력은 없다
  reply.ok({ advice_no: "RA2" }); await tick();
  assert.equal(renders, 1);  // 새 양식에 번호를 채우려고 다시 그린다
})().catch(e => { console.error(e); process.exit(1); });
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_keyboard_filter_blocks_save_until_redraw_finishes(self):
        self.node("""
const handlers = {}, tools = {}, timers = [], sent = [], errors = [];
const cur = "reqReg", s = { sel: "new" }, S_ = () => s, S = () => "/AS", cache = {};
let form, detail, loading, reply;
const screen = { contains: f => f === form };
const document = {
  querySelectorAll: () => form ? [form] : [],
  addEventListener(type, fn, capture) { (handlers[type] ||= [[], []])[capture ? 0 : 1].push(fn); },
};
const fire = (type, target, key) => {
  for (const fn of handlers[type].flat()) fn({ target, key, preventDefault() {} });
};
const $ = selector => {
  if (selector === "#screen") return screen;
  if (selector === "#dlg" || selector === ".top") return {};
  if (selector.startsWith(".tools")) return tools[selector] ||= {};
  if (selector.startsWith("#screen form[data-dirty]")) return form?.dataset.dirty || form?.dataset.saving;
};
const save = $(".tools [data-tool=save]");
Object.assign(save, { dataset: { tool: "save" }, closest: q => q === "button[data-tool]" ? save : null,
  click: () => { if (!save.disabled) fire("click", save); } });
const condition = { value: "품의", closest: () => null, matches: q => q.includes("[data-q]") };
const layout = {}, fnHome = { append() {} }, fnEl = {}, has = () => true, syncChrome = () => syncTools();
const say = () => {}, guide = () => {}, fail = e => errors.push(e.message), readFiles = async () => [];
const scrRfq = assert.fail, scrOrd = assert.fail, scrRcv = assert.fail;
const setTimeout = fn => timers.push(fn), tick = () => new Promise(resolve => setImmediate(resolve));
const api = (_, path, body) => { sent.push([path, body.title]); return new Promise((ok, no) => { reply = { ok, no }; }); };
async function scrReq() {
  await loading;
  detail = s.sel;
  form = detail === "new" ? { id: "req-form", dataset: {}, closest: () => null, querySelectorAll: () => [],
    doc_type: {}, title: { value: "" }, need_by: {}, reason: {}, remark: {}, submit: {},
    requestSubmit() { fire("submit", this); } } : null;
}
""", ("const visibleSaveForm =", "function syncChrome("), ("let drawing =", "const openScreen ="),
                  ("const NEW =", "// 여러 건을"), ('document.addEventListener("click", e => {', '$("#me").addEventListener'),
                  ('document.addEventListener("submit", e => {', 'api("GET", "/session").then'), """
(async () => {
  for (const key of ["Enter", "Tab"]) {
    s.sel = "new";
    await draw();
    let finish;
    loading = new Promise(resolve => { finish = resolve; });
    fire("keydown", condition, key);
    fire("change", condition);
    if (key === "Tab") {
      timers.shift()();
    }
    await tick();
    assert.equal(screen.inert, true);
    fire("keydown", condition, "F8");
    save.click();
    await tick();
    assert.equal(sent.length, 0, `${key} 확정 뒤 다시 그리는 중에는 저장하지 않는다`);
    finish();
    await drawing;
    await tick();

    const title = `${key}로 조회한 뒤 작성한 제목`;
    form.title.value = title;
    form.dataset.dirty = "1";
    save.click();
    await tick();
    reply.no(new Error("저장 실패"));
    await tick();
    assert.deepEqual([screen.inert, form.inert, save.disabled, form.title.value, errors.pop()],
      [false, false, false, title, "저장 실패"]);
    fire("keydown", condition, "F8");
    await tick();
    assert.deepEqual(sent.splice(0), [["/purchase/AS/approval-requests", title], ["/purchase/AS/approval-requests", title]]);
    reply.ok({ request_no: "QP1" });
    await tick();
    assert.deepEqual([s.sel, detail, form], ["QP1", "QP1", null]);
    timers.length = 0;
  }
})().catch(e => { console.error(e); process.exit(1); });
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_batch_runs_one_by_one(self):
        self.node(("async function inOrder(", "// 처리하는 동안"), """
const err = status => Object.assign(new Error("거절"), { status }), wait = () => new Promise(r => setTimeout(r, 5));
const go = async (bad, goOn) => {
  let busy = 0; const sent = [];
  const r = await inOrder(["A", "B", "C"], async x => { assert.equal(busy++, 0, "앞 건이 끝나기 전에 보내지 않는다"); sent.push(x); await wait(); busy--; if (x === "B" && bad) throw bad; return x + "1"; }, goOn);
  return { sent, done: r.done.map(d => d[1]), failed: r.failed.map(f => f[0]), left: r.left };
};
(async () => {
  assert.deepEqual(await go(null, refused), { sent: ["A", "B", "C"], done: ["A1", "B1", "C1"], failed: [], left: [] });
  assert.deepEqual(await go(err(409), refused), { sent: ["A", "B", "C"], done: ["A1", "C1"], failed: ["B"], left: [] });  // 업무 오류는 그 건만 실패
  for (const e of [err(502), err(401), new TypeError("연결 끊김")]) assert.deepEqual(await go(e, refused), { sent: ["A", "B"], done: ["A1"], failed: ["B"], left: ["C"] });
  assert.deepEqual((await go(err(409), () => false)).left, ["C"]);  // 입고는 어떤 오류든 멈춘다
})().catch(e => { console.error(e); process.exit(1); });
""")

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_quote_totals_skip_deleted_lines(self):
        self.node(("const liveTotals =", "// 발주는 통화 하나로만"), """
const quote = { shipping_minor: 5, lines: [
  { line_no: 10, amount_minor: 100, attrs: { setup_minor: 7, lead_days: 3 } }, { line_no: 20, amount_minor: 200, attrs: {} }] };
const rfq = (...deleted) => ({ lines: [10, 20].map((line_no, i) => ({ line_no, deleted: deleted[i] })) });
assert.deepEqual(liveTotals(rfq(false, false), quote), { supply: 300, charges: 12 });
assert.deepEqual(liveTotals(rfq(true, false), quote), { supply: 200, charges: 5 });
assert.equal(liveTotals(rfq(true, true), quote), null);
quote.lines[0].amount_minor = null;
assert.equal(liveTotals(rfq(false, false), quote).supply, null);
assert.equal(liveTotals(rfq(true, false), quote).supply, 200);
""")


if __name__ == "__main__":
    unittest.main()
