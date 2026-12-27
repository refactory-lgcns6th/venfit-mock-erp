-- 도담푸드(가상) 구매 서비스. K-ERP 참고 모델의 청구품의·발주 테이블.
-- site / item / vendor / price / policy 는 기준정보 서비스 소유라 FK 대신 API로 확인한다.
-- 확장(2026-12-07): Ven:Fit 가상 고객사 구매요청서(PR) 항목과 견적요청서(RFQ) 작성 정책을 따른다. 정책 표는 policy.py.
CREATE TABLE approval_request (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, request_no TEXT NOT NULL,
  requested_by TEXT NOT NULL, requested_on TEXT NOT NULL, need_by TEXT, reason TEXT NOT NULL DEFAULT '',
  approval_state TEXT NOT NULL CHECK (approval_state IN ('draft', 'submitted', 'approved', 'rejected')),
  approved_by TEXT, approved_at TEXT,
  closed_at TEXT, closed_by TEXT, closure_reason TEXT,
  title TEXT NOT NULL DEFAULT '',                       -- 요청 제목 (비우면 화면·API가 reason 을 보인다)
  doc_type TEXT NOT NULL DEFAULT 'ZCON' CHECK (doc_type IN ('ZMNT', 'ZCON', 'ZCAP', 'ZDEV')),
  dept TEXT NOT NULL DEFAULT '',                        -- 요청 부서 (등록할 때 요청자 부서)
  purchasing_org TEXT NOT NULL DEFAULT '구매팀',        -- 구매 담당 조직
  remark TEXT NOT NULL DEFAULT '',
  interface_key TEXT,                                   -- 외부 시스템 연계 키(벤핏 재전송 중복 방지). 없으면 NULL
  PRIMARY KEY (company_code, site_code, request_no),
  UNIQUE (company_code, interface_key),
  CHECK ((closed_at IS NULL AND closed_by IS NULL AND closure_reason IS NULL)
      OR (closed_at IS NOT NULL AND closed_by IS NOT NULL AND length(trim(closure_reason)) > 0 AND closure_reason IS NOT NULL))
) STRICT;
CREATE TABLE approval_request_line (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, request_no TEXT NOT NULL, line_no INTEGER NOT NULL CHECK (line_no > 0),
  item_code TEXT, requested_qty_milli INTEGER NOT NULL CHECK (requested_qty_milli > 0),
  -- 미등록 품목은 item_code 없이 품목명·규격·단위로 청구하고, 발주할 때 품목코드를 지정한다(자재지정 이력)
  item_name TEXT NOT NULL DEFAULT '', spec TEXT NOT NULL DEFAULT '', uom_code TEXT NOT NULL DEFAULT '',
  need_by TEXT, equipment TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
  deleted_at TEXT, deleted_by TEXT, deletion_reason TEXT CHECK ((deleted_at IS NULL) = (deleted_by IS NULL) AND (deleted_at IS NULL) = (deletion_reason IS NULL)),
  PRIMARY KEY (company_code, site_code, request_no, line_no),
  FOREIGN KEY (company_code, site_code, request_no) REFERENCES approval_request(company_code, site_code, request_no),
  CHECK (item_code IS NOT NULL OR (item_name <> '' AND spec <> '' AND uom_code <> ''))
) STRICT;
-- 결재 이력: 작성·상신·승인·반려·종결·자재지정·삭제
CREATE TABLE approval_request_event (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, request_no TEXT NOT NULL, seq INTEGER NOT NULL CHECK (seq > 0),
  action TEXT NOT NULL CHECK (action IN ('create', 'submit', 'approve', 'reject', 'close', 'assign', 'delete')),
  emp TEXT NOT NULL, happened_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')), comment TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (company_code, site_code, request_no, seq),
  FOREIGN KEY (company_code, site_code, request_no) REFERENCES approval_request(company_code, site_code, request_no)
) STRICT;
-- 첨부 (청구품의·견적요청서). base64 JSON 으로 받고 파일 하나 4MB 까지.
CREATE TABLE attachment (
  id INTEGER PRIMARY KEY, company_code TEXT NOT NULL, site_code TEXT NOT NULL,
  owner TEXT NOT NULL CHECK (owner IN ('approval_request', 'rfq')), owner_no TEXT NOT NULL, line_no INTEGER NOT NULL DEFAULT 0,
  filename TEXT NOT NULL CHECK (filename <> ''), mime_type TEXT NOT NULL, content BLOB NOT NULL, bytes INTEGER GENERATED ALWAYS AS (length(content)) VIRTUAL,
  uploaded_by TEXT NOT NULL, uploaded_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
) STRICT;
-- RFQ 작성 정책(회사 전체 하나): 유형별 항목 수준. 관리자가 바꿀 때마다 새 버전을 만들고 고치지 않는다.
-- 항목 목록과 버전 1(정책 문서 기본값)은 policy.py 에 있고, 기동할 때 버전이 없으면 넣는다.
CREATE TABLE rfq_policy (
  company_code TEXT NOT NULL, version INTEGER NOT NULL CHECK (version > 0), created_by TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')), note TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (company_code, version)
) STRICT;
-- levels: 일반 물품/단가계약/설비·자산/주문제작 순서의 한 글자. R 필수, O 선택, C 해당 시 필수, - 쓰지 않음
CREATE TABLE rfq_policy_level (
  company_code TEXT NOT NULL, version INTEGER NOT NULL, side TEXT NOT NULL CHECK (side IN ('require', 'respond')), field_key TEXT NOT NULL,
  levels TEXT NOT NULL CHECK (length(levels) = 4 AND levels NOT GLOB '*[^ROC-]*'),
  PRIMARY KEY (company_code, version, side, field_key),
  FOREIGN KEY (company_code, version) REFERENCES rfq_policy(company_code, version)
) STRICT;
-- 견적요청서(RFQ): 요구사항 본문. 공급사별 발송 처리(rfq_vendor)와 응답(rfq_response)은 따로 둔다.
-- policy_version: 만들 때의 작성 정책. 공급사 응답도 이 버전으로 검사한다(나중에 정책이 바뀌어도 이미 보낸 회신 항목은 그대로).
CREATE TABLE rfq (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, rfq_no TEXT NOT NULL,
  rfq_type TEXT NOT NULL CHECK (rfq_type IN ('STANDARD', 'RATE', 'CAPEX', 'CUSTOM')), title TEXT NOT NULL CHECK (title <> ''),
  urgent INTEGER NOT NULL DEFAULT 0 CHECK (urgent IN (0, 1)), requested_on TEXT NOT NULL, buyer_emp TEXT NOT NULL, contact TEXT NOT NULL,
  due_at TEXT NOT NULL, currency TEXT NOT NULL DEFAULT 'KRW', payment_terms TEXT NOT NULL DEFAULT '', valid_days INTEGER CHECK (valid_days > 0),
  delivery_terms TEXT NOT NULL DEFAULT '', partial_ok INTEGER NOT NULL DEFAULT 1 CHECK (partial_ok IN (0, 1)), remark TEXT NOT NULL DEFAULT '',
  policy_version INTEGER NOT NULL,
  PRIMARY KEY (company_code, site_code, rfq_no),
  FOREIGN KEY (company_code, policy_version) REFERENCES rfq_policy(company_code, version),
  CHECK (due_at > requested_on)
) STRICT;
-- RFQ 품목 하나는 청구품의 라인 하나를 가리킨다. 문서로는 다대다(품의 하나 → RFQ 여럿, 품의 여럿 → RFQ 하나).
CREATE TABLE rfq_line (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, rfq_no TEXT NOT NULL, line_no INTEGER NOT NULL CHECK (line_no > 0),
  source_request TEXT NOT NULL, source_line INTEGER NOT NULL, item_code TEXT, item_name TEXT NOT NULL CHECK (item_name <> ''),
  category TEXT NOT NULL DEFAULT '', spec TEXT NOT NULL CHECK (spec <> ''), maker TEXT NOT NULL DEFAULT '', model_no TEXT NOT NULL DEFAULT '',
  qty_milli INTEGER NOT NULL CHECK (qty_milli > 0), uom_code TEXT NOT NULL, need_by TEXT NOT NULL, ship_to TEXT NOT NULL CHECK (ship_to <> ''),
  substitute_ok INTEGER NOT NULL DEFAULT 1 CHECK (substitute_ok IN (0, 1)), quality TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (company_code, site_code, rfq_no, line_no),
  UNIQUE (company_code, site_code, rfq_no, source_request, source_line),
  FOREIGN KEY (company_code, site_code, rfq_no) REFERENCES rfq(company_code, site_code, rfq_no),
  FOREIGN KEY (company_code, site_code, source_request, source_line) REFERENCES approval_request_line(company_code, site_code, request_no, line_no)
) STRICT;
-- 유형별 추가 항목 값(정책 §7). line_no 0 은 헤더. 값 종류가 섞여서 ANY.
CREATE TABLE rfq_attr (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, rfq_no TEXT NOT NULL, line_no INTEGER NOT NULL DEFAULT 0, field TEXT NOT NULL, value ANY NOT NULL,
  PRIMARY KEY (company_code, site_code, rfq_no, line_no, field),
  FOREIGN KEY (company_code, site_code, rfq_no) REFERENCES rfq(company_code, site_code, rfq_no)
) STRICT;
-- 공급사별 발송 처리. 메일은 없고 담당자가 보낸 뒤 발송 처리(일시·처리자)만 남긴다.
CREATE TABLE rfq_vendor (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, rfq_no TEXT NOT NULL, vendor_code TEXT NOT NULL, sent_at TEXT, sent_by TEXT,
  PRIMARY KEY (company_code, site_code, rfq_no, vendor_code),
  FOREIGN KEY (company_code, site_code, rfq_no) REFERENCES rfq(company_code, site_code, rfq_no),
  CHECK ((sent_at IS NULL) = (sent_by IS NULL))
) STRICT;
-- 공급사 응답(정책 §8). 다시 받으면 revision 이 오르고 최신 회차로만 발주한다. 단가는 공급가(세금 제외).
CREATE TABLE rfq_response (
  response_id INTEGER PRIMARY KEY, company_code TEXT NOT NULL, site_code TEXT NOT NULL, rfq_no TEXT NOT NULL, vendor_code TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision > 0), quote_no TEXT CHECK (quote_no <> ''), valid_till TEXT, source_ref TEXT,
  currency TEXT NOT NULL, payment_terms TEXT NOT NULL DEFAULT '', shipping_minor INTEGER NOT NULL DEFAULT 0 CHECK (shipping_minor >= 0),
  tax_included INTEGER NOT NULL DEFAULT 0 CHECK (tax_included IN (0, 1)), meets INTEGER NOT NULL DEFAULT 1 CHECK (meets IN (0, 1)),
  exceptions TEXT NOT NULL DEFAULT '', received_by TEXT NOT NULL, received_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  UNIQUE (company_code, site_code, rfq_no, vendor_code, revision),
  FOREIGN KEY (company_code, site_code, rfq_no, vendor_code) REFERENCES rfq_vendor(company_code, site_code, rfq_no, vendor_code),
  CHECK (meets = 1 OR exceptions <> '')
) STRICT;
-- 응답하지 않은 품목은 공급 불가다.
CREATE TABLE rfq_response_line (
  response_id INTEGER NOT NULL, line_no INTEGER NOT NULL, offered_qty_milli INTEGER NOT NULL CHECK (offered_qty_milli > 0),
  unit_price_minor INTEGER CHECK (unit_price_minor >= 0), delivery_on TEXT, lead_days INTEGER CHECK (lead_days>=0), quoted_total_minor INTEGER CHECK (quoted_total_minor>=0), basis_qty_milli INTEGER CHECK (basis_qty_milli>0),
  is_substitute INTEGER NOT NULL DEFAULT 0 CHECK (is_substitute IN (0, 1)), offered_product TEXT NOT NULL DEFAULT '',
  maker TEXT NOT NULL DEFAULT '', model_no TEXT NOT NULL DEFAULT '', moq_milli INTEGER CHECK (moq_milli > 0), note TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (response_id, line_no),
  FOREIGN KEY (response_id) REFERENCES rfq_response(response_id),
  CHECK (is_substitute = 0 OR offered_product <> '')
) STRICT;
CREATE TABLE rfq_response_attr (
  response_id INTEGER NOT NULL, line_no INTEGER NOT NULL DEFAULT 0, field TEXT NOT NULL, value ANY NOT NULL,
  PRIMARY KEY (response_id, line_no, field), FOREIGN KEY (response_id) REFERENCES rfq_response(response_id)
) STRICT;
CREATE TABLE purchase_order (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, order_no TEXT NOT NULL, vendor_code TEXT NOT NULL,
  policy_version INTEGER NOT NULL, ordered_on TEXT NOT NULL, ordered_by TEXT NOT NULL,
  order_state TEXT NOT NULL CHECK (order_state IN ('draft', 'issued', 'cancelled')),
  closed_at TEXT, closed_by TEXT, closure_reason TEXT,
  PRIMARY KEY (company_code, site_code, order_no),
  CHECK ((closed_at IS NULL AND closed_by IS NULL AND closure_reason IS NULL)
      OR (closed_at IS NOT NULL AND closed_by IS NOT NULL AND closure_reason IS NOT NULL AND length(trim(closure_reason)) > 0))
) STRICT;
-- 단가확정(이카운트 단가요청 비교 → [단가확정/저장] 참고, 2026-12-20): 품의 행마다 확정 거래처와 근거 견적행을 남긴다.
-- 발주는 만들지 않는다. 직원이 발주등록에서 확정 건을 불러온다(purchase_order_line.selection_id). 확정 단가·통화는 근거 견적행에서 읽는다.
-- reason 은 단가확정 비고(시연 확장: 실제 ERP에는 선정 사유 칸이 없다). 정정하면 이전 행에 superseded_at 을 찍고 새 행이 replaces 로 가리킨다.
CREATE TABLE supplier_selection (
  selection_id INTEGER PRIMARY KEY, company_code TEXT NOT NULL, site_code TEXT NOT NULL, selection_no TEXT NOT NULL,
  request_no TEXT NOT NULL, request_line INTEGER NOT NULL, vendor_code TEXT NOT NULL, response_id INTEGER NOT NULL, response_line INTEGER NOT NULL,
  reason TEXT NOT NULL CHECK (trim(reason) <> ''), selected_by TEXT NOT NULL, selected_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  replaces INTEGER REFERENCES supplier_selection(selection_id), superseded_at TEXT,
  UNIQUE (company_code, site_code, selection_no, request_line),
  FOREIGN KEY (company_code, site_code, request_no, request_line) REFERENCES approval_request_line(company_code, site_code, request_no, line_no),
  FOREIGN KEY (response_id, response_line) REFERENCES rfq_response_line(response_id, line_no)
) STRICT;
-- 품의 행마다 유효한 단가확정은 하나다.
CREATE UNIQUE INDEX supplier_selection_current ON supplier_selection(company_code, site_code, request_no, request_line) WHERE superseded_at IS NULL;
-- 단가 출처: 공통 단가(item), 거래처 단가(vendor), 직전 발주(last_item, last_vendor), 견적 응답(quote, 2026-12-07 추가)
CREATE TABLE purchase_order_line (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, order_no TEXT NOT NULL, line_no INTEGER NOT NULL CHECK (line_no > 0),
  source_request TEXT NOT NULL, source_request_line INTEGER NOT NULL, ordered_qty_milli INTEGER NOT NULL CHECK (ordered_qty_milli > 0),
  price_basis TEXT NOT NULL CHECK (price_basis IN ('item', 'vendor', 'last_item', 'last_vendor', 'quote')),
  price_id TEXT, prior_order_site TEXT, prior_order_no TEXT, prior_order_line INTEGER,
  currency TEXT NOT NULL, unit_price_minor INTEGER NOT NULL CHECK (unit_price_minor >= 0),
  quote_response INTEGER, quote_line INTEGER,
  selection_id INTEGER REFERENCES supplier_selection(selection_id) CHECK (selection_id IS NULL OR price_basis = 'quote'),  -- 단가확정에서 불러온 줄 (2026-12-20)
  PRIMARY KEY (company_code, site_code, order_no, line_no),
  FOREIGN KEY (company_code, site_code, order_no) REFERENCES purchase_order(company_code, site_code, order_no),
  FOREIGN KEY (company_code, site_code, source_request, source_request_line) REFERENCES approval_request_line(company_code, site_code, request_no, line_no),
  FOREIGN KEY (company_code, prior_order_site, prior_order_no, prior_order_line) REFERENCES purchase_order_line(company_code, site_code, order_no, line_no),
  FOREIGN KEY (quote_response, quote_line) REFERENCES rfq_response_line(response_id, line_no),
  CHECK ((price_basis IN ('item', 'vendor') AND price_id IS NOT NULL AND prior_order_site IS NULL AND prior_order_no IS NULL AND prior_order_line IS NULL
          AND quote_response IS NULL AND quote_line IS NULL)
      OR (price_basis IN ('last_item', 'last_vendor') AND price_id IS NULL AND prior_order_site IS NOT NULL AND prior_order_no IS NOT NULL AND prior_order_line IS NOT NULL
          AND quote_response IS NULL AND quote_line IS NULL)
      OR (price_basis = 'quote' AND price_id IS NULL AND prior_order_site IS NULL AND prior_order_no IS NULL AND prior_order_line IS NULL
          AND quote_response IS NOT NULL AND quote_line IS NOT NULL))
) STRICT;
-- 처리한 이벤트: 같은 이벤트가 다시 와도 한 번만 반영한다 (kit/events.py).
CREATE TABLE processed_event (id TEXT PRIMARY KEY, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP) STRICT;
-- 입고 서비스가 알려 온 재고 반영(StockPosted)의 사본. 입고 서비스 DB를 직접 보지 않고 이벤트로 채운다.
CREATE TABLE order_line_receipt (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, order_no TEXT NOT NULL, order_line INTEGER NOT NULL, receipt_no TEXT NOT NULL,
  qty_milli INTEGER NOT NULL CHECK (qty_milli > 0), posted_at TEXT NOT NULL,
  PRIMARY KEY (company_code, site_code, order_no, order_line, receipt_no),
  FOREIGN KEY (company_code, site_code, order_no, order_line) REFERENCES purchase_order_line(company_code, site_code, order_no, line_no)
) STRICT;

-- 외부 참조로 조회하는 업체별 견적·단가확정 접수 결과.
CREATE TABLE integration_document (
  company TEXT NOT NULL, site TEXT NOT NULL, document_type TEXT NOT NULL CHECK (document_type IN ('quote','selection')),
  external_ref TEXT NOT NULL, request_no TEXT NOT NULL, vendor TEXT NOT NULL, content_hash TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('accepted','rejected')), http_status INTEGER NOT NULL,
  quote_id INTEGER REFERENCES rfq_response(response_id), selection_no TEXT, error_json TEXT, processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (company,site,document_type,external_ref),
  CHECK ((status='accepted' AND error_json IS NULL AND (quote_id IS NOT NULL) = (document_type='quote') AND (selection_no IS NOT NULL) = (document_type='selection'))
      OR (status='rejected' AND quote_id IS NULL AND selection_no IS NULL AND error_json IS NOT NULL))
) STRICT;
