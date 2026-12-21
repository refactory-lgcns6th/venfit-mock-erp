"""VDF 메일 회신 수신(#76): 메일 서버가 넘긴 회신을 한 번만 저장하고, 실제로 보낸 메일·구매 문서·RFQ·공급사에 잇고, Ven:Fit 이 외부 API 로 읽는다.

수신은 메일 서버 자리의 내부 API(/internal/inbox)로 넣고, 조회는 Ven:Fit(gateway)과 직원(web)이 같은 권한 규칙으로 한다.
"""
import base64
import os
import sqlite3
import unittest
import uuid
from unittest import mock

from kit.web import HttpError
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
    def park(self, m, p, b=None): return self.web(m, p, b, X_Erp_User="C01/IC/park")
    def ids(self, path): return {x["id"] for x in self.vf_park("GET", path)[1]}

    def receive(self, plant="IC", **body):
        return self.mail("POST", f"/internal/inbox/C01/{plant}", {"sender": "sales@v19.example", "subject": "RE: 견적 요청", **body})

    def test_1_reply_links_rfq_and_supplier(self):
        from vdf.common import doc_no  # 서비스 주소를 읽는 모듈이라 start() 뒤에 가져온다
        doc = self.park("GET", f"/mail/documents/{self.rfq['id']}")[1]
        self.assertRegex(doc["message_id"], r"^<\d+\.C01@mail\.vdf\.example>$", "보낸 메일의 Message-ID")
        order = self.park("GET", f"/purchase/purchase-orders/{doc['order_id']}")[1]
        self.assertNotEqual(doc["order_id"], order["rfq_id"], "SAP RFQ 번호(발송 건)와 구매 서비스 rfq 키가 다른 시드 건")
        mid = new_id()
        st, m = self.receive(message_id=mid, in_reply_to=doc["message_id"], sender_name="씰테크 최지우", body="견적서를 보냅니다.",
                             attachments=[{"filename": "견적서.pdf", "mime_type": "application/pdf", "content_base64": PDF},
                                          {"filename": "사양.xlsx"}])
        self.assertEqual(st, 201, m)
        self.assertEqual((m["link_state"], m["reply_to"], m["reply_to_template"], m["request_for_quotation"], m["order_id"], m["supplier"], m["in_reply_to"], m["message_id"]),
                         ("linked", doc["id"], "RFQ", str(doc["order_id"]), doc["order_id"], order["supplier"], doc["message_id"], mid))
        self.assertEqual([(a["filename"], a["mime_type"], a["bytes"], a["content_base64"]) for a in m["attachments"]],
                         [("견적서.pdf", "application/pdf", 3, PDF), ("사양.xlsx", "application/octet-stream", None, None)], "원문 참조: 첨부 메타데이터와 내용")
        self.assertEqual(self.park("GET", f"/mail/documents/{doc['id']}")[1]["replies"], doc["replies"] + 1, "보낸 메일의 회신 수")

        # In-Reply-To 가 모르는 메일이어도 References 에 보낸 메일이 있으면 잇는다. References 원문과 메일함 도착 시각(UTC)을 보존한다
        refs = f"  {doc['message_id']}\r\n <unknown@supplier.example> "
        st, ref = self.receive(message_id=new_id(), in_reply_to="<unknown@supplier.example>", references=refs, received_at="2026-12-20T09:30:00+09:00")
        self.assertEqual((st, ref["link_state"], ref["reply_to"], ref["references"], ref["received_at"]),
                         (201, "linked", doc["id"], refs, "2026-12-20 00:30:00"), "References 는 받은 그대로")
        st, spaced = self.receive(message_id=new_id(), received_at="2026-12-20 09:30:00+09:00")
        self.assertEqual((st, spaced["received_at"]), (201, "2026-12-20 00:30:00"), "날짜와 시각 사이 공백도 받는다")
        self.assertIsNotNone(m["received_at"], "도착 시각이 없으면 받은 시각")

        # Ven:Fit 외부 조회: SAP RFQ 번호(10자리)로 거르고(구매 서비스 rfq 키로는 안 걸린다), 상세에는 첨부 내용까지
        rfq = doc_no("RFQ", doc["order_id"])
        st, listed = self.vf_park("GET", f"/mail/inbox?request_for_quotation={rfq}")
        self.assertEqual(st, 200, listed)
        self.assertTrue({m["id"], ref["id"]} <= {x["id"] for x in listed})
        self.assertTrue(all(x["request_for_quotation"] == rfq for x in listed))
        self.assertNotIn(m["id"], self.ids(f"/mail/inbox?request_for_quotation={doc_no('RFQ', order['rfq_id'])}"))
        self.assertEqual(self.ids(f"/mail/inbox?request_for_quotation={doc['order_id']:010d}"), set(), "범위 밖 번호는 없음")
        self.assertEqual(self.ids(f"/mail/inbox?request_for_quotation={rfq}&link_state=linked"), {x["id"] for x in listed})
        self.assertEqual(self.ids(f"/mail/inbox?request_for_quotation={rfq}&link_state=unlinked"), set())
        self.assertEqual(self.vf_park("GET", "/mail/inbox?request_for_quotation=1")[0], 400, "SAP RFQ 번호는 10자리")
        self.assertEqual(self.vf_park("GET", f"/mail/inbox?order_id={doc['order_id']}")[0], 400, "외부는 발송 건 번호로 거르지 않는다")
        st, got = self.vf_park("GET", f"/mail/inbox/{m['id']}")
        self.assertEqual(st, 200, got)
        self.assertLessEqual({"id", "request_for_quotation", "in_reply_to", "references", "message_id", "sender", "subject", "body", "received_at", "attachments",
                              "link_state", "reply_to_template", "supplier"}, set(got))
        self.assertEqual(got["attachments"][0]["content_base64"], PDF)
        self.assertNotIn("content_base64", next(x for x in listed if x["id"] == m["id"])["attachments"][0], "목록에는 첨부 내용을 싣지 않는다")
        self.assertIsNone(self.park("GET", f"/mail/inbox/{m['id']}")[1]["read_at"], "조회는 읽음 상태를 바꾸지 않는다")

    def test_2_same_message_id_saved_once(self):
        mid = new_id()
        st, first = self.receive(message_id=mid, in_reply_to=self.rfq["message_id"], body="첫 수신")
        self.assertEqual(st, 201, first)
        st, again = self.receive(message_id=mid, in_reply_to=self.rfq["message_id"], body="첫 수신")
        self.assertEqual((st, again["id"]), (200, first["id"]), "같은 메일 재수신은 처음 저장한 것")
        st, changed = self.receive(message_id=mid, body="다른 본문", sender="other@supplier.example")
        self.assertEqual((st, changed["id"], changed["body"], changed["link_state"]), (200, first["id"], "첫 수신", "linked"), "처음 결과를 바꾸지 않는다")
        st, other = self.receive(plant="PT", message_id=mid, body="첫 수신")
        self.assertEqual((st, list(other)), (409, ["error"]), "다른 메일함으로 온 같은 Message-ID 는 원문 없이 충돌")
        inbox = self.vf_park("GET", "/mail/inbox")[1]
        self.assertEqual([x["id"] for x in inbox if x["message_id"] == mid], [first["id"]], "한 건만 저장")
        self.assertNotIn(mid, [x["message_id"] for x in self.vf("C01/PT/lee", "GET", "/mail/inbox")[1]])

    def test_3_unlinked_and_po_reply(self):
        from vdf.common import doc_no
        st, m = self.receive(message_id=new_id(), subject="신제품 소개")
        self.assertEqual(st, 201, m)
        self.assertEqual((m["link_state"], m["reply_to"], m["order_id"], m["request_for_quotation"], m["supplier"], m["attachments"]),
                         ("unlinked", None, None, None, None, []))
        pt_doc = self.web("GET", "/mail/documents", X_Erp_User="C01/PT/lee")[1][0]
        st, cross = self.receive(message_id=new_id(), in_reply_to=pt_doc["message_id"])
        self.assertEqual((st, cross["link_state"]), (201, "unlinked"), "다른 사업장이 보낸 메일에는 잇지 않는다")

        # 발송이 수락되지 않은 메일(초안·발송 실패)을 가리키면 근거가 없어 미연결
        order = self.park("GET", "/purchase/purchase-orders?state=draft,sent")[1][0]
        st, draft = self.park("POST", "/mail/documents", {"order_id": order["order_id"]})
        self.assertEqual(st, 201, draft)
        st, to_draft = self.receive(message_id=new_id(), in_reply_to=draft["message_id"])
        self.assertEqual((st, to_draft["link_state"], to_draft["reply_to"], to_draft["order_id"], to_draft["supplier"]), (201, "unlinked", None, None, None), "초안에 회신")
        self.assertEqual(self.park("POST", f"/mail/documents/{draft['id']}/approve", {"approval_key": uuid.uuid4().hex, "revision": draft["revision"]})[0], 200)
        self.assertEqual(self.park("POST", f"/mail/documents/{draft['id']}/dispatch", {"outcome": "failed"})[0], 200)
        st, to_failed = self.receive(message_id=new_id(), in_reply_to=draft["message_id"])
        self.assertEqual((st, to_failed["link_state"]), (201, "unlinked"), "발송 실패한 메일에 회신")

        # 구매 서비스가 발송 건을 확인해 주지 못하면 linked 로 두지 않는다(재시도 없음)
        from vdf.mail import app as mail_app
        with mock.patch.object(mail_app, "call", side_effect=HttpError(503, "구매 서비스 연결 실패")):
            st, down = self.receive(message_id=new_id(), in_reply_to=self.rfq["message_id"])
        self.assertEqual((st, down["link_state"], down["reply_to"], down["supplier"], down["request_for_quotation"]), (201, "unlinked", None, None, None), down)

        st, po = self.receive(message_id=new_id(), in_reply_to=self.po["message_id"], subject="RE: 발주서")
        self.assertEqual((st, po["link_state"], po["reply_to_template"], po["order_id"], po["request_for_quotation"]),
                         (201, "linked", "PO", self.po["order_id"], None), "발주서 회신은 견적요청 번호가 없다")
        inbox = {x["id"]: x for x in self.vf_park("GET", "/mail/inbox")[1]}
        self.assertEqual((inbox[m["id"]]["link_state"], inbox[po["id"]]["reply_to_template"]), ("unlinked", "PO"), "Ven:Fit도 같은 권한 범위를 본다")
        self.assertNotIn(po["id"], self.ids(f"/mail/inbox?request_for_quotation={doc_no('RFQ', self.po['order_id'])}"), "같은 발송 건이라도 발주서 회신은 빠진다")

        # link_state 필터
        unlinked, linked = self.ids("/mail/inbox?link_state=unlinked"), self.ids("/mail/inbox?link_state=linked")
        self.assertLessEqual({m["id"], cross["id"], to_draft["id"], to_failed["id"], down["id"]}, unlinked)
        self.assertIn(po["id"], linked)
        self.assertEqual((unlinked & linked, unlinked | linked), (set(), set(inbox)))
        self.assertEqual(self.vf_park("GET", "/mail/inbox?link_state=maybe")[0], 400)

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

        # 이관 등으로 다른 사업장 보낸 메일을 가리키는 행이 있어도 그 메일 정보는 섞지 않고 미연결로 본다
        pt_doc = self.web("GET", "/mail/documents", X_Erp_User="C01/PT/lee")[1][0]
        with sqlite3.connect(os.environ["VDF_MAIL_DB"]) as db:
            odd = db.execute("INSERT INTO mail_inbound(company_id,plant_code,reply_to,res_id,supplier,sender,sender_name,subject,body,received_at) "
                             "VALUES ('C01','IC',?,?,'V12','a@b.example','a','RE: x','',CURRENT_TIMESTAMP)", (pt_doc["id"], pt_doc["order_id"])).lastrowid
        db.close()
        got = self.park("GET", f"/mail/inbox/{odd}")[1]
        self.assertEqual((got["link_state"], got["reply_to"], got["reply_to_subject"], got["reply_to_template"], got["order_id"], got["supplier"]),
                         ("unlinked", None, None, None, None, None), got)
        ext = self.vf_park("GET", f"/mail/inbox/{odd}")[1]
        self.assertEqual((ext["link_state"], ext["supplier"], ext["request_for_quotation"]), ("unlinked", None, None), "외부 조회도 같은 범위")
        listed = next(x for x in self.park("GET", "/mail/inbox")[1] if x["id"] == odd)
        self.assertEqual((listed["order_id"], listed["supplier"]), (None, None), "목록도 같은 범위")
        self.assertIn(odd, self.ids("/mail/inbox?link_state=unlinked"))
        self.assertNotIn(odd, {x["id"] for x in self.park("GET", f"/mail/inbox?order_id={pt_doc['order_id']}")[1]}, "order_id 필터도 같은 범위")

    def test_5_bad_input_is_400(self):
        doc = self.rfq
        self.assertEqual(self.park("POST", "/mail/documents", {"order_id": "1 2"})[0], 400, "V9")
        self.assertEqual(self.park("POST", "/mail/documents", {"order_id": doc["order_id"], "recipient": ["a@x.example", "b@x.example"]})[0], 400, "V11")
        self.assertEqual(self.park("PUT", f"/mail/documents/{doc['id']}", {"recipient": ["a@x.example"]})[0], 400)
        self.assertEqual(self.vf_park("POST", f"/mail/documents/{doc['id']}/approve", {"approval_key": ["k"], "revision": 1})[0], 400)
        for body in ({"message_id": None}, {"message_id": "no-brackets"}, {"message_id": new_id(), "sender": ["a@b"]},
                     {"message_id": new_id(), "attachments": ["x"]}, {"message_id": new_id(), "attachments": [{"filename": "a.pdf", "content_base64": "!!"}]},
                     {"message_id": new_id(), "attachments": [{"mime_type": "application/pdf"}]},
                     {"message_id": new_id(), "received_at": "어제"}, {"message_id": new_id(), "received_at": "2026-12-20T09:30:00"},
                     {"message_id": new_id(), "received_at": ["2026-12-20T00:30:00Z"]}, {"message_id": new_id(), "received_at": ""},
                     {"message_id": new_id(), "received_at": False}, {"message_id": new_id(), "received_at": 0},
                     {"message_id": new_id(), "received_at": "2026-12-20X09:30:00+09:00"}):
            self.assertEqual(self.receive(**body)[0], 400, body)

    def test_6_attachment_limits(self):
        mid = new_id()
        self.assertEqual(self.receive(message_id=mid, attachments=[{"filename": f"{n}.txt"} for n in range(11)])[0], 413, "첨부 11개")
        big = base64.b64encode(bytes(4 * 1024 * 1024)).decode()
        self.assertEqual(self.receive(message_id=mid, attachments=[{"filename": f"{n}.bin", "content_base64": big} for n in range(5)])[0], 413, "첨부 합계 20MiB")
        st, m = self.receive(message_id=mid, attachments=[{"filename": f"{n}.bin", "content_base64": big} for n in range(4)])
        self.assertEqual((st, len(m["attachments"])), (201, 4), "16MiB 까지는 받는다. 거절한 요청은 저장하지 않았다")


if __name__ == "__main__":
    unittest.main()
