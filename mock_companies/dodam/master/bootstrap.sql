-- 빈 ERP 에도 있어야 하는 행: 본사 사업장과 관리자 사번(기준정보 관리 권한). 나머지는 관리자가 화면이나 /admin API로 등록한다.
INSERT INTO site VALUES ('D01','HQ','본사');
INSERT INTO employee(company_code,employee_id,name,dept) VALUES ('D01','E0001','관리자','전산팀');
INSERT INTO site_permission VALUES ('D01','HQ','E0001','MST','read'),('D01','HQ','E0001','MST','manage');
