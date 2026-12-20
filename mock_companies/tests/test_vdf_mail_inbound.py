"""VDF 메일 회신 수신(#76): 메일 서버가 넘긴 회신을 한 번만 저장하고, 보낸 메일·구매 문서·공급사에 잇고, Ven:Fit 이 외부 API 로 읽는다.

수신은 메일 서버 자리의 내부 API(/internal/inbox)로 넣고, 조회는 Ven:Fit(gateway)과 직원(web)이 같은 권한 규칙으로 한다.
"""
import base64
import os
import unittest
import uuid

from tests.support import Client, start


PDF = base64.b64encode(b"PDF").decode()


def new_id(domain="supplier.example"):
    return f"<{uuid.uuid4().hex}@{domain}>"


class VdfMailInboundTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = start()
        cls.raw = Client(env["vdf"], {"X-Api-Key": "vdf-demo-key"})
        cls.web = Client(env["vdf_web"], {})
        cls.mail = Client(os.environ["VDF_MAIL_URL"], {})  # 메일 서버 자리: 서비스 내부 주소로 직접 넣는다
        docs = cls.web("GET", "/mail/documents", X_Erp_User="C01/IC/park")[1]
        cls.rfq = next(d for d in docs if d["template"] == "RFQ")
        cls.po = next(d for d in docs if d["template"] == "PO")

    def vf(self, who, m, p, b=None): return self.raw(m, p, b, X_Erp_User=who)
    def vf_park(self, *a): return self.vf("C01/IC/park", *a)

    def receive(self, plant="IC", **body):
        return self.mail("POST", f"/internal/inbox/C01/{plant}", {"sender": "sales@v19.example", "subject": "RE: 견적 요청", **body})

    def test_1_reply_links_rfq_and_supplier(self):
        doc = self.vf_park("GET", f"/mail/documents/{self.rfq['id']}")[1]
        self.assertRegex(doc["message_id"], r"^<\d+\.C01@mail\.vdf\.example>$", "보낸 메일의 Message-ID")
        supplier = self.web("GET", f"/purchase/purchase-orders/{doc['order_id']}", X_Erp_User="C01/IC/park")[1]["supplier"]
        mid = new_id()
        st, m = self.receive(message_id=mid, in_reply_to=doc["message_id"], sender_name="씰테크 최지우", body="견적서를 보냅니다.",
                             attachments=[{"filename": "견적서.pdf", "mime_type": "application/pdf", "content_base64": PDF},
                                          {"filename": "사양.xlsx"}])
        self.assertEqual(st, 201, m)
        self.assertEqual((m["link_state"], m["reply_to"], m["reply_to_template"], m["request_for_quotation"], m["supplier"], m["in_reply_to"], m["message_id"]),
                         ("linked", doc["id"], "RFQ", str(doc["order_id"]), supplier, doc["message_id"], mid))
        self.assertEqual([(a["filename"], a["mime_type"], a["bytes"], a["content_base64"]) for a in m["attachments"]],
                         [("견적서.pdf", "application/pdf", 3, PDF), ("사양.xlsx", "application/octet-stream", None, None)], "원문 참조: 첨부 메타데이터와 내용")
        self.assertEqual(self.vf_park("GET", f"/mail/documents/{doc['id']}")[1]["replies"], doc["replies"] + 1, "보낸 메일의 회신 수")

        # In-Reply-To 가 모르는 메일이어도 References 에 보낸 메일이 있으면 잇는다
        st, ref = self.receive(message_id=new_id(), in_reply_to="<unknown@supplier.example>", references=f"{doc['message_id']} <unknown@supplier.example>")
        self.assertEqual((st, ref["link_state"], ref["reply_to"]), (201, "linked", doc["id"]), ref)

        # Ven:Fit 외부 조회: 견적요청 문서로 거르고, 상세에는 첨부 내용까지
        st, listed = self.vf_park("GET", f"/mail/inbox?request_for_quotation={doc['order_id']}")
        self.assertEqual(st, 200, listed)
        self.assertTrue({m["id"], ref["id"]} <= {x["id"] for x in listed})
        self.assertTrue(all(x["request_for_quotation"] == str(doc["order_id"]) for x in listed))
        st, got = self.vf_park("GET", f"/mail/inbox/{m['id']}")
        self.assertEqual(st, 200, got)
        self.assertLessEqual({"id", "request_for_quotation", "in_reply_to", "message_id", "sender", "subject", "body", "received_at", "attachments",
                              "link_state", "reply_to_template", "supplier"}, set(got))
        self.assertEqual(got["attachments"][0]["content_base64"], PDF)
        self.assertNotIn("content_base64", next(x for x in listed if x["id"] == m["id"])["attachments"][0], "목록에는 첨부 내용을 싣지 않는다")
        self.assertIsNone(got["read_at"], "조회는 읽음 상태를 바꾸지 않는다")

    def test_2_same_message_id_saved_once(self):
        mid = new_id()
        st, first = self.receive(message_id=mid, in_reply_to=self.rfq["message_id"], body="첫 수신")
        self.assertEqual(st, 201, first)
        st, again = self.receive(message_id=mid, in_reply_to=self.rfq["message_id"], body="첫 수신")
        self.assertEqual((st, again["id"]), (200, first["id"]), "같은 메일 재수신은 처음 저장한 것")
        st, changed = self.receive(message_id=mid, body="다른 본문", sender="other@supplier.example")
        self.assertEqual((st, changed["id"], changed["body"], changed["link_state"]), (200, first["id"], "첫 수신", "linked"), "처음 결과를 바꾸지 않는다")
        inbox = self.vf_park("GET", "/mail/inbox")[1]
        self.assertEqual([x["id"] for x in inbox if x["message_id"] == mid], [first["id"]], "한 건만 저장")

    def test_3_unlinked_and_po_reply(self):
        st, m = self.receive(message_id=new_id(), subject="신제품 소개")
        self.assertEqual(st, 201, m)
        self.assertEqual((m["link_state"], m["reply_to"], m["order_id"], m["request_for_quotation"], m["supplier"], m["attachments"]),
                         ("unlinked", None, None, None, None, []))
        pt_doc = self.web("GET", "/mail/documents", X_Erp_User="C01/PT/lee")[1][0]
        st, cross = self.receive(message_id=new_id(), in_reply_to=pt_doc["message_id"])
        self.assertEqual((st, cross["link_state"]), (201, "unlinked"), "다른 사업장이 보낸 메일에는 잇지 않는다")
        st, po = self.receive(message_id=new_id(), in_reply_to=self.po["message_id"], subject="RE: 발주서")
        self.assertEqual((st, po["link_state"], po["reply_to_template"], po["order_id"], po["request_for_quotation"]),
                         (201, "linked", "PO", self.po["order_id"], None), "발주서 회신은 견적요청 번호가 없다")
        inbox = {x["id"]: x for x in self.vf_park("GET", "/mail/inbox")[1]}
        self.assertEqual((inbox[m["id"]]["link_state"], inbox[po["id"]]["reply_to_template"]), ("unlinked", "PO"), "Ven:Fit도 같은 권한 범위를 본다")
        rfq_only = self.vf_park("GET", f"/mail/inbox?request_for_quotation={self.po['order_id']}")[1]
        self.assertNotIn(po["id"], [x["id"] for x in rfq_only])

    def test_4_scope(self):
        st, m = self.receive(message_id=new_id(), in_reply_to=self.rfq["message_id"])
        self.assertEqual(st, 201, m)
        self.assertEqual(self.vf("C01/PT/lee", "GET", f"/mail/inbox/{m['id']}")[0], 404, "다른 사업장 메일은 없는 것처럼")
        self.assertNotIn(m["id"], [x["id"] for x in self.vf("C01/PT/lee", "GET", "/mail/inbox")[1]])
        self.assertEqual(self.vf("C01/IC/kim", "GET", "/mail/inbox")[0], 403, "구매 담당자만")
        self.assertEqual(self.vf("C01/IC/kim", "GET", f"/mail/inbox/{m['id']}")[0], 403)
        self.assertEqual(self.web("GET", f"/mail/inbox/{m['id']}", X_Erp_User="C01/IC/kim")[0], 403, "직원 화면도 같은 규칙")
        self.assertEqual(self.vf_park("POST", "/mail/internal/inbox/C01/IC", {"message_id": new_id(), "sender": "a@b", "subject": "x"})[0], 404, "수신은 내부 경로")
        self.assertEqual(self.vf_park("POST", f"/mail/inbox/{m['id']}/read", {})[0], 404, "Ven:Fit 은 읽음 표시를 못 한다")
        self.assertEqual(self.receive(plant="ZZ", message_id=new_id())[0], 404, "없는 메일함")

    def test_5_bad_input_is_400(self):
        doc = self.rfq
        self.assertEqual(self.vf_park("POST", "/mail/documents", {"order_id": "1 2"})[0], 400, "V9")
        self.assertEqual(self.vf_park("POST", "/mail/documents", {"order_id": doc["order_id"], "recipient": ["a@x.example", "b@x.example"]})[0], 400, "V11")
        self.assertEqual(self.web("PUT", f"/mail/documents/{doc['id']}", {"recipient": ["a@x.example"]}, X_Erp_User="C01/IC/park")[0], 400)
        self.assertEqual(self.vf_park("POST", f"/mail/documents/{doc['id']}/approve", {"approval_key": ["k"], "revision": 1})[0], 400)
        for body in ({"message_id": None}, {"message_id": "no-brackets"}, {"message_id": new_id(), "sender": ["a@b"]},
                     {"message_id": new_id(), "attachments": ["x"]}, {"message_id": new_id(), "attachments": [{"filename": "a.pdf", "content_base64": "!!"}]},
                     {"message_id": new_id(), "attachments": [{"mime_type": "application/pdf"}]}):
            self.assertEqual(self.receive(**body)[0], 400, body)


if __name__ == "__main__":
    unittest.main()
