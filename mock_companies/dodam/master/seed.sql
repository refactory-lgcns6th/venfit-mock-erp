-- 가상 데이터. 실제 회사·거래처와 관계없음. 사업자번호는 형식만 흉내 낸 가짜 값.
INSERT INTO site VALUES ('D01','IC','인천 1공장'),('D01','AS','안성 2공장');
INSERT INTO employee(company_code,employee_id,name,dept) VALUES
 ('D01','E1001','정생산','생산팀'),('D01','E2001','윤구매','구매팀'),('D01','E2002','오승인','구매팀'),
 ('D01','E3001','서자재','자재팀'),('D01','E3002','남품질','품질팀'),('D01','E9001','안구매','안성 구매팀');
INSERT INTO site_permission VALUES
 ('D01','IC','E1001','PUR_REQ','create'),('D01','IC','E1001','PUR_REQ','read'),('D01','IC','E1001','MST','read'),
 ('D01','IC','E2001','PUR_REQ','read'),('D01','IC','E2001','PUR_ORD','create'),('D01','IC','E2001','PUR_ORD','read'),
 ('D01','IC','E2001','PUR_ORD','close'),('D01','IC','E2001','PRC_FIX','create'),('D01','IC','E2001','PRC_FIX','read'),('D01','IC','E2001','MST','read'),('D01','IC','E2001','RCV','read'),
 ('D01','IC','E2002','PUR_REQ','read'),('D01','IC','E2002','PUR_REQ','approve'),('D01','IC','E2002','PUR_REQ','close'),('D01','IC','E2002','PUR_ORD','read'),
 ('D01','IC','E3001','RCV','create'),('D01','IC','E3001','RCV','read'),('D01','IC','E3001','RCV','post'),('D01','IC','E3001','PUR_ORD','read'),
 ('D01','IC','E3002','QC','create'),('D01','IC','E3002','RCV','read'),
 ('D01','AS','E9001','PUR_REQ','read'),('D01','AS','E9001','PUR_ORD','create'),('D01','AS','E9001','PUR_ORD','read'),('D01','AS','E9001','PUR_ORD','close'),('D01','AS','E9001','MST','read');
INSERT INTO item(company_code,item_code,name,spec,uom_code) VALUES
 ('D01','SV-50','위생 버터플라이 밸브','50A, SUS316L, 클램프형','EA'),
 ('D01','FG-50','페룰 가스켓','50A, EPDM','EA'),
 ('D01','CL-50','헤룰 클램프','50A, SUS304','EA');
INSERT INTO vendor(company_code,vendor_code,name,biz_no) VALUES ('D01','V100','한맥위생','000-00-00001'),('D01','V200','청솔기계','000-00-00002');
INSERT INTO item_price_version VALUES
 ('D01','P-SV50-STD','SV-50',NULL,'KRW',98000,'2026-01-01',NULL),
 ('D01','P-SV50-V100-25','SV-50','V100','KRW',90000,'2025-01-01','2026-01-01'),
 ('D01','P-SV50-V100','SV-50','V100','KRW',95000,'2026-01-01',NULL),
 ('D01','P-SV50-V200','SV-50','V200','KRW',99000,'2026-01-01',NULL),
 ('D01','P-FG50-STD','FG-50',NULL,'KRW',1500,'2026-01-01',NULL),
 ('D01','P-FG50-V100','FG-50','V100','KRW',1400,'2026-01-01',NULL);
-- 인천: 입고의뢰 없이 바로 입고, 검사 필수 / 안성: 입고의뢰 필수, 검사 생략
INSERT INTO purchase_stage_policy VALUES ('D01','IC',1,0,1),('D01','AS',1,1,0);

-- ===== 시연 데이터 추가분: 목록마다 20건 안팎 =====
-- E1002는 기존 청구품의의 작성자 정보로만 남긴다.
INSERT INTO employee(company_code,employee_id,name,dept) VALUES
 ('D01','E1002','한생산','생산팀'),
 ('D01','E9002','배요청','안성 생산팀'),
 ('D01','E9003','문승인','안성 구매팀'),
 ('D01','E9004','탁자재','안성 자재팀'),
 ('D01','E0002','인천 관리자','전산팀'),
 ('D01','E0003','안성 관리자','전산팀'),
 ('D01','E0900','연동조회','전산팀');
