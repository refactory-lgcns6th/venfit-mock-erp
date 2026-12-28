"""구매요청 조회의 담당 구매자 사번과 옛 시연 DB 갱신."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from kit.web import Store
from tests import test_vdf_sap as sap
from tests.support import ROOT, StaffClients, dodam_client, start, vdf_client

VDF_ITEMS = sap.PR + "/A_PurchaseRequisitionItem"


class PurchaseBuyerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.gateway, cls.dodam_url, cls.data = env["vdf"].removesuffix("/api"), env["dodam"], env["data"]
        cls.admins = StaffClients(env["vdf_web"]), StaffClients(env["dodam_web"])

    def vdf_buyers(self, login):
        st, result = vdf_client(self.gateway, login)("GET", VDF_ITEMS)
        self.assertEqual(st, 200, result)
        return {(row["Plant"], row["YY1_ResponsibleBuyer"]) for row in result["d"]["results"]}

    def dodam_buyer(self, login, site):
        path = f"/purchase/sites/{site}/approval-requests"
        client = dodam_client(self.dodam_url, login)
        st, found = client("GET", path)
        self.assertEqual(st, 200, found)
        st, one = client("GET", path + "/" + found[0]["request_no"])
        self.assertEqual(st, 200, one)
        return one["buyer_emp_no"]

    def test_vdf_buyer_per_plant(self):
        self.assertEqual(self.vdf_buyers("P20101"), {("IC", "P20101")})
        self.assertEqual(self.vdf_buyers("P30101"), {("PT", "P30101")})
        self.assertEqual(self.vdf_buyers("P10031"), {("AS", "P10031")})
        self.assertEqual(self.vdf_buyers("M20101"), {("IC", "P20101")}, "요청자도 본다")

    def test_dodam_buyer_per_site(self):
        self.assertEqual(self.dodam_buyer("E2001", "IC"), "E2001")
        self.assertEqual(self.dodam_buyer("E9001", "AS"), "E9001")
        self.assertEqual(self.dodam_buyer("E1001", "IC"), "E2001", "요청자도 본다")

    def test_admin_can_clear_buyer(self):
        vdf, dodam = self.admins[0]["admin"], self.admins[1]["E0001"]
        cases = ((vdf, "/master/admin/plants", {"code": "IC"}, "buyer", "P20101", lambda: self.vdf_buyers("P20101"), {("IC", None)}),
                 (dodam, "/master/sites/HQ/admin/sites", {"site_code": "IC"}, "buyer_emp_no", "E2001",
                  lambda: self.dodam_buyer("E2001", "IC"), None))
        for client, path, key, column, old, read, empty in cases:
            with self.subTest(path):
                st, result = client("PUT", path, {**key, column: None})
                self.assertEqual(st, 200, result)
                self.addCleanup(client, "PUT", path, {**key, column: old})
                self.assertEqual(read(), empty)


class BuyerMigrationTest(unittest.TestCase):
    def upgraded(self, company, table, column, rows):
        """담당 구매자 열이 생기기 직전 DB(version 4)를 갱신한다."""
        folder = ROOT / company / "master"
        path = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))) / "master.sqlite3"
        store = Store("BUYER_MIGRATION_TEST_UNUSED", folder, str(path), "BUYER_MIGRATION_TEST_UNUSED")
        with closing(sqlite3.connect(path)) as db:
            db.executescript(store.schema + f"ALTER TABLE {table} DROP COLUMN {column};" + store.bootstrap + rows + "PRAGMA user_version=4;")
        for _ in range(2):
            store.init()
        with store.read() as c:
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
            return [tuple(r) for r in c.execute(f"SELECT * FROM {table} ORDER BY 1, 2")]

    def test_vdf(self):
        got = self.upgraded("vdf", "plant", "buyer", """
            INSERT INTO plant VALUES ('C01','IC','인천','인천 창고','PUR'),('C01','PT','평택','평택 창고','PUR'),('C01','AS','아산','아산 창고','P100');
            INSERT INTO department VALUES ('C01','IC','PUR','구매팀'),('C01','AS','P100','구매팀');
            INSERT INTO member(company_id,plant_code,login,dept_code,role) VALUES ('C01','IC','P20101','PUR','buyer'),('C01','AS','P10031','P100','buyer');""")
        self.assertEqual(got, [("C01", "AS", "아산", "아산 창고", "P100", "P10031"), ("C01", "HQ", "본사", "본사 관리동", "PUR", None),
                               ("C01", "IC", "인천", "인천 창고", "PUR", "P20101"), ("C01", "PT", "평택", "평택 창고", "PUR", None)])

    def test_dodam(self):
        got = self.upgraded("dodam", "site", "buyer_emp_no", """
            INSERT INTO site VALUES ('D01','IC','인천 1공장'),('D01','AS','안성 2공장');
            INSERT INTO employee(company_code,employee_id,name,dept) VALUES ('D01','E2001','윤구매','구매팀');""")
        self.assertEqual(got, [("D01", "AS", "안성 2공장", None), ("D01", "HQ", "본사", None), ("D01", "IC", "인천 1공장", "E2001")])


if __name__ == "__main__":
    unittest.main()
