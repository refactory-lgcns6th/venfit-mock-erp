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
            ".rcv-top .grid-wrap",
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

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_quote_totals_skip_deleted_lines(self):
        source = PAGE[PAGE.index("const liveTotals ="):PAGE.index("// 발주는 통화 하나로만")]
        run = """
const assert = require("node:assert/strict");
const quote = { shipping_minor: 5, lines: [
  { line_no: 10, amount_minor: 100, attrs: { setup_minor: 7, lead_days: 3 } }, { line_no: 20, amount_minor: 200, attrs: {} }] };
const rfq = (...deleted) => ({ lines: [10, 20].map((line_no, i) => ({ line_no, deleted: deleted[i] })) });
assert.deepEqual(liveTotals(rfq(false, false), quote), { supply: 300, charges: 12 });
assert.deepEqual(liveTotals(rfq(true, false), quote), { supply: 200, charges: 5 });
assert.equal(liveTotals(rfq(true, true), quote), null);
quote.lines[0].amount_minor = null;
assert.equal(liveTotals(rfq(false, false), quote).supply, null);
assert.equal(liveTotals(rfq(true, false), quote).supply, 200);
"""
        subprocess.run(["node", "-"], input=source + run, text=True, encoding="utf-8", check=True, timeout=10)


if __name__ == "__main__":
    unittest.main()