INSERT INTO site_permission VALUES
 ('D01','IC','E0002','MST','read'),
 ('D01','IC','E0002','MST','manage'),
 ('D01','AS','E0003','MST','read'),
 ('D01','AS','E0003','MST','manage'),
 ('D01','AS','E9002','PUR_REQ','create'),
 ('D01','AS','E9002','PUR_REQ','read'),
 ('D01','AS','E9002','MST','read'),
 ('D01','AS','E9003','PUR_REQ','read'),
 ('D01','AS','E9003','PUR_REQ','approve'),
 ('D01','AS','E9003','PUR_REQ','close'),
 ('D01','AS','E9003','PUR_ORD','read'),
 ('D01','AS','E9004','RCV','create'),
 ('D01','AS','E9004','RCV','read'),
 ('D01','AS','E9004','RCV','post'),
 ('D01','AS','E9004','PUR_ORD','read'),
 ('D01','AS','E9001','PRC_FIX','create'),
 ('D01','AS','E9001','PRC_FIX','read'),
 ('D01','AS','E9001','RCV','read');
INSERT INTO item(company_code,item_code,name,spec,uom_code) VALUES
 ('D01','PK-FILM-500','포장 필름','PE, 500mm x 1000m','RL'),
 ('D01','BOX-A4','골판지 박스','A형, 400x300x250','EA'),
 ('D01','LBL-100','라벨 용지','100x70mm, 1000매','RL'),
 ('D01','GLV-NIT-M','니트릴 장갑','M, 100매','BX'),
 ('D01','CAP-HAIR','위생모','부직포, 100매','BX'),
 ('D01','SAN-ALC70','소독용 에탄올','70%, 18L','EA'),
 ('D01','DET-CIP','CIP 세척제','알칼리, 20kg','EA'),
 ('D01','FLT-BAG-5','백 필터','5㎛, PP','EA'),
 ('D01','HOSE-FD-25','식품용 호스','25mm, 20m','EA'),
 ('D01','GSK-TR-25','트라이클램프 가스켓','25A, 실리콘','EA'),
 ('D01','PMP-SEAL','펌프 메커니컬 씰','25mm, SiC','EA'),
 ('D01','THM-DGT','디지털 온도계','-50~300℃, 탐침형','EA'),
 ('D01','BRG-6204','베어링','6204ZZ','EA'),
 ('D01','CBL-TIE','케이블 타이','200mm, 1000개','BX'),
 ('D01','OIL-H1','식품용 윤활유','H1 등급, 400g','EA'),
 ('D01','SCALE-30','전자저울','30kg, 1g','EA'),
 ('D01','TRAY-SUS','스테인리스 트레이','600x400','EA');
INSERT INTO vendor(company_code,vendor_code,name,biz_no) VALUES
 ('D01','V300','동해포장','000-00-00301'),
 ('D01','V310','새솔패키지','000-00-00302'),
 ('D01','V320','라벨원','000-00-00303'),
 ('D01','V330','위생물산','000-00-00304'),
 ('D01','V340','클린케어','000-00-00305'),
 ('D01','V350','바른화학','000-00-00306'),
 ('D01','V360','세정테크','000-00-00307'),
 ('D01','V370','필터원','000-00-00308'),
 ('D01','V380','한길호스','000-00-00309'),
 ('D01','V390','위생부품','000-00-00310'),
 ('D01','V400','씰마스터','000-00-00311'),
 ('D01','V410','계측나라','000-00-00312'),
 ('D01','V420','베어링월드','000-00-00313'),
 ('D01','V430','정리상사','000-00-00314'),
 ('D01','V440','푸드윤활','000-00-00315'),
 ('D01','V450','대한저울','000-00-00316'),
 ('D01','V460','스텐코리아','000-00-00317'),
 ('D01','V470','종합위생','000-00-00318');
