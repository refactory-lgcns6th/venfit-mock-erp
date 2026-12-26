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
