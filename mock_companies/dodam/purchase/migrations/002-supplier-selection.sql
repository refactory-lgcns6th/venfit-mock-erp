-- 2026-12-20: 추천 견적 접수함 폐지(쌓인 접수는 승인된 선정이 아니라서 옮기지 않는다), 단가확정 추가,
-- 접수 결과에 단가확정 문서, 발주 행에 불러온 단가확정 참조.
DROP TABLE quote_inbox_line;
DROP TABLE quote_inbox;
CREATE TABLE supplier_selection (
  selection_id INTEGER PRIMARY KEY, company_code TEXT NOT NULL, site_code TEXT NOT NULL, selection_no TEXT NOT NULL,
  request_no TEXT NOT NULL, request_line INTEGER NOT NULL, vendor_code TEXT NOT NULL, response_id INTEGER NOT NULL, response_line INTEGER NOT NULL,
  reason TEXT NOT NULL CHECK (trim(reason) <> ''), selected_by TEXT NOT NULL, selected_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  replaces INTEGER REFERENCES supplier_selection(selection_id), superseded_at TEXT,
  UNIQUE (company_code, site_code, selection_no, request_line),
  FOREIGN KEY (company_code, site_code, request_no, request_line) REFERENCES approval_request_line(company_code, site_code, request_no, line_no),
  FOREIGN KEY (response_id, response_line) REFERENCES rfq_response_line(response_id, line_no)
) STRICT;
CREATE UNIQUE INDEX supplier_selection_current ON supplier_selection(company_code, site_code, request_no, request_line) WHERE superseded_at IS NULL;
CREATE TABLE integration_document_upgrade (
  company TEXT NOT NULL, site TEXT NOT NULL, document_type TEXT NOT NULL CHECK (document_type IN ('quote','selection')),
  external_ref TEXT NOT NULL, request_no TEXT NOT NULL, vendor TEXT NOT NULL, content_hash TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('accepted','rejected')), http_status INTEGER NOT NULL,
  quote_id INTEGER REFERENCES rfq_response(response_id), selection_no TEXT, error_json TEXT, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (company,site,document_type,external_ref),
  CHECK ((status='accepted' AND error_json IS NULL AND (quote_id IS NOT NULL) = (document_type='quote') AND (selection_no IS NOT NULL) = (document_type='selection'))
      OR (status='rejected' AND quote_id IS NULL AND selection_no IS NULL AND error_json IS NOT NULL))
) STRICT;
INSERT INTO integration_document_upgrade (company,site,document_type,external_ref,request_no,vendor,content_hash,status,http_status,quote_id,error_json,processed_at)
  SELECT company,site,document_type,external_ref,request_no,vendor,content_hash,status,http_status,quote_id,error_json,processed_at FROM integration_document;
DROP TABLE integration_document;
ALTER TABLE integration_document_upgrade RENAME TO integration_document;
ALTER TABLE purchase_order_line ADD COLUMN selection_id INTEGER REFERENCES supplier_selection(selection_id) CHECK (selection_id IS NULL OR price_basis = 'quote');