INSERT INTO item_price_version VALUES
 ('D01','P-PK-FILM-500-STD','PK-FILM-500',NULL,'KRW',86000,'2026-01-01',NULL),
 ('D01','P-PK-FILM-500-V300','PK-FILM-500','V300','KRW',81700,'2026-01-01',NULL),
 ('D01','P-BOX-A4-STD','BOX-A4',NULL,'KRW',900,'2026-01-01',NULL),
 ('D01','P-BOX-A4-V310','BOX-A4','V310','KRW',855,'2026-01-01',NULL),
 ('D01','P-LBL-100-STD','LBL-100',NULL,'KRW',14000,'2026-01-01',NULL),
 ('D01','P-LBL-100-V320','LBL-100','V320','KRW',13300,'2026-01-01',NULL),
 ('D01','P-GLV-NIT-M-STD','GLV-NIT-M',NULL,'KRW',11500,'2026-01-01',NULL),
 ('D01','P-GLV-NIT-M-V330','GLV-NIT-M','V330','KRW',10925,'2026-01-01',NULL),
 ('D01','P-CAP-HAIR-STD','CAP-HAIR',NULL,'KRW',6000,'2026-01-01',NULL),
 ('D01','P-CAP-HAIR-V340','CAP-HAIR','V340','KRW',5700,'2026-01-01',NULL),
 ('D01','P-SAN-ALC70-STD','SAN-ALC70',NULL,'KRW',52000,'2026-01-01',NULL),
 ('D01','P-SAN-ALC70-V350','SAN-ALC70','V350','KRW',49400,'2026-01-01',NULL),
 ('D01','P-DET-CIP-STD','DET-CIP',NULL,'KRW',74000,'2026-01-01',NULL),
 ('D01','P-DET-CIP-V360','DET-CIP','V360','KRW',70300,'2026-01-01',NULL),
 ('D01','P-FLT-BAG-5-STD','FLT-BAG-5',NULL,'KRW',9500,'2026-01-01',NULL),
 ('D01','P-FLT-BAG-5-V370','FLT-BAG-5','V370','KRW',9025,'2026-01-01',NULL),
 ('D01','P-HOSE-FD-25-STD','HOSE-FD-25',NULL,'KRW',135000,'2026-01-01',NULL),
 ('D01','P-HOSE-FD-25-V380','HOSE-FD-25','V380','KRW',128250,'2026-01-01',NULL),
 ('D01','P-GSK-TR-25-STD','GSK-TR-25',NULL,'KRW',1800,'2026-01-01',NULL),
 ('D01','P-GSK-TR-25-V390','GSK-TR-25','V390','KRW',1710,'2026-01-01',NULL),
 ('D01','P-PMP-SEAL-STD','PMP-SEAL',NULL,'KRW',165000,'2026-01-01',NULL),
 ('D01','P-PMP-SEAL-V400','PMP-SEAL','V400','KRW',156750,'2026-01-01',NULL),
 ('D01','P-THM-DGT-STD','THM-DGT',NULL,'KRW',38000,'2026-01-01',NULL),
 ('D01','P-THM-DGT-V410','THM-DGT','V410','KRW',36100,'2026-01-01',NULL),
 ('D01','P-BRG-6204-STD','BRG-6204',NULL,'KRW',6800,'2026-01-01',NULL),
 ('D01','P-BRG-6204-V420','BRG-6204','V420','KRW',6460,'2026-01-01',NULL),
 ('D01','P-CBL-TIE-STD','CBL-TIE',NULL,'KRW',8800,'2026-01-01',NULL),
 ('D01','P-CBL-TIE-V430','CBL-TIE','V430','KRW',8360,'2026-01-01',NULL),
 ('D01','P-OIL-H1-STD','OIL-H1',NULL,'KRW',23000,'2026-01-01',NULL),
 ('D01','P-OIL-H1-V440','OIL-H1','V440','KRW',21850,'2026-01-01',NULL),
 ('D01','P-SCALE-30-STD','SCALE-30',NULL,'KRW',210000,'2026-01-01',NULL),
 ('D01','P-SCALE-30-V450','SCALE-30','V450','KRW',199500,'2026-01-01',NULL),
 ('D01','P-TRAY-SUS-STD','TRAY-SUS',NULL,'KRW',47000,'2026-01-01',NULL),
 ('D01','P-TRAY-SUS-V460','TRAY-SUS','V460','KRW',44650,'2026-01-01',NULL);

