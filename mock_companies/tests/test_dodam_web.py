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
            "quoteAmount(v.response.charges_minor",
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


if __name__ == "__main__":
    unittest.main()
