-- 빈 ERP 에도 있어야 하는 행: 본사 사업장과 관리자 사번(기준정보 관리 권한, 비밀번호 Demo!2026, 첫 로그인 뒤 바꾼다). 나머지는 관리자가 화면이나 /admin API로 등록한다.
INSERT INTO site(company_code,site_code,name) VALUES ('D01','HQ','본사');
INSERT INTO employee(company_code,employee_id,name,dept,password_hash) VALUES ('D01','E0001','관리자','전산팀','pbkdf2_sha256$600000$8a7d055859b96338c51acbea9de252a7$a363aabcee5054727531ff3157f5c68baf46374417427d6547e3b2254854f3f1');
INSERT INTO site_permission VALUES ('D01','HQ','E0001','MST','read'),('D01','HQ','E0001','MST','manage');