-- 견적요청서(RFQ) 메뉴: 구매 담당은 작성·조회, 결재권자는 조회 (2026-12-07)
INSERT INTO site_permission VALUES
 ('D01','IC','E2001','RFQ','create'),('D01','IC','E2001','RFQ','read'),('D01','IC','E2002','RFQ','read'),
 ('D01','AS','E9001','RFQ','create'),('D01','AS','E9001','RFQ','read'),('D01','AS','E9003','RFQ','read');

INSERT INTO site_permission
SELECT company_code, site_code, 'E0900', menu, 'read' FROM site
CROSS JOIN (SELECT 'PUR_REQ' AS menu UNION ALL SELECT 'PUR_ORD' UNION ALL SELECT 'RFQ'
            UNION ALL SELECT 'PRC_FIX' UNION ALL SELECT 'RCV' UNION ALL SELECT 'QC' UNION ALL SELECT 'MST')
WHERE company_code='D01';

-- 포장 단위·입수량과 거래처 사용여부(2026-12-08, 수행계획서 v1.0 §3.4). V470 은 거래를 멈춘 거래처(단가·발주 없음).
UPDATE item SET pack_uom_code='BX', pack_qty_milli=50000 WHERE company_code='D01' AND item_code='FG-50';
UPDATE item SET pack_uom_code='BX', pack_qty_milli=20000 WHERE company_code='D01' AND item_code='CL-50';
UPDATE item SET pack_uom_code='BX', pack_qty_milli=100000 WHERE company_code='D01' AND item_code='GSK-TR-25';
UPDATE vendor SET use_yn='N' WHERE company_code='D01' AND vendor_code='V470';

UPDATE employee SET password_hash=CASE employee_id
 WHEN 'E0001' THEN 'pbkdf2_sha256$600000$8a7d055859b96338c51acbea9de252a7$a363aabcee5054727531ff3157f5c68baf46374417427d6547e3b2254854f3f1'
 WHEN 'E0002' THEN 'pbkdf2_sha256$600000$049a05a11a2b3507b0d5b53b8d5f34ee$43b44621586a4d4b9f9fd2d4dbff4b833576fb2d088dbd2d4662174471bf2de6'
 WHEN 'E0003' THEN 'pbkdf2_sha256$600000$e4e6246cdef7f5dd596a34739f4a6ed8$b3c20c4469de354873d357cfb40c90c7cb4f4ec845253eb9725f74e58da66e73'
 WHEN 'E1001' THEN 'pbkdf2_sha256$600000$4c656779079185ea7000068607c1c808$1295db8a7d5aa1f67d1b70c0a0c2505faac9cf465ffe9a671bb6b2126cc27111'
 WHEN 'E2001' THEN 'pbkdf2_sha256$600000$7a8e563f8ca276843b2ac3735b11fa78$b42485e5448f2a91c0482533a0582927aad08ad68c96e8a8cae0a3645f15bddb'
 WHEN 'E2002' THEN 'pbkdf2_sha256$600000$ddfbff8d4f8970719bc641414a990c80$0d42c348eca6d5fd9b50c3285766cd9fcc59f9902d6c733e745031629ae1fa1c'
 WHEN 'E3001' THEN 'pbkdf2_sha256$600000$75cdd80ff39706a232836b8204180481$d710fc64b57e0b407edf6b6b8ef86304d2a18546a563365e927735b731a3cf26'
 WHEN 'E3002' THEN 'pbkdf2_sha256$600000$d24a2e09d585729824e5074836bdb1df$37323891ec23b66c4a38922c85e2f46ce5df4a5b666e55a475e7edf694becad3'
 WHEN 'E9001' THEN 'pbkdf2_sha256$600000$1e262ce0c93ebaf1e61b77b272062206$babfd645a2c4fedeb44fb57886547a07a996207dae5aa09e42ea19bdda132343'
 WHEN 'E9002' THEN 'pbkdf2_sha256$600000$f079ee4aa1978af8ec3b6f47cfdfcadd$4511766585a53903b50e7448e1e287383ae895d0ef9217cd23f3f039ecdb15b4'
 WHEN 'E9003' THEN 'pbkdf2_sha256$600000$dbb7b97c9c15790e50610d30ae76e4c3$9223a5f0de07abe26f7bc288a74fccb36330e0744a1bcf5426c74f5f63345c3c'
 WHEN 'E9004' THEN 'pbkdf2_sha256$600000$478f7ba96fec505e8c4d7ea391593cf7$94ba1d94cd912c93034e3c44db3bc18101d538e9a773b7739cdcc75af2f83c1b'
 END WHERE company_code='D01';

