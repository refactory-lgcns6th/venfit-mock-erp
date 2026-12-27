"""도담 직원 화면(#77): 추천견적 접수·직접 발주·외부 시스템 이름을 지우고(B3·B4·B6, D-01), 단가확정과 확정 건 불러오기 경로를 부른다. 서비스는 띄우지 않는다."""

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


if __name__ == "__main__":
    unittest.main()
