-- VDF디스플레이(가상) 구매 서비스: 구매요청 → 견적요청서(RFQ, Ven:Fit 가상 고객사 RFQ 정책) → 공급사별 발송·회신 → 발주.
-- 다른 서비스 테이블(member, item, contact, plant, attachment)을 가리키던 FK는 빼고, 앱에서 기준정보 API로 확인한다.
CREATE TABLE code_detail (menu_cd TEXT NOT NULL, base_cd TEXT NOT NULL, label_ko TEXT NOT NULL, PRIMARY KEY(menu_cd,base_cd)) STRICT;
CREATE TABLE audit_event (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, plant_code TEXT NOT NULL, actor TEXT NOT NULL, entity TEXT NOT NULL, record_id TEXT NOT NULL, before_state TEXT, after_state TEXT NOT NULL, reason TEXT NOT NULL, happened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP) STRICT;
-- 구매요청(PR). reason = 구매 목적, title 이 비면 화면·응답은 reason 을 제목으로 쓴다. 1차 승인은 dept_code 팀장, 2차 승인은 purchasing_dept 승인자.
CREATE TABLE purchase_request (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, plant_code TEXT NOT NULL, requested_by TEXT NOT NULL, requested_on TEXT NOT NULL, need_by TEXT NOT NULL, reason TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', dept_code TEXT NOT NULL, purchasing_dept TEXT NOT NULL DEFAULT 'PUR', remark TEXT NOT NULL DEFAULT '', menu_cd TEXT GENERATED ALWAYS AS ('PR') STORED, pa_001 TEXT NOT NULL, type_cd TEXT GENERATED ALWAYS AS ('PRT') STORED, doc_type TEXT NOT NULL DEFAULT 'ZMNT', external_id TEXT, UNIQUE(company_id,id), UNIQUE(company_id,external_id), FOREIGN KEY(menu_cd,pa_001) REFERENCES code_detail(menu_cd,base_cd), FOREIGN KEY(type_cd,doc_type) REFERENCES code_detail(menu_cd,base_cd), CHECK(need_by>=requested_on)) STRICT;
-- 품목: 자재코드가 없으면(미등록 자재) 품목명·규격을 적는다. need_by 가 비면 머리의 필요 납기.
CREATE TABLE purchase_request_line (company_id TEXT NOT NULL, request_id INTEGER NOT NULL, line_no INTEGER NOT NULL CHECK(line_no>0), product_code TEXT, item_name TEXT NOT NULL DEFAULT '', specification TEXT NOT NULL DEFAULT '', uom_code TEXT NOT NULL, qty_milli INTEGER NOT NULL CHECK(qty_milli BETWEEN 1 AND 1000000000), need_by TEXT, equipment TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', PRIMARY KEY(company_id,request_id,line_no), FOREIGN KEY(company_id,request_id) REFERENCES purchase_request(company_id,id), CHECK(product_code IS NOT NULL OR (item_name<>'' AND specification<>''))) STRICT;
-- 견적요청서(RFQ) 본문: 정책 §6.1 머리 + §6.2 품목. 공급사별 발송 건은 purchase_order(draft/sent)로 따로 둔다.
CREATE TABLE rfq (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, plant_code TEXT NOT NULL, name TEXT NOT NULL, rfq_type TEXT NOT NULL CHECK(rfq_type IN ('STANDARD','RATE','CAPEX','CUSTOM')), title TEXT NOT NULL CHECK(title<>''), urgent INTEGER NOT NULL DEFAULT 0 CHECK(urgent IN (0,1)), requested_on TEXT NOT NULL, buyer TEXT NOT NULL, contact TEXT NOT NULL, due_at TEXT NOT NULL, currency TEXT NOT NULL DEFAULT 'KRW' CHECK(length(currency)=3), payment_terms TEXT NOT NULL DEFAULT '', valid_days INTEGER CHECK(valid_days>0), delivery_terms TEXT NOT NULL DEFAULT '', partial_ok INTEGER NOT NULL DEFAULT 1 CHECK(partial_ok IN (0,1)), remark TEXT NOT NULL DEFAULT '', UNIQUE(company_id,id), UNIQUE(company_id,name), CHECK(due_at>requested_on)) STRICT;
-- RFQ 품목 하나는 PR 품목 하나에서 온다(PR 연결은 공급사에게 보이지 않는다). shortcut: 여러 PR 품목을 한 줄로 합치지 않는다 → 필요하면 연결 테이블로 나눈다
CREATE TABLE rfq_line (company_id TEXT NOT NULL, rfq_id INTEGER NOT NULL, line_no INTEGER NOT NULL CHECK(line_no>0), request_id INTEGER NOT NULL, request_idx INTEGER NOT NULL, item_code TEXT, item_name TEXT NOT NULL CHECK(item_name<>''), category TEXT NOT NULL DEFAULT '', specification TEXT NOT NULL CHECK(specification<>''), maker TEXT NOT NULL DEFAULT '', model_no TEXT NOT NULL DEFAULT '', qty_milli INTEGER NOT NULL CHECK(qty_milli BETWEEN 1 AND 1000000000), uom_code TEXT NOT NULL, need_by TEXT NOT NULL, ship_to TEXT NOT NULL CHECK(ship_to<>''), substitute_ok INTEGER NOT NULL DEFAULT 1 CHECK(substitute_ok IN (0,1)), quality TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', PRIMARY KEY(company_id,rfq_id,line_no), UNIQUE(company_id,rfq_id,request_id,request_idx), FOREIGN KEY(company_id,rfq_id) REFERENCES rfq(company_id,id), FOREIGN KEY(company_id,request_id,request_idx) REFERENCES purchase_request_line(company_id,request_id,line_no)) STRICT;
-- 유형별 추가 입력(정책 §7). line_no 0 = 머리. 값 종류는 policy.py 가 검사한다.
CREATE TABLE rfq_attr (company_id TEXT NOT NULL, rfq_id INTEGER NOT NULL, line_no INTEGER NOT NULL DEFAULT 0, field TEXT NOT NULL, value ANY NOT NULL, PRIMARY KEY(company_id,rfq_id,line_no,field), FOREIGN KEY(company_id,rfq_id) REFERENCES rfq(company_id,id)) STRICT;
-- 첨부: PR·RFQ 공통 첨부와 품목별 첨부(line_no). 소유 문서의 범위를 앱이 확인한다.
CREATE TABLE attachment (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, plant_code TEXT NOT NULL, owner TEXT NOT NULL CHECK(owner IN ('purchase_request','rfq')), owner_id INTEGER NOT NULL, line_no INTEGER NOT NULL DEFAULT 0, filename TEXT NOT NULL CHECK(filename<>''), mime_type TEXT NOT NULL, content BLOB NOT NULL, bytes INTEGER GENERATED ALWAYS AS (length(content)) STORED, uploaded_by TEXT NOT NULL, uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP) STRICT;
-- 공급사별 발송 건: RFQ 하나를 공급사마다 보내는 문서. 선택한 견적으로 같은 문서를 발주(purchase)로 바꾼다.
CREATE TABLE purchase_order (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, name TEXT NOT NULL, rfq_id INTEGER NOT NULL, alternative_group TEXT NOT NULL, partner_id TEXT NOT NULL, contact_code TEXT NOT NULL, plant_code TEXT NOT NULL, currency TEXT NOT NULL CHECK(length(currency)=3), ship_to TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('draft','sent','purchase','cancel')), confirmed_at TEXT, UNIQUE(company_id,id), UNIQUE(company_id,name), FOREIGN KEY(company_id,rfq_id) REFERENCES rfq(company_id,id)) STRICT;
CREATE TABLE purchase_order_line (company_id TEXT NOT NULL, order_id INTEGER NOT NULL, line_no INTEGER NOT NULL, request_id INTEGER NOT NULL, request_idx INTEGER NOT NULL, product_code TEXT, uom_code TEXT NOT NULL, qty_milli INTEGER NOT NULL CHECK(qty_milli BETWEEN 0 AND 1000000000), unit_minor INTEGER CHECK(unit_minor BETWEEN 0 AND 1000000000), tax_bp INTEGER CHECK(tax_bp BETWEEN 0 AND 10000), delivery_on TEXT, net_minor INTEGER GENERATED ALWAYS AS ((qty_milli*unit_minor+500)/1000) STORED, tax_minor INTEGER GENERATED ALWAYS AS ((net_minor*tax_bp+5000)/10000) STORED, PRIMARY KEY(company_id,order_id,line_no), FOREIGN KEY(company_id,order_id) REFERENCES purchase_order(company_id,id), FOREIGN KEY(company_id,request_id,request_idx) REFERENCES purchase_request_line(company_id,request_id,line_no), CHECK(qty_milli=0 OR product_code IS NOT NULL OR unit_minor IS NULL)) STRICT;
-- 공급사 회신 견적: 정책 §8.1 공통 응답(머리 = 공급사 전체 조건). 세금 포함으로 받은 단가는 공급가로 바꿔 저장하고 tax_included 로 표시한다.
CREATE TABLE vendor_offer (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL, order_id INTEGER NOT NULL, revision INTEGER NOT NULL CHECK(revision>0), external_number TEXT, valid_till TEXT, source_ref TEXT, attachment_id TEXT, currency TEXT NOT NULL DEFAULT 'KRW' CHECK(length(currency)=3), payment_terms TEXT NOT NULL DEFAULT '', shipping_minor INTEGER NOT NULL DEFAULT 0 CHECK(shipping_minor>=0), tax_included INTEGER NOT NULL DEFAULT 0 CHECK(tax_included IN (0,1)), meets INTEGER NOT NULL DEFAULT 1 CHECK(meets IN (0,1)), exceptions TEXT NOT NULL DEFAULT '', received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(company_id,id), UNIQUE(company_id,id,order_id), UNIQUE(company_id,order_id,revision), FOREIGN KEY(company_id,order_id) REFERENCES purchase_order(company_id,id), CHECK(meets=1 OR exceptions<>'')) STRICT;
-- 품목별 응답. 줄이 없으면 그 품목은 공급 불가. 대체품이면 제안 제품을 적는다.
CREATE TABLE vendor_offer_line (company_id TEXT NOT NULL, offer_id INTEGER NOT NULL, order_id INTEGER NOT NULL, order_line INTEGER NOT NULL, offered_milli INTEGER NOT NULL CHECK(offered_milli BETWEEN 1 AND 1000000000), unit_minor INTEGER CHECK(unit_minor BETWEEN 0 AND 1000000000), tax_bp INTEGER CHECK(tax_bp BETWEEN 0 AND 10000), delivery_on TEXT, lead_days INTEGER CHECK (lead_days>=0), quoted_total_minor INTEGER CHECK (quoted_total_minor>=0), basis_qty_milli INTEGER CHECK (basis_qty_milli>0), is_substitute INTEGER NOT NULL DEFAULT 0 CHECK(is_substitute IN (0,1)), offered_product TEXT NOT NULL DEFAULT '', maker TEXT NOT NULL DEFAULT '', model_no TEXT NOT NULL DEFAULT '', moq_milli INTEGER CHECK(moq_milli>0), note TEXT NOT NULL DEFAULT '', PRIMARY KEY(company_id,offer_id,order_line), FOREIGN KEY(company_id,offer_id,order_id) REFERENCES vendor_offer(company_id,id,order_id), FOREIGN KEY(company_id,order_id,order_line) REFERENCES purchase_order_line(company_id,order_id,line_no), CHECK(is_substitute=0 OR offered_product<>'')) STRICT;
-- 유형별 추가 응답(정책 §8.2). line_no 0 = 공급사 전체 조건.
CREATE TABLE offer_attr (company_id TEXT NOT NULL, offer_id INTEGER NOT NULL, line_no INTEGER NOT NULL DEFAULT 0, field TEXT NOT NULL, value ANY NOT NULL, PRIMARY KEY(company_id,offer_id,line_no,field), FOREIGN KEY(company_id,offer_id) REFERENCES vendor_offer(company_id,id)) STRICT;
CREATE TABLE award (company_id TEXT NOT NULL, order_id INTEGER NOT NULL, offer_id INTEGER NOT NULL, actor TEXT NOT NULL, awarded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(company_id,order_id), FOREIGN KEY(company_id,offer_id,order_id) REFERENCES vendor_offer(company_id,id,order_id)) STRICT;
-- receipt_no(2026-12-08): ERP 가 매기는 접수번호(QH-YYYYMMDD-NNN). Ariba 견적이 S/4HANA 로 넘어오면 S/4HANA 견적 번호로 바뀌는 것과 같은 자리. 수행계획서 v1.0 FR-15.
CREATE TABLE quote_handoff (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, approval_key TEXT NOT NULL, request_key TEXT NOT NULL, actor TEXT NOT NULL, selection_reason TEXT NOT NULL, content_hash TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, receipt_no TEXT NOT NULL, PRIMARY KEY(company_id,approval_key), UNIQUE(company_id,receipt_no)) STRICT;
CREATE TABLE quote_handoff_offer (company_id TEXT NOT NULL, approval_key TEXT NOT NULL, native_offer_key TEXT NOT NULL, rank INTEGER NOT NULL CHECK(rank>0), PRIMARY KEY(company_id,approval_key,native_offer_key), UNIQUE(company_id,approval_key,rank), FOREIGN KEY(company_id,approval_key) REFERENCES quote_handoff(company_id,approval_key)) STRICT;
-- 이벤트 아웃박스: 상태 변경과 같은 트랜잭션에 쓰고, 릴레이가 회사 Kafka 로 보낸다 (kit/events.py).
CREATE TABLE outbox_event (seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, topic TEXT NOT NULL, key TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, published_at TEXT) STRICT;
-- 처리한 이벤트: 같은 이벤트가 다시 와도 한 번만 반영한다 (kit/events.py).
CREATE TABLE processed_event (id TEXT PRIMARY KEY, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP) STRICT;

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

-- c82ca37의 v1 스키마에서 만든 최소 구매 사본.
PRAGMA user_version=1;
INSERT INTO code_detail VALUES ('PR','30','승인'),('PRT','ZMNT','보전');
INSERT INTO purchase_request(id,company_id,plant_code,requested_by,requested_on,need_by,reason,dept_code,pa_001)
VALUES (1042,'C01','IC','kim','2026-12-07','2026-12-21','보전','MNT','30');
INSERT INTO purchase_request_line(company_id,request_id,line_no,product_code,uom_code,qty_milli)
VALUES ('C01',1042,1,'MAT-100101','EA',10000);
INSERT INTO rfq(id,company_id,plant_code,name,rfq_type,title,requested_on,buyer,contact,due_at)
VALUES (3,'C01','IC','RFQ-20261207-001','STANDARD','보전','2026-12-07','park','park','2026-12-10');
INSERT INTO rfq_line(company_id,rfq_id,line_no,request_id,request_idx,item_code,item_name,specification,qty_milli,uom_code,need_by,ship_to)
VALUES ('C01',3,1,1042,1,'MAT-100101','부품','규격',10000,'EA','2026-12-21','인천');
INSERT INTO purchase_order(id,company_id,name,rfq_id,alternative_group,partner_id,contact_code,plant_code,currency,ship_to,state)
VALUES (7,'C01','RFQ-V01',3,'RFQ-20261207-001','V01','S1','IC','KRW','인천','draft'),
       (8,'C01','RFQ-V02',3,'RFQ-20261207-001','V02','S1','IC','KRW','인천','draft');
INSERT INTO purchase_order_line(company_id,order_id,line_no,request_id,request_idx,product_code,uom_code,qty_milli)
VALUES ('C01',7,1,1042,1,'MAT-100101','EA',10000), ('C01',8,1,1042,1,'MAT-100101','EA',10000);
INSERT INTO vendor_offer(id,company_id,order_id,revision,external_number,received_at)
VALUES (11,'C01',7,1,'Q-1','2026-12-08 08:00:00'),
       (12,'C01',7,2,'Q-2','2026-12-09 08:00:00');
INSERT INTO vendor_offer_line(company_id,offer_id,order_id,order_line,offered_milli,unit_minor,quoted_total_minor,basis_qty_milli)
VALUES ('C01',11,7,1,10000,900,9000,10000), ('C01',12,7,1,10000,800,8000,10000);
INSERT INTO integration_document(company,site,document_type,external_ref,request_no,vendor,content_hash,status,http_status,quote_id,processed_at)
VALUES ('C01','IC','quote','legacy-q1','PR-1042','V01','old-ref-1','accepted',201,11,'2026-12-08 09:00:00'),
       ('C01','IC','quote','legacy-q2','PR-1042','V01','old-ref-2','accepted',201,12,'2026-12-09 09:00:00');
INSERT INTO quote_handoff(company_id,plant_code,approval_key,request_key,actor,selection_reason,receipt_no)
VALUES ('C01','IC','old-handoff','PR-1042','park','선정','QH-20261208-001');
