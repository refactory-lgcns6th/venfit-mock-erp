-- VDF디스플레이(가상) 기준정보 서비스. plant.purchasing_dept = 그 사업장 구매요청의 구매 담당 조직(2차 승인 부서).
CREATE TABLE company (id TEXT PRIMARY KEY, name TEXT NOT NULL, base_currency TEXT NOT NULL CHECK(length(base_currency)=3)) STRICT;
CREATE TABLE plant (company_id TEXT NOT NULL REFERENCES company(id), code TEXT NOT NULL, name TEXT NOT NULL, ship_to TEXT NOT NULL, purchasing_dept TEXT NOT NULL DEFAULT 'PUR', PRIMARY KEY(company_id,code)) STRICT;
CREATE TABLE department (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, PRIMARY KEY(company_id,plant_code,code), FOREIGN KEY(company_id,plant_code) REFERENCES plant(company_id,code)) STRICT;
CREATE TABLE member (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, login TEXT NOT NULL, dept_code TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('requester','buyer','approver','admin','reader')), name TEXT NOT NULL DEFAULT '', password_hash TEXT, locked INTEGER NOT NULL DEFAULT 0 CHECK(locked IN (0,1)), PRIMARY KEY(company_id,plant_code,login), FOREIGN KEY(company_id,plant_code,dept_code) REFERENCES department(company_id,plant_code,code)) STRICT;
CREATE UNIQUE INDEX member_login ON member(login);
CREATE TABLE oauth_grant (
  grant_id TEXT PRIMARY KEY, company TEXT NOT NULL, plant TEXT NOT NULL, login TEXT NOT NULL,
  client_id TEXT NOT NULL, scope TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, revoked_at TEXT,
  FOREIGN KEY(company, plant, login) REFERENCES member(company_id, plant_code, login)
) STRICT;
CREATE TABLE supplier (company_id TEXT NOT NULL REFERENCES company(id), code TEXT NOT NULL, name TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)), tax_number TEXT CHECK(length(tax_number)=10 AND tax_number NOT GLOB '*[^0-9]*'), PRIMARY KEY(company_id,code)) STRICT;
CREATE TABLE contact (company_id TEXT NOT NULL, vendor TEXT NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, email TEXT NOT NULL CHECK(instr(email,'@')>1), PRIMARY KEY(company_id,vendor,code), FOREIGN KEY(company_id,vendor) REFERENCES supplier(company_id,code)) STRICT;
CREATE TABLE uom (code TEXT PRIMARY KEY, label_ko TEXT NOT NULL) STRICT;
-- 포장(2026-12-08): 1 포장 단위(pack_uom_code)에 기본 단위가 몇 개 들었나(pack_qty_milli). Odoo 제품 포장(packaging, 수량)과 같은 자리. 둘 다 비면 낱개.
CREATE TABLE item (company_id TEXT NOT NULL REFERENCES company(id), code TEXT NOT NULL, name TEXT NOT NULL, specification TEXT NOT NULL, uom_code TEXT NOT NULL REFERENCES uom(code), pack_uom_code TEXT REFERENCES uom(code), purchase_uom_code TEXT REFERENCES uom(code), pack_qty_milli INTEGER CHECK(pack_qty_milli>0), PRIMARY KEY(company_id,code), UNIQUE(company_id,code,uom_code), CHECK((pack_uom_code IS NULL)=(pack_qty_milli IS NULL))) STRICT;
CREATE TABLE supplier_price (company_id TEXT NOT NULL, vendor TEXT NOT NULL, item_code TEXT NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT, currency TEXT NOT NULL CHECK(length(currency)=3), unit_minor INTEGER NOT NULL CHECK(unit_minor>=0), minimum_qty_milli INTEGER NOT NULL CHECK(minimum_qty_milli>0), lead_days INTEGER NOT NULL CHECK(lead_days>=0), PRIMARY KEY(company_id,vendor,item_code,valid_from,currency,minimum_qty_milli), FOREIGN KEY(company_id,vendor) REFERENCES supplier(company_id,code), FOREIGN KEY(company_id,item_code) REFERENCES item(company_id,code), CHECK(valid_to IS NULL OR valid_to>=valid_from)) STRICT;
CREATE TABLE stock_hint (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, item_code TEXT NOT NULL, qty_milli INTEGER NOT NULL CHECK(qty_milli>=0), PRIMARY KEY(company_id,plant_code,item_code), FOREIGN KEY(company_id,plant_code) REFERENCES plant(company_id,code), FOREIGN KEY(company_id,item_code) REFERENCES item(company_id,code)) STRICT;
CREATE TABLE supplier_purchasing_org (
  company_id TEXT NOT NULL, vendor TEXT NOT NULL, purchasing_org TEXT NOT NULL,
  blocked INTEGER NOT NULL CHECK(blocked IN (0,1)),
  PRIMARY KEY(company_id, vendor, purchasing_org),
  FOREIGN KEY(company_id, vendor) REFERENCES supplier(company_id, code)
) STRICT;
