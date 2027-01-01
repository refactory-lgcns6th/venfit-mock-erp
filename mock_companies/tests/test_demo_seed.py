"""시연 시드(vdf/make_seed.py, dodam/make_seed.py 생성분): FK 오류 없이 들어가고 요청 ≥ 발주 ≥ 입고, 견적 단가 = 발주 단가,
발송한 견적요청에는 메일 기록, 시드 이벤트는 발행·처리가 끝나 있는지 본다."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DemoSeed(unittest.TestCase):
    def load(self, company, main, other):
        """서비스 DB 두 개를 시드로 만들고 main 연결에 other 를 o 로 붙인다."""
        tmp = Path(tempfile.mkdtemp(prefix="seed-check-"))
        for name in (main, other):
            here = ROOT / company / name
            c = sqlite3.connect(tmp / name)
            c.execute("PRAGMA foreign_keys=ON")
            c.executescript("".join((here / f).read_text(encoding="utf-8") for f in ("schema.sql", "bootstrap.sql", "seed.sql") if (here / f).exists()))
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [], name)
            c.close()
        c = sqlite3.connect(tmp / main)
        c.execute("ATTACH ? AS o", (str(tmp / other),))
        self.addCleanup(c.close)
        return c

    def none(self, c, checks):
        for label, sql in checks.items():
            self.assertEqual(c.execute(sql).fetchall(), [], label)

    def test_vdf(self):
        c = self.load("vdf", "purchase", "mail")
        self.none(c, {
            "발주 합계 ≤ 요청 수량": "SELECT l.request_id, l.request_idx FROM purchase_order_line l JOIN purchase_order h ON h.id=l.order_id WHERE h.state='purchase' "
                                "GROUP BY 1, 2 HAVING SUM(l.qty_milli) > (SELECT qty_milli FROM purchase_request_line r WHERE r.request_id=l.request_id AND r.line_no=l.request_idx)",
            "입고(역분개 차감) ≤ 발주": "SELECT g.order_id, g.line_no FROM goods_receipt g JOIN purchase_order_line l ON l.order_id=g.order_id AND l.line_no=g.line_no "
                                  "GROUP BY 1, 2 HAVING SUM(CASE g.is_reversal WHEN 1 THEN -g.qty_milli ELSE g.qty_milli END) > MAX(l.qty_milli)",
            "발주 품목에 단가·납기": "SELECT l.order_id FROM purchase_order_line l JOIN purchase_order h ON h.id=l.order_id "
                              "WHERE h.state='purchase' AND l.qty_milli>0 AND (l.unit_minor IS NULL OR l.delivery_on IS NULL)",
            "낙찰 견적 단가 = 발주 단가": "SELECT a.order_id FROM award a JOIN vendor_offer_line v ON v.offer_id=a.offer_id "
                                  "JOIN purchase_order_line l ON l.order_id=a.order_id AND l.line_no=v.order_line WHERE l.qty_milli>0 AND l.unit_minor<>v.unit_minor",
            "발송한 견적요청에 메일": "SELECT record_id FROM audit_event WHERE entity='purchase_order' AND after_state='sent' "
                              "AND CAST(record_id AS INTEGER) NOT IN (SELECT res_id FROM o.mail_document WHERE template='RFQ')",
            "이벤트 발행 끝남": "SELECT id FROM outbox_event WHERE published_at IS NULL UNION ALL SELECT id FROM o.outbox_event WHERE published_at IS NULL",
            "처리한 메일 이벤트가 메일 아웃박스에 있음": "SELECT id FROM processed_event EXCEPT SELECT id FROM o.outbox_event",
        })
        done = c.execute("SELECT count(DISTINCT l.request_id) FROM purchase_order_line l JOIN purchase_order h ON h.id=l.order_id WHERE h.state='purchase'").fetchone()[0]
        self.assertTrue(40 <= done <= 60, done)

    def test_supplier_tax_numbers(self):
        """벤핏은 검증 숫자가 틀린 사업자등록번호의 업체를 추천에서 뺀다."""
        vdf, dodam = self.load("vdf", "master", "purchase"), self.load("dodam", "master", "purchase")
        numbers = [n for c, sql in ((vdf, "SELECT tax_number FROM supplier"), (dodam, "SELECT replace(biz_no, '-', '') FROM vendor")) for n, in c.execute(sql)]
        self.assertEqual(len(numbers), len(set(numbers)))
        for number in numbers:
            self.assertRegex(number, r"^00000\d{5}$")
            self.assertNotEqual(number, "0000000000")  # 계산은 맞지만 백엔드가 거절한다
            d = [int(x) for x in number]
            total = sum(a * b for a, b in zip(d, (1, 3, 7, 1, 3, 7, 1, 3, 5))) + d[8] * 5 // 10
            self.assertEqual((total + d[9]) % 10, 0, number)

    def test_dodam(self):
        c = self.load("dodam", "purchase", "receiving")
        both = lambda a, b: f"SELECT * FROM ({a} EXCEPT {b}) UNION ALL SELECT * FROM ({b} EXCEPT {a})"  # 양쪽 차집합
        line = "JOIN purchase_order h ON h.company_code=l.company_code AND h.site_code=l.site_code AND h.order_no=l.order_no"
        self.none(c, {
            "발주 합계 ≤ 요청 수량": f"SELECT l.site_code, l.source_request, l.source_request_line FROM purchase_order_line l {line} WHERE h.order_state='issued' "
                                "GROUP BY 1, 2, 3 HAVING SUM(l.ordered_qty_milli) > (SELECT requested_qty_milli FROM approval_request_line q "
                                "WHERE q.site_code=l.site_code AND q.request_no=l.source_request AND q.line_no=l.source_request_line)",
            "입고 ≤ 발주": "SELECT g.site_code, g.order_no, g.order_line FROM o.receipt g JOIN purchase_order_line l "
                         "ON l.site_code=g.site_code AND l.order_no=g.order_no AND l.line_no=g.order_line GROUP BY 1, 2, 3 HAVING SUM(g.received_qty_milli) > MAX(l.ordered_qty_milli)",
            "검사 합격+불합격 = 입고": "SELECT i.receipt_no FROM o.receipt_inspection i JOIN o.receipt g USING (company_code, site_code, order_no, order_line, receipt_no) "
                                 "WHERE i.accepted_qty_milli + i.rejected_qty_milli <> g.received_qty_milli",
            "낱개 품목에 소수 수량 없음": "SELECT order_no, ordered_qty_milli FROM purchase_order_line WHERE ordered_qty_milli % 1000 "
                               "UNION ALL SELECT request_no, requested_qty_milli FROM approval_request_line WHERE requested_qty_milli % 1000 "
                               "UNION ALL SELECT receipt_no, received_qty_milli FROM o.receipt WHERE received_qty_milli % 1000 "
                               "UNION ALL SELECT receipt_no, accepted_qty_milli FROM o.receipt_inspection WHERE accepted_qty_milli % 1000 OR rejected_qty_milli % 1000 "
                               "UNION ALL SELECT receipt_no, qty_milli FROM o.stock_in_event WHERE qty_milli % 1000",
            "재고 반영 = 합격(검사 없으면 입고)": "SELECT s.receipt_no FROM o.stock_in_event s JOIN o.receipt g USING (company_code, site_code, order_no, order_line, receipt_no) "
                                       "LEFT JOIN o.receipt_inspection i USING (company_code, site_code, order_no, order_line, receipt_no) "
                                       "WHERE s.qty_milli <> COALESCE(i.accepted_qty_milli, g.received_qty_milli)",
            "재고 반영 사본이 같음": both("SELECT site_code, order_no, order_line, receipt_no, qty_milli, posted_at FROM o.stock_in_event",
                                     "SELECT site_code, order_no, order_line, receipt_no, qty_milli, posted_at FROM order_line_receipt"),
            "견적 단가 = 발주 단가": "SELECT l.order_no FROM purchase_order_line l JOIN rfq_response_line q ON q.response_id=l.quote_response AND q.line_no=l.quote_line "
                              "WHERE l.unit_price_minor<>q.unit_price_minor OR l.ordered_qty_milli>q.offered_qty_milli",
            "단가확정 = 발주 거래처·견적·품의 행": f"SELECT l.order_no FROM purchase_order_line l {line} JOIN supplier_selection s ON s.selection_id=l.selection_id "
                                       "WHERE s.vendor_code<>h.vendor_code OR s.response_id<>l.quote_response OR s.request_no<>l.source_request OR s.request_line<>l.source_request_line",
            "이벤트 발행 끝남": "SELECT id FROM o.outbox_event WHERE published_at IS NULL",
            "처리 기록 = 발행 이벤트": both("SELECT id FROM processed_event", "SELECT id FROM o.outbox_event"),
        })
        done = c.execute(f"SELECT count(DISTINCT l.site_code || l.source_request) FROM purchase_order_line l {line} WHERE h.order_state='issued'").fetchone()[0]
        self.assertTrue(40 <= done <= 60, done)


if __name__ == "__main__":
    unittest.main()
