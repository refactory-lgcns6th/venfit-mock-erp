-- 공급사 회신 수신(#76): Message-ID 로 중복을 막고, 받은 헤더(In-Reply-To·References)·연결한 RFQ·공급사·첨부를 보관한다. 예전 받은 메일은 그대로 두고 새 열은 비워 둔다.
ALTER TABLE mail_inbound ADD COLUMN message_id TEXT;
ALTER TABLE mail_inbound ADD COLUMN in_reply_to TEXT;
ALTER TABLE mail_inbound ADD COLUMN references_header TEXT;
ALTER TABLE mail_inbound ADD COLUMN supplier TEXT;
ALTER TABLE mail_inbound ADD COLUMN rfq_id INTEGER;
CREATE UNIQUE INDEX mail_inbound_message ON mail_inbound(company_id, message_id);
CREATE TABLE inbound_attachment (inbound_id INTEGER NOT NULL REFERENCES mail_inbound(id), idx INTEGER NOT NULL CHECK(idx>0), filename TEXT NOT NULL CHECK(filename<>''), mime_type TEXT NOT NULL, content BLOB, PRIMARY KEY(inbound_id,idx)) STRICT;