UPDATE employee SET api_key_version=1,
 api_key_hash='pbkdf2_sha256$600000$257467d2c36d901c6ec2503edf118a08$f78c4c84fba1ea85e397ce25dd8fd1aeefa58afd473a328722d51f3385f92754'
WHERE company_code='D01' AND employee_id='E0900';

-- ===== 아래는 dodam/make_seed.py 생성분이다. 직접 고치지 말고 생성기를 고쳐 다시 만든다 =====
INSERT INTO item(company_code,item_code,name,spec,uom_code,pack_uom_code,pack_qty_milli) VALUES
 ('D01','PK-POUCH-1K','스탠딩 지퍼 파우치','PET/AL/PE, 1kg용, 4도 인쇄','EA','BX',500000),
 ('D01','PK-TRAY-PP','PP 실링 용기','PP, 180x130x40mm, 1구','EA','BX',1000000),
 ('D01','PK-LID-FILM','실링 리드 필름','PET/CPP, 폭 190mm x 500m','RL',NULL,NULL),
 ('D01','PK-SHRINK','수축 필름','POF 15㎛, 폭 450mm x 1,500m','RL',NULL,NULL),
 ('D01','PK-TAPE-OPP','OPP 박스 테이프','48mm x 100m, 투명','RL','BX',50000),
 ('D01','BOX-B5','골판지 박스 B형','B골, 350x250x200mm, 1도 인쇄','EA',NULL,NULL),
 ('D01','LBL-THERM','감열 라벨','60x40mm, 1,000매, 지관 40mm','RL','BX',20000),
 ('D01','RBN-WAX','열전사 리본','왁스, 110mm x 300m','RL','BX',10000),
 ('D01','SAN-CL200','차아염소산나트륨','12%, 20kg, 식품첨가물용','EA',NULL,NULL),
 ('D01','SAN-QUAT','4급 암모늄 소독제','식품 접촉면용, 4L','EA','BX',4000),
 ('D01','DET-ACID','CIP 산세척제','질산계, 20kg','EA',NULL,NULL),
 ('D01','GLV-NIT-L','니트릴 장갑','L, 100매, 파우더프리, 청색','BX',NULL,NULL),
 ('D01','APR-PE','일회용 위생 앞치마','PE, 흰색, 100매','BX',NULL,NULL),
 ('D01','MSK-3PLY','위생 마스크','3겹, 50매','BX',NULL,NULL),
 ('D01','BOOT-WH','위생 장화','PVC, 흰색, 270mm, 미끄럼 방지','EA',NULL,NULL),
 ('D01','BRUSH-HC','HACCP 색상 브러시','PP모, 청색, 손잡이 일체형','EA',NULL,NULL),
 ('D01','FLT-CART-1','카트리지 필터','1㎛, 10인치, PP 멜트블로운','EA','BX',25000),
 ('D01','GSK-TR-50','트라이클램프 가스켓','50A, EPDM','EA','BX',100000),
 ('D01','PMP-IMP','위생 펌프 임펠러','SUS316L, 2HP 원심 펌프용','EA',NULL,NULL),
 ('D01','CHN-CONV','컨베이어 체인','SUS304, 피치 38.1mm, 3m','EA',NULL,NULL),
 ('D01','TP-METAL','금속검출기 테스트피스','Fe 1.5mm·SUS 2.5mm, 세트','SET',NULL,NULL),
 ('D01','PH-BUF','pH 표준 완충액','pH 4·7·10, 500mL, 세트','SET',NULL,NULL);

