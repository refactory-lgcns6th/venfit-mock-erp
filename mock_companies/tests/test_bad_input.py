"""형식이 틀린 입력은 500이 아니라 4xx로 끝나야 한다(어댑터가 5xx를 일시 장애로 보고 재시도하므로)."""
import unittest

from tests.support import Client, start


class BadInputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.vdf = Client(env["vdf"].removesuffix("/api"), {"X-Api-Key": "vdf-demo-key", "X-Erp-User": "C01/IC/kim"})
        cls.dodam = Client(env["dodam"], {"Authorization": "Bearer dodam-demo-token", "X-Emp-No": "E2001"})

    def test_space_in_path_is_not_500(self):
        self.assertEqual(self.vdf("GET", "/sap/opu/odata/sap/API_PURCHASEREQ_PROCESS_SRV/A_PurchaseRequisitionHeader('PR%201042')")[0], 404)
        self.assertLess(self.dodam("GET", "/master/sites/I%20C/items")[0], 500)

    def test_huge_number_is_400(self):
        self.assertEqual(self.vdf("GET", "/sap/opu/odata/sap/API_PURCHASEREQ_PROCESS_SRV/A_PurchaseRequisitionHeader('" + "9" * 25 + "')")[0], 400)
