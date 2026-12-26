CREATE TABLE vendor_offer_upgrade (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, order_id INTEGER NOT NULL, revision INTEGER NOT NULL CHECK(revision>0), external_number TEXT, valid_till TEXT, source_ref TEXT, attachment_id TEXT, currency TEXT NOT NULL DEFAULT 'KRW' CHECK(length(currency)=3), payment_terms TEXT NOT NULL DEFAULT '', shipping_minor INTEGER NOT NULL DEFAULT 0 CHECK(shipping_minor>=0), tax_included INTEGER NOT NULL DEFAULT 0 CHECK(tax_included IN (0,1)), meets INTEGER NOT NULL DEFAULT 1 CHECK(meets IN (0,1)), exceptions TEXT NOT NULL DEFAULT '', received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(company_id,id), UNIQUE(company_id,id,order_id), UNIQUE(company_id,order_id,revision), FOREIGN KEY(company_id,order_id) REFERENCES purchase_order(company_id,id), CHECK(meets=1 OR exceptions<>'')) STRICT;
INSERT INTO vendor_offer_upgrade (id,company_id,order_id,revision,external_number,valid_till,attachment_id,currency,payment_terms,shipping_minor,tax_included,meets,exceptions,received_at) SELECT id,company_id,order_id,revision,external_number,valid_till,attachment_id,currency,payment_terms,shipping_minor,tax_included,meets,exceptions,received_at FROM vendor_offer;
DROP TABLE vendor_offer;
ALTER TABLE vendor_offer_upgrade RENAME TO vendor_offer;
CREATE TABLE vendor_offer_line_upgrade (company_id TEXT NOT NULL, offer_id INTEGER NOT NULL, order_id INTEGER NOT NULL, order_line INTEGER NOT NULL, offered_milli INTEGER NOT NULL CHECK(offered_milli BETWEEN 1 AND 1000000000), unit_minor INTEGER CHECK(unit_minor BETWEEN 0 AND 1000000000), tax_bp INTEGER CHECK(tax_bp BETWEEN 0 AND 10000), delivery_on TEXT, lead_days INTEGER CHECK (lead_days>=0), quoted_total_minor INTEGER CHECK (quoted_total_minor>=0), basis_qty_milli INTEGER CHECK (basis_qty_milli>0), is_substitute INTEGER NOT NULL DEFAULT 0 CHECK(is_substitute IN (0,1)), offered_product TEXT NOT NULL DEFAULT '', maker TEXT NOT NULL DEFAULT '', model_no TEXT NOT NULL DEFAULT '', moq_milli INTEGER CHECK(moq_milli>0), note TEXT NOT NULL DEFAULT '', PRIMARY KEY(company_id,offer_id,order_line), FOREIGN KEY(company_id,offer_id,order_id) REFERENCES vendor_offer(company_id,id,order_id), FOREIGN KEY(company_id,order_id,order_line) REFERENCES purchase_order_line(company_id,order_id,line_no), CHECK(is_substitute=0 OR offered_product<>'')) STRICT;
INSERT INTO vendor_offer_line_upgrade (company_id,offer_id,order_id,order_line,offered_milli,unit_minor,tax_bp,delivery_on,is_substitute,offered_product,maker,model_no,moq_milli,note) SELECT company_id,offer_id,order_id,order_line,offered_milli,unit_minor,tax_bp,delivery_on,is_substitute,offered_product,maker,model_no,moq_milli,note FROM vendor_offer_line;
DROP TABLE vendor_offer_line;
ALTER TABLE vendor_offer_line_upgrade RENAME TO vendor_offer_line;
-- 외부 참조로 조회하는 업체별 견적 접수 결과.
CREATE TABLE integration_document (
  company TEXT NOT NULL, site TEXT NOT NULL, document_type TEXT NOT NULL CHECK (document_type='quote'),
  external_ref TEXT NOT NULL, request_no TEXT NOT NULL, vendor TEXT NOT NULL, content_hash TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('accepted','rejected')), http_status INTEGER NOT NULL,
  quote_id INTEGER REFERENCES vendor_offer(id), error_json TEXT, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (company,site,document_type,external_ref),
  CHECK ((status='accepted' AND quote_id IS NOT NULL AND error_json IS NULL)
      OR (status='rejected' AND quote_id IS NULL AND error_json IS NOT NULL))
) STRICT;
