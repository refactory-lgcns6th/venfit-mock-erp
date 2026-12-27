DROP TABLE quote_handoff_offer;
DROP TABLE quote_handoff;

ALTER TABLE purchase_request_line ADD COLUMN external_system_id TEXT;
ALTER TABLE purchase_request_line ADD COLUMN item_external_ref TEXT;

CREATE TABLE purchase_order_line_upgrade (company_id TEXT NOT NULL, order_id INTEGER NOT NULL, line_no INTEGER NOT NULL, request_id INTEGER NOT NULL, request_idx INTEGER NOT NULL, product_code TEXT, uom_code TEXT NOT NULL, qty_milli INTEGER NOT NULL CHECK(qty_milli BETWEEN 0 AND 1000000000), unit_minor INTEGER CHECK(unit_minor BETWEEN 0 AND 1000000000), tax_bp INTEGER CHECK(tax_bp BETWEEN 0 AND 10000), delivery_on TEXT, basis_qty_milli INTEGER NOT NULL DEFAULT 1000 CHECK(basis_qty_milli>0), net_minor INTEGER GENERATED ALWAYS AS ((qty_milli*unit_minor+basis_qty_milli/2)/basis_qty_milli) STORED, tax_minor INTEGER GENERATED ALWAYS AS ((net_minor*tax_bp+5000)/10000) STORED, PRIMARY KEY(company_id,order_id,line_no), FOREIGN KEY(company_id,order_id) REFERENCES purchase_order(company_id,id), FOREIGN KEY(company_id,request_id,request_idx) REFERENCES purchase_request_line(company_id,request_id,line_no), CHECK(qty_milli=0 OR product_code IS NOT NULL OR unit_minor IS NULL)) STRICT;
INSERT INTO purchase_order_line_upgrade (company_id,order_id,line_no,request_id,request_idx,product_code,uom_code,qty_milli,unit_minor,tax_bp,delivery_on) SELECT company_id,order_id,line_no,request_id,request_idx,product_code,uom_code,qty_milli,unit_minor,tax_bp,delivery_on FROM purchase_order_line;
DROP TABLE purchase_order_line;
ALTER TABLE purchase_order_line_upgrade RENAME TO purchase_order_line;

CREATE TABLE rfq_bidder (
  order_id INTEGER PRIMARY KEY REFERENCES purchase_order(id),
  company_id TEXT NOT NULL, plant_code TEXT NOT NULL,
  mail_ref TEXT, published_at TEXT,
  UNIQUE(company_id, plant_code, mail_ref)
) STRICT;

INSERT INTO rfq_bidder(order_id, company_id, plant_code, published_at)
SELECT p.id, p.company_id, p.plant_code, COALESCE(
  (SELECT MIN(a.happened_at) FROM audit_event a
   WHERE a.company_id=p.company_id AND a.entity='purchase_order'
     AND a.record_id=CAST(p.id AS TEXT) AND a.after_state='sent'),
  (SELECT MIN(d.processed_at) FROM integration_document d JOIN vendor_offer v ON v.id=d.quote_id
   WHERE d.company=p.company_id AND d.site=p.plant_code AND d.status='accepted' AND v.order_id=p.id),
  CASE WHEN p.state='sent' THEN r.requested_on END)
FROM purchase_order p JOIN rfq r ON r.id=p.rfq_id;

-- 구형 외부 접수로 발행이 확인된 초안은 이후 견적 수정과 선정이 가능하도록 발송 상태를 맞춘다.
UPDATE purchase_order SET state='sent'
WHERE state='draft' AND EXISTS (
  SELECT 1 FROM vendor_offer v JOIN integration_document d ON d.quote_id=v.id
  WHERE v.order_id=purchase_order.id AND d.company=purchase_order.company_id
    AND d.site=purchase_order.plant_code AND d.status='accepted'
);

-- 내부 발송 건마다 SAP RFQ 입찰사 매핑을 만든다.
CREATE TRIGGER create_rfq_bidder AFTER INSERT ON purchase_order BEGIN
  INSERT INTO rfq_bidder(order_id, company_id, plant_code)
  VALUES (NEW.id, NEW.company_id, NEW.plant_code);
END;

-- 최초 발송 감사 시각을 RFQ 발행일로 보존한다.
CREATE TRIGGER publish_rfq_bidder AFTER INSERT ON audit_event
WHEN NEW.entity='purchase_order' AND NEW.after_state='sent' BEGIN
  UPDATE rfq_bidder SET published_at=COALESCE(published_at, NEW.happened_at)
  WHERE company_id=NEW.company_id AND order_id=CAST(NEW.record_id AS INTEGER);
END;

CREATE TABLE quotation_snapshot (
  offer_id INTEGER PRIMARY KEY REFERENCES vendor_offer(id),
  external_ref TEXT NOT NULL, payload TEXT NOT NULL
) STRICT;

CREATE TABLE quotation_selection (
  order_id INTEGER PRIMARY KEY REFERENCES purchase_order(id),
  offer_id INTEGER NOT NULL REFERENCES vendor_offer(id),
  note TEXT NOT NULL
) STRICT;

CREATE TABLE quotation_selection_item (
  order_id INTEGER NOT NULL REFERENCES quotation_selection(order_id),
  line_no INTEGER NOT NULL, awarded_milli INTEGER NOT NULL CHECK(awarded_milli>0),
  PRIMARY KEY(order_id, line_no)
) STRICT;

INSERT INTO quotation_selection SELECT order_id, offer_id, '' FROM award;
INSERT INTO quotation_selection_item
SELECT a.order_id, l.line_no, l.qty_milli FROM award a
JOIN purchase_order_line l ON l.order_id=a.order_id WHERE l.qty_milli>0;

CREATE TABLE document_receipt (
  company TEXT NOT NULL, site TEXT NOT NULL, communication_user TEXT NOT NULL,
  external_ref TEXT NOT NULL, content_hash TEXT NOT NULL,
  http_status INTEGER NOT NULL, response TEXT NOT NULL,
  PRIMARY KEY(company, site, communication_user, external_ref)
) STRICT;

CREATE TABLE goods_receipt (
  company_id TEXT NOT NULL, order_id INTEGER NOT NULL, line_no INTEGER NOT NULL,
  reference_document TEXT NOT NULL, posting_date TEXT NOT NULL,
  qty_milli INTEGER NOT NULL CHECK(qty_milli>0),
  movement_type TEXT NOT NULL, is_reversal INTEGER NOT NULL CHECK(is_reversal IN (0,1)),
  PRIMARY KEY(company_id, order_id, line_no, reference_document),
  FOREIGN KEY(company_id, order_id, line_no) REFERENCES purchase_order_line(company_id, order_id, line_no)
) STRICT;

-- 직원 직접 낙찰 시 기존 선정이 없으면 발주 품목 수량을 선정으로 기록한다.
CREATE TRIGGER record_staff_selection BEFORE INSERT ON award
WHEN NOT EXISTS (SELECT 1 FROM quotation_selection WHERE order_id=NEW.order_id) BEGIN
  INSERT INTO quotation_selection VALUES (NEW.order_id, NEW.offer_id, '');
  INSERT INTO quotation_selection_item
  SELECT NEW.order_id, l.line_no, l.qty_milli FROM purchase_order_line l
  WHERE l.order_id=NEW.order_id AND l.qty_milli>0;
END;
