-- VDF디스플레이(가상) 메일 서비스. 신규 B 모델의 메일 초안·발송 큐·시도 이력과 공급사 회신(받은 메일).
-- res_id(구매 문서)와 author(사용자)는 다른 서비스 소유라 FK 대신 API로 확인한다.
CREATE TABLE mail_template (company_id TEXT NOT NULL, id TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(company_id,id)) STRICT;
CREATE TABLE attachment (company_id TEXT NOT NULL, id TEXT NOT NULL, filename TEXT NOT NULL, mime_type TEXT NOT NULL, content BLOB NOT NULL, PRIMARY KEY(company_id,id)) STRICT;
CREATE TABLE mail_document (company_id TEXT NOT NULL, id INTEGER PRIMARY KEY, res_id INTEGER NOT NULL, author TEXT NOT NULL, plant_code TEXT NOT NULL, template TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL, attachment_id TEXT, recipient TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0), state TEXT NOT NULL DEFAULT 'draft' CHECK(state IN ('draft','queued','closed')), UNIQUE(company_id,id), FOREIGN KEY(company_id,template) REFERENCES mail_template(company_id,id), FOREIGN KEY(company_id,attachment_id) REFERENCES attachment(company_id,id)) STRICT;
CREATE TABLE mail_delivery (company_id TEXT NOT NULL, message_id INTEGER NOT NULL, recipient TEXT NOT NULL, approval_key TEXT NOT NULL, revision INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('queued','failed','accepted')), PRIMARY KEY(company_id,message_id,recipient), UNIQUE(company_id,approval_key,recipient), FOREIGN KEY(company_id,message_id) REFERENCES mail_document(company_id,id)) STRICT;
CREATE TABLE mail_attempt (company_id TEXT NOT NULL, message_id INTEGER NOT NULL, recipient TEXT NOT NULL, attempt INTEGER NOT NULL CHECK(attempt>0), outcome TEXT NOT NULL CHECK(outcome IN ('failed','accepted')), happened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(company_id,message_id,recipient,attempt), FOREIGN KEY(company_id,message_id,recipient) REFERENCES mail_delivery(company_id,message_id,recipient)) STRICT;
-- 받은 메일: 사업장 메일함에 들어온 공급사 회신. message_id = 그 메일의 RFC Message-ID(회사 안에서 한 번만 저장), in_reply_to·references_header = 받은 헤더 원문.
-- reply_to = In-Reply-To·References 로 찾은 우리가 보낸 메일(같은 회사·사업장, 발송 수락된 것만. 못 찾으면 NULL = 미연결), res_id = 그 구매 문서(발송 건 = SAP RFQ 번호),
-- supplier = 그 문서의 공급사. received_at = 메일함 도착 시각(UTC), read_at 이 비면 안 읽음.
-- attachment_name 은 예전 시연 데이터의 첨부 이름이다. 시연 데이터에는 message_id·헤더·supplier 가 없다. 새로 받은 첨부는 inbound_attachment 에 둔다.
CREATE TABLE mail_inbound (company_id TEXT NOT NULL, id INTEGER PRIMARY KEY, plant_code TEXT NOT NULL, reply_to INTEGER REFERENCES mail_document(id), res_id INTEGER, sender TEXT NOT NULL, sender_name TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL, attachment_name TEXT, received_at TEXT NOT NULL, read_at TEXT, message_id TEXT, in_reply_to TEXT, references_header TEXT, supplier TEXT) STRICT;
CREATE UNIQUE INDEX mail_inbound_message ON mail_inbound(company_id, message_id);
-- 받은 메일의 첨부. content 가 비면 메일 서버가 이름·형식만 넘긴 것이다.
CREATE TABLE inbound_attachment (inbound_id INTEGER NOT NULL REFERENCES mail_inbound(id), idx INTEGER NOT NULL CHECK(idx>0), filename TEXT NOT NULL CHECK(filename<>''), mime_type TEXT NOT NULL, content BLOB, PRIMARY KEY(inbound_id,idx)) STRICT;
-- 이벤트 아웃박스: 상태 변경과 같은 트랜잭션에 쓰고, 릴레이가 회사 Kafka 로 보낸다 (kit/events.py).
CREATE TABLE outbox_event (seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, topic TEXT NOT NULL, key TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, published_at TEXT) STRICT;
-- 처리한 이벤트: 같은 이벤트가 다시 와도 한 번만 반영한다 (kit/events.py).
CREATE TABLE processed_event (id TEXT PRIMARY KEY, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP) STRICT;
CREATE TABLE outbound_document (
  document_id INTEGER PRIMARY KEY REFERENCES mail_document(id),
  company_id TEXT NOT NULL, plant_code TEXT NOT NULL,
  external_ref TEXT NOT NULL, content_hash TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('RFQ','REMINDER','INQUIRY','NEGOTIATION')),
  rfq_input TEXT, request_for_quotation TEXT,
  status TEXT NOT NULL DEFAULT 'not_sent' CHECK(status IN ('not_sent','pending','accepted','failed','unknown')),
  attempt_count INTEGER NOT NULL DEFAULT 0,
  last_error TEXT,
  UNIQUE(company_id, plant_code, external_ref)
) STRICT;
CREATE TABLE outbound_attachment (
  document_id INTEGER NOT NULL REFERENCES outbound_document(document_id),
  seq INTEGER NOT NULL, filename TEXT NOT NULL, mime_type TEXT NOT NULL, content BLOB NOT NULL,
  PRIMARY KEY(document_id, seq)
) STRICT;
