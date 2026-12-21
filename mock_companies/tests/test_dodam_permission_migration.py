"""도담 기준정보 DB 갱신 001: 추천견적(QT_IN) 권한 폐지와 단가확정(PRC_FIX) 부여를 역할별로 확인한다. 서비스는 띄우지 않는다."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from tests.support import ROOT
from kit.web import Store

OLD_SCHEMA = (ROOT / "tests" / "fixtures" / "dodam_master_v0.sql").read_text(encoding="utf-8")
OLD_ROWS = """
INSERT INTO site VALUES ('D01','HQ','본사');
INSERT INTO employee VALUES ('D01','E0001','관리자','전산팀');
INSERT INTO site_permission VALUES ('D01','HQ','E0001','MST','read'),('D01','HQ','E0001','MST','manage');
INSERT INTO site VALUES ('D01','IC','인천 1공장'),('D01','AS','안성 2공장');
INSERT INTO employee VALUES ('D01','E1001','정생산','생산팀'),('D01','E2001','윤구매','구매팀'),('D01','E2002','오승인','구매팀'),('D01','E9001','안구매','안성 구매팀');
INSERT INTO site_permission VALUES
 ('D01','IC','E2001','RFQ','create'),('D01','IC','E2001','RFQ','read'),('D01','IC','E2001','QT_IN','create'),('D01','IC','E2001','QT_IN','read'),
 ('D01','IC','E2002','RFQ','read'),('D01','IC','E2002','QT_IN','create'),('D01','IC','E2002','QT_IN','read'),
 ('D01','AS','E9001','RFQ','create'),('D01','AS','E9001','RFQ','read'),('D01','AS','E9001','QT_IN','read'),
 ('D01','IC','E9001','QT_IN','create'),
 ('D01','IC','E2001','PUR_REQ','create'),('D01','IC','E2001','PUR_REQ','read'),('D01','IC','E2001','PUR_ORD','create'),
 ('D01','AS','E9001','PUR_REQ','create'),('D01','AS','E9001','PUR_REQ','read'),('D01','AS','E9001','PUR_ORD','create'),
 ('D01','IC','E1001','PUR_REQ','create'),('D01','IC','E1001','PUR_REQ','read');
PRAGMA user_version=0;
"""


class PriceFixPermissionMigrationTest(unittest.TestCase):
    def test_price_fix_goes_only_to_rfq_writers(self):
        """구매 담당(그 사업장 RFQ 작성 권한)만 PRC_FIX 작성·조회를 받는다. QT_IN 만 가진 사번은 아무것도 새로 받지 않고, QT_IN 은 사라진다."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            store = Store("DODAM_MIGRATION_TEST_UNUSED", ROOT / "dodam" / "master", "unused.sqlite3", "DODAM_MIGRATION_TEST_UNUSED")
            store.path = str(Path(tmp) / "master.sqlite3")
            with closing(sqlite3.connect(store.path)) as db:
                db.executescript(OLD_SCHEMA + OLD_ROWS)
            for start in (1, 2):  # 두 번째 기동은 이미 적용한 갱신을 건너뛴다
                store.init()
                with closing(sqlite3.connect(store.path)) as db:
                    got = db.execute("SELECT site_code, employee_id, menu_code, action_code FROM site_permission "
                                     "WHERE menu_code IN ('PRC_FIX','RFQ','QT_IN') ORDER BY 1, 2, 3, 4").fetchall()
                    version = db.execute("PRAGMA user_version").fetchone()[0]
                    broken = db.execute("PRAGMA foreign_key_check").fetchall()
                    requests = db.execute("SELECT site_code, employee_id, action_code FROM site_permission "
                                          "WHERE menu_code='PUR_REQ' ORDER BY 1, 2, 3").fetchall()
                    employee = db.execute("SELECT name, dept, password_hash, locked, api_key_hash, api_key_version FROM employee "
                                          "WHERE company_code='D01' AND employee_id='E2001'").fetchone()
                self.assertEqual((version, broken), (len(store.migrations), []), start)
                self.assertEqual(employee, ("윤구매", "구매팀", None, 0, None, 0), start)
                self.assertEqual(requests, [("AS", "E9001", "read"), ("IC", "E1001", "create"),
                                            ("IC", "E1001", "read"), ("IC", "E2001", "read")], start)
                self.assertEqual(got, [
                    ("AS", "E9001", "PRC_FIX", "create"), ("AS", "E9001", "PRC_FIX", "read"), ("AS", "E9001", "RFQ", "create"), ("AS", "E9001", "RFQ", "read"),
                    ("IC", "E2001", "PRC_FIX", "create"), ("IC", "E2001", "PRC_FIX", "read"), ("IC", "E2001", "RFQ", "create"), ("IC", "E2001", "RFQ", "read"),
                    ("IC", "E2002", "RFQ", "read"),  # QT_IN 작성만 있던 결재권자: RFQ 작성도 PRC_FIX 도 받지 않는다
                ], start)  # E9001 의 인천 QT_IN 은 인천 RFQ 작성 권한이 없으므로 인천 PRC_FIX 가 되지 않는다. E1001 은 그대로

    def test_v2_demo_purchase_read_is_restored(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            store = Store("DODAM_MIGRATION_TEST_UNUSED", ROOT / "dodam" / "master", "unused.sqlite3", "DODAM_MIGRATION_TEST_UNUSED")
            store.path = str(Path(tmp) / "master.sqlite3")
            with closing(sqlite3.connect(store.path)) as db:
                db.executescript(OLD_SCHEMA + OLD_ROWS)
                for migration in store.migrations[:2]:
                    db.executescript(migration.read_text(encoding="utf-8"))
                db.executescript("DELETE FROM site_permission WHERE menu_code='PUR_REQ' AND employee_id IN ('E2001','E9001');"
                                 "PRAGMA user_version=2;")
            store.init()
            with store.read() as db:
                grants = db.execute("SELECT site_code, employee_id, action_code FROM site_permission WHERE menu_code='PUR_REQ' "
                                    "AND employee_id IN ('E2001','E9001') ORDER BY 1, 2").fetchall()
                self.assertEqual([tuple(row) for row in grants], [("AS", "E9001", "read"), ("IC", "E2001", "read")])


if __name__ == "__main__":
    unittest.main()
