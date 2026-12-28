import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from kit.web import Store, one
from tests.support import start

FIXTURE = Path(__file__).with_name("fixtures") / "vdf_purchase_v1.sql"
PURCHASE = Path(__file__).resolve().parents[1] / "vdf" / "purchase"


class VdfMasterMigrationTest(unittest.TestCase):
    def test_upgrade_removes_grants_and_matches_fresh_schema(self):
        temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        old = Store("TEST_VDF_MIGRATION_DB", PURCHASE.parent / "master", str(temp / "old.sqlite3"), "TEST_VDF_MIGRATION_SEED")
        fresh = Store("TEST_VDF_MIGRATION_DB", PURCHASE.parent / "master", str(temp / "fresh.sqlite3"), "TEST_VDF_MIGRATION_SEED")
        account_sql = "SELECT * FROM member WHERE login='admin'"
        with closing(old.connect()) as c:
            c.executescript(old.schema + old.bootstrap + """
                ALTER TABLE plant DROP COLUMN buyer;
                CREATE TABLE oauth_grant (
                  grant_id TEXT PRIMARY KEY, company TEXT NOT NULL, plant TEXT NOT NULL, login TEXT NOT NULL,
                  client_id TEXT NOT NULL, scope TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, revoked_at TEXT,
                  FOREIGN KEY(company, plant, login) REFERENCES member(company_id, plant_code, login)
                ) STRICT;
                INSERT INTO oauth_grant(grant_id, company, plant, login, client_id, scope)
                VALUES ('grant1', 'C01', 'HQ', 'admin', 'VENFIT', 'API_PRODUCT_SRV');
                PRAGMA user_version=3;
            """)
            account = tuple(c.execute(account_sql).fetchone())
        old.init()
        fresh.init()
        schema_sql = "SELECT type, name, tbl_name FROM sqlite_master WHERE type IN ('table', 'index', 'trigger') ORDER BY type, name"
        with old.read() as c, fresh.read() as clean:
            schema = c.execute(schema_sql).fetchall()
            self.assertEqual(schema, clean.execute(schema_sql).fetchall())
            self.assertNotIn("oauth_grant", [row["name"] for row in schema])
            self.assertEqual(tuple(c.execute(account_sql).fetchone()), account)
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_upgrade_preserves_member_and_foreign_keys(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        store = Store("TEST_VDF_MIGRATION_DB", PURCHASE.parent / "master", str(Path(temp) / "master.sqlite3"), "TEST_VDF_MIGRATION_SEED")
        with closing(sqlite3.connect(store.path)) as c:
            c.executescript(FIXTURE.with_name("vdf_master_v1.sql").read_text(encoding="utf-8"))
        for _ in range(2):
            store.init()
            with store.read() as c:
                self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], len(store.migrations))
                self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
                self.assertEqual(tuple(c.execute("SELECT * FROM member").fetchone()),
                                 ("C01", "IC", "park", "PUR", "buyer", "박구매", None, 0))
                self.assertEqual(tuple(c.execute("SELECT * FROM supplier").fetchone()), ("C01", "V01", "한결세라믹", 1, None))
        with store.write() as c:
            c.execute("INSERT INTO member(company_id,plant_code,login,dept_code,role) VALUES ('C01','IC','COMM','PUR','reader')")
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("INSERT INTO member(company_id,plant_code,login,dept_code,role) VALUES ('C01','IC','bad','NONE','reader')")

    def test_duplicate_login_across_plants_stops_before_upgrade(self):
        start()
        from vdf.master.app import check_duplicate_logins
        temp = self.enterContext(tempfile.TemporaryDirectory())
        store = Store("TEST_VDF_MIGRATION_DB", PURCHASE.parent / "master", str(Path(temp) / "master.sqlite3"), "TEST_VDF_MIGRATION_SEED")
        with closing(sqlite3.connect(store.path)) as c, c:
            c.executescript(FIXTURE.with_name("vdf_master_v1.sql").read_text(encoding="utf-8"))
            c.execute("INSERT INTO plant(company_id,code,name,ship_to) VALUES ('C01','PT','평택','평택')")
            c.execute("INSERT INTO department VALUES ('C01','PT','PUR','구매팀')")
            c.execute("INSERT INTO member(company_id,plant_code,login,dept_code,role) VALUES ('C01','PT','park','PUR','buyer')")
        with self.assertRaisesRegex(SystemExit, r"park \(C01/\w+, C01/\w+\).*--reset"):
            check_duplicate_logins(store)
        with closing(sqlite3.connect(store.path)) as c:
            self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 1, "갱신하지 않고 멈춘다")
            c.execute("UPDATE member SET login='park_pt' WHERE plant_code='PT'")
            c.commit()
        check_duplicate_logins(store)
        store.init()


class VdfMigrationTest(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.store = Store("TEST_VDF_MIGRATION_DB", PURCHASE, str(Path(temp) / "purchase.sqlite3"), "TEST_VDF_MIGRATION_SEED")
        with closing(sqlite3.connect(self.store.path)) as c:
            c.executescript(FIXTURE.read_text(encoding="utf-8"))

    def snapshot(self):
        with self.store.read() as c:
            self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], len(self.store.migrations))
            self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
            return list(c.iterdump())

    def test_upgrade_keeps_document_history_and_is_repeatable(self):
        self.store.init()
        first = self.snapshot()
        with self.store.read() as c:
            self.assertIsNone(c.execute("SELECT name FROM sqlite_master WHERE name='quote_handoff'").fetchone())
            orders = c.execute("SELECT p.id, p.state, b.published_at FROM purchase_order p "
                               "JOIN rfq_bidder b ON p.id=b.order_id ORDER BY p.id")
            self.assertEqual([tuple(order) for order in orders],
                             [(7, "sent", "2026-12-08 09:00:00"), (8, "draft", None)])
            self.assertEqual(c.execute("SELECT COUNT(*) FROM vendor_offer").fetchone()[0], 2)
        self.store.init()
        self.assertEqual(self.snapshot(), first)

    def test_legacy_quote_prices_are_per_unit_in_item_and_receipt_views(self):
        start()
        from vdf.common import User
        from vdf.purchase.sap import get_receipt, history, quote_items, scoped_orders

        buyer = User("C01", "IC", "park", "buyer", "PUR")
        self.store.init()
        with self.store.read() as c:
            order = scoped_orders(c, buyer)[0]
            offer = one(c.execute("SELECT * FROM vendor_offer WHERE id=12"))
            item = list(quote_items(c, order, offer))[0]
            self.assertEqual((item["NetPriceQuantity"], item["NetPriceAmount"]), ("1", "800"))
            snapshots = history(c, buyer, {"SupplierQuotation": "8000000007"})
            self.assertEqual([(snap["Revision"], snap["Items"][0]["PriceBasisQuantity"]) for snap in snapshots],
                             [(1, "1"), (2, "1")])
            receipt = get_receipt(c, buyer, "legacy-q1")
            self.assertEqual((receipt["Items"][0]["PriceBasisQuantity"], receipt["Items"][0]["QuotedTotalAmount"]),
                             ("1", "9000"))

    def test_invalid_foreign_key_rolls_back_entire_upgrade(self):
        with closing(sqlite3.connect(self.store.path)) as c:
            with c:
                c.execute("UPDATE integration_document SET quote_id=999 WHERE external_ref='legacy-q1'")
            original = list(c.iterdump())
        with self.assertRaisesRegex(sqlite3.IntegrityError, "002-sap-model.sql"):
            self.store.init()
        with self.store.read() as c:
            self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(list(c.iterdump()), original)
