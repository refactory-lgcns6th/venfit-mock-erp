CREATE TABLE company (id TEXT PRIMARY KEY, name TEXT NOT NULL, base_currency TEXT NOT NULL CHECK(length(base_currency)=3)) STRICT;
CREATE TABLE plant (company_id TEXT NOT NULL REFERENCES company(id), code TEXT NOT NULL, name TEXT NOT NULL, ship_to TEXT NOT NULL, purchasing_dept TEXT NOT NULL DEFAULT 'PUR', PRIMARY KEY(company_id,code)) STRICT;
CREATE TABLE department (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, PRIMARY KEY(company_id,plant_code,code), FOREIGN KEY(company_id,plant_code) REFERENCES plant(company_id,code)) STRICT;
CREATE TABLE member (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, login TEXT NOT NULL, dept_code TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('requester','buyer','approver','admin')), name TEXT NOT NULL DEFAULT '', PRIMARY KEY(company_id,plant_code,login), FOREIGN KEY(company_id,plant_code,dept_code) REFERENCES department(company_id,plant_code,code)) STRICT;
INSERT INTO company VALUES ('C01','VDF디스플레이','KRW');
INSERT INTO plant(company_id,code,name,ship_to) VALUES ('C01','IC','인천','인천 물류센터');
INSERT INTO department VALUES ('C01','IC','PUR','구매팀');
INSERT INTO member VALUES ('C01','IC','park','PUR','buyer','박구매');
PRAGMA user_version=1;
