CREATE TABLE rfq_response_upgrade (
  response_id INTEGER PRIMARY KEY, company_code TEXT NOT NULL, site_code TEXT NOT NULL, rfq_no TEXT NOT NULL, vendor_code TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision > 0), quote_no TEXT CHECK (quote_no <> ''), valid_till TEXT, source_ref TEXT,
  currency TEXT NOT NULL, payment_terms TEXT NOT NULL DEFAULT '', shipping_minor INTEGER NOT NULL DEFAULT 0 CHECK (shipping_minor >= 0),
  tax_included INTEGER NOT NULL DEFAULT 0 CHECK (tax_included IN (0, 1)), meets INTEGER NOT NULL DEFAULT 1 CHECK (meets IN (0, 1)),
  exceptions TEXT NOT NULL DEFAULT '', received_by TEXT NOT NULL, received_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  UNIQUE (company_code, site_code, rfq_no, vendor_code, revision),
  FOREIGN KEY (company_code, site_code, rfq_no, vendor_code) REFERENCES rfq_vendor(company_code, site_code, rfq_no, vendor_code),
  CHECK (meets = 1 OR exceptions <> '')
) STRICT;
INSERT INTO rfq_response_upgrade (response_id,company_code,site_code,rfq_no,vendor_code,revision,quote_no,valid_till,currency,payment_terms,shipping_minor,tax_included,meets,exceptions,received_by,received_at) SELECT response_id,company_code,site_code,rfq_no,vendor_code,revision,quote_no,valid_till,currency,payment_terms,shipping_minor,tax_included,meets,exceptions,received_by,received_at FROM rfq_response;
DROP TABLE rfq_response;
ALTER TABLE rfq_response_upgrade RENAME TO rfq_response;
CREATE TABLE rfq_response_line_upgrade (
  response_id INTEGER NOT NULL, line_no INTEGER NOT NULL, offered_qty_milli INTEGER NOT NULL CHECK (offered_qty_milli > 0),
  unit_price_minor INTEGER CHECK (unit_price_minor >= 0), delivery_on TEXT, lead_days INTEGER CHECK (lead_days>=0), quoted_total_minor INTEGER CHECK (quoted_total_minor>=0), basis_qty_milli INTEGER CHECK (basis_qty_milli>0),
  is_substitute INTEGER NOT NULL DEFAULT 0 CHECK (is_substitute IN (0, 1)), offered_product TEXT NOT NULL DEFAULT '',
  maker TEXT NOT NULL DEFAULT '', model_no TEXT NOT NULL DEFAULT '', moq_milli INTEGER CHECK (moq_milli > 0), note TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (response_id, line_no),
  FOREIGN KEY (response_id) REFERENCES rfq_response(response_id),
  CHECK (is_substitute = 0 OR offered_product <> '')
) STRICT;
INSERT INTO rfq_response_line_upgrade (response_id,line_no,offered_qty_milli,unit_price_minor,delivery_on,is_substitute,offered_product,maker,model_no,moq_milli,note) SELECT response_id,line_no,offered_qty_milli,unit_price_minor,delivery_on,is_substitute,offered_product,maker,model_no,moq_milli,note FROM rfq_response_line;
DROP TABLE rfq_response_line;
ALTER TABLE rfq_response_line_upgrade RENAME TO rfq_response_line;
-- 외부 참조로 조회하는 업체별 견적 접수 결과.
CREATE TABLE integration_document (
  company TEXT NOT NULL, site TEXT NOT NULL, document_type TEXT NOT NULL CHECK (document_type='quote'),
  external_ref TEXT NOT NULL, request_no TEXT NOT NULL, vendor TEXT NOT NULL, content_hash TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('accepted','rejected')), http_status INTEGER NOT NULL,
  quote_id INTEGER REFERENCES rfq_response(response_id), error_json TEXT, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (company,site,document_type,external_ref),
  CHECK ((status='accepted' AND quote_id IS NOT NULL AND error_json IS NULL)
      OR (status='rejected' AND quote_id IS NULL AND error_json IS NOT NULL))
) STRICT;