-- 공통 단가는 주 거래처 단가의 5% 위. 리드타임은 견적 응답(rfq_response_line.lead_days)에 있다.
INSERT INTO item_price_version(company_code,price_id,item_code,vendor_code,currency,unit_price_minor,valid_from) VALUES
 ('D01','P-PK-POUCH-1K-STD','PK-POUCH-1K',NULL,'KRW',194,'2026-01-01'),
 ('D01','P-PK-POUCH-1K-V300','PK-POUCH-1K','V300','KRW',185,'2026-01-01'),
 ('D01','P-PK-POUCH-1K-V310','PK-POUCH-1K','V310','KRW',192,'2026-01-01'),
 ('D01','P-PK-TRAY-PP-STD','PK-TRAY-PP',NULL,'KRW',101,'2026-01-01'),
 ('D01','P-PK-TRAY-PP-V310','PK-TRAY-PP','V310','KRW',96,'2026-01-01'),
 ('D01','P-PK-TRAY-PP-V300','PK-TRAY-PP','V300','KRW',99,'2026-01-01'),
 ('D01','P-PK-LID-FILM-STD','PK-LID-FILM',NULL,'KRW',102900,'2026-01-01'),
 ('D01','P-PK-LID-FILM-V300','PK-LID-FILM','V300','KRW',98000,'2026-01-01'),
 ('D01','P-PK-LID-FILM-V310','PK-LID-FILM','V310','KRW',101500,'2026-01-01'),
 ('D01','P-PK-SHRINK-STD','PK-SHRINK',NULL,'KRW',75600,'2026-01-01'),
 ('D01','P-PK-SHRINK-V310','PK-SHRINK','V310','KRW',72000,'2026-01-01'),
 ('D01','P-PK-SHRINK-V300','PK-SHRINK','V300','KRW',74500,'2026-01-01'),
 ('D01','P-PK-TAPE-OPP-STD','PK-TAPE-OPP',NULL,'KRW',1418,'2026-01-01'),
 ('D01','P-PK-TAPE-OPP-V430','PK-TAPE-OPP','V430','KRW',1350,'2026-01-01'),
 ('D01','P-PK-TAPE-OPP-V310','PK-TAPE-OPP','V310','KRW',1420,'2026-01-01'),
 ('D01','P-BOX-B5-STD','BOX-B5',NULL,'KRW',651,'2026-01-01'),
 ('D01','P-BOX-B5-V310','BOX-B5','V310','KRW',620,'2026-01-01'),
 ('D01','P-BOX-B5-V300','BOX-B5','V300','KRW',645,'2026-01-01'),
 ('D01','P-LBL-THERM-STD','LBL-THERM',NULL,'KRW',5040,'2026-01-01'),
 ('D01','P-LBL-THERM-V320','LBL-THERM','V320','KRW',4800,'2026-01-01'),
 ('D01','P-LBL-THERM-V430','LBL-THERM','V430','KRW',5050,'2026-01-01'),
 ('D01','P-RBN-WAX-STD','RBN-WAX',NULL,'KRW',10290,'2026-01-01'),
 ('D01','P-RBN-WAX-V320','RBN-WAX','V320','KRW',9800,'2026-01-01'),
 ('D01','P-SAN-CL200-STD','SAN-CL200',NULL,'KRW',29925,'2026-01-01'),
 ('D01','P-SAN-CL200-V350','SAN-CL200','V350','KRW',28500,'2026-01-01'),
 ('D01','P-SAN-CL200-V360','SAN-CL200','V360','KRW',29800,'2026-01-01'),
 ('D01','P-SAN-QUAT-STD','SAN-QUAT',NULL,'KRW',33600,'2026-01-01'),
 ('D01','P-SAN-QUAT-V350','SAN-QUAT','V350','KRW',32000,'2026-01-01'),
 ('D01','P-SAN-QUAT-V340','SAN-QUAT','V340','KRW',33500,'2026-01-01'),
 ('D01','P-DET-ACID-STD','DET-ACID',NULL,'KRW',85050,'2026-01-01'),
 ('D01','P-DET-ACID-V360','DET-ACID','V360','KRW',81000,'2026-01-01'),
 ('D01','P-DET-ACID-V350','DET-ACID','V350','KRW',83500,'2026-01-01'),
 ('D01','P-GLV-NIT-L-STD','GLV-NIT-L',NULL,'KRW',11471,'2026-01-01'),
 ('D01','P-GLV-NIT-L-V330','GLV-NIT-L','V330','KRW',10925,'2026-01-01'),
 ('D01','P-GLV-NIT-L-V340','GLV-NIT-L','V340','KRW',11300,'2026-01-01'),
 ('D01','P-APR-PE-STD','APR-PE',NULL,'KRW',8190,'2026-01-01'),
 ('D01','P-APR-PE-V340','APR-PE','V340','KRW',7800,'2026-01-01'),
 ('D01','P-APR-PE-V330','APR-PE','V330','KRW',8100,'2026-01-01'),
 ('D01','P-MSK-3PLY-STD','MSK-3PLY',NULL,'KRW',4410,'2026-01-01'),
 ('D01','P-MSK-3PLY-V340','MSK-3PLY','V340','KRW',4200,'2026-01-01'),
 ('D01','P-MSK-3PLY-V330','MSK-3PLY','V330','KRW',4350,'2026-01-01'),
 ('D01','P-BOOT-WH-STD','BOOT-WH',NULL,'KRW',19425,'2026-01-01'),
 ('D01','P-BOOT-WH-V330','BOOT-WH','V330','KRW',18500,'2026-01-01'),
 ('D01','P-BRUSH-HC-STD','BRUSH-HC',NULL,'KRW',6720,'2026-01-01'),
 ('D01','P-BRUSH-HC-V340','BRUSH-HC','V340','KRW',6400,'2026-01-01'),
 ('D01','P-BRUSH-HC-V330','BRUSH-HC','V330','KRW',6700,'2026-01-01'),
 ('D01','P-FLT-CART-1-STD','FLT-CART-1',NULL,'KRW',5460,'2026-01-01'),
 ('D01','P-FLT-CART-1-V370','FLT-CART-1','V370','KRW',5200,'2026-01-01'),
 ('D01','P-FLT-CART-1-V390','FLT-CART-1','V390','KRW',5450,'2026-01-01'),
 ('D01','P-GSK-TR-50-STD','GSK-TR-50',NULL,'KRW',2205,'2026-01-01'),
 ('D01','P-GSK-TR-50-V390','GSK-TR-50','V390','KRW',2100,'2026-01-01'),
 ('D01','P-GSK-TR-50-V400','GSK-TR-50','V400','KRW',2200,'2026-01-01'),
 ('D01','P-PMP-IMP-STD','PMP-IMP',NULL,'KRW',404250,'2026-01-01'),
 ('D01','P-PMP-IMP-V400','PMP-IMP','V400','KRW',385000,'2026-01-01'),
 ('D01','P-PMP-IMP-V200','PMP-IMP','V200','KRW',398000,'2026-01-01'),
 ('D01','P-CHN-CONV-STD','CHN-CONV',NULL,'KRW',260400,'2026-01-01'),
 ('D01','P-CHN-CONV-V460','CHN-CONV','V460','KRW',248000,'2026-01-01'),
 ('D01','P-CHN-CONV-V200','CHN-CONV','V200','KRW',256000,'2026-01-01'),
 ('D01','P-TP-METAL-STD','TP-METAL',NULL,'KRW',71400,'2026-01-01'),
 ('D01','P-TP-METAL-V410','TP-METAL','V410','KRW',68000,'2026-01-01'),
 ('D01','P-PH-BUF-STD','PH-BUF',NULL,'KRW',44100,'2026-01-01'),
 ('D01','P-PH-BUF-V410','PH-BUF','V410','KRW',42000,'2026-01-01'),
 ('D01','P-PH-BUF-V350','PH-BUF','V350','KRW',43800,'2026-01-01');
