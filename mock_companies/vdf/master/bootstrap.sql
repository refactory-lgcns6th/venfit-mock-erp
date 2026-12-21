-- 빈 ERP 에도 있어야 하는 행: 회사, 본사, 관리자 계정(비밀번호 Demo!2026, 첫 로그인 뒤 바꾼다), 기본 단위. 나머지는 관리자가 화면이나 /admin API로 등록한다.
INSERT INTO company VALUES ('C01','VDF디스플레이','KRW');
INSERT INTO plant(company_id,code,name,ship_to) VALUES ('C01','HQ','본사','본사 관리동');
INSERT INTO department VALUES ('C01','HQ','ADM','관리팀');
INSERT INTO member(company_id,plant_code,login,dept_code,role,name,password_hash) VALUES ('C01','HQ','admin','ADM','admin','관리자','pbkdf2_sha256$600000$c2c529ce6148018a7488bc4eeeedb835$338bc0da2cf7a09e238fb76789cf4e99a51d4f28059dc66772d1f1094cf586ef');
INSERT INTO uom VALUES ('EA','개');
