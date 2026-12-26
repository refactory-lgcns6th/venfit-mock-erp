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

    @unittest.skipUnless(shutil.which("node"), "화면 스크립트를 실행할 Node.js 필요")
    def test_quote_totals_skip_deleted_lines(self):
        source = PAGE[PAGE.index("const liveTotals ="):PAGE.index("const orderAmount =")]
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
