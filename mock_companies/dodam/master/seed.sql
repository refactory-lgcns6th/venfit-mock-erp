-- 가상 데이터. 실제 회사·거래처와 관계없음. 사업자번호는 형식만 흉내 낸 가짜 값.
INSERT INTO site VALUES ('D01','IC','인천 1공장'),('D01','AS','안성 2공장');
INSERT INTO employee VALUES
 ('D01','E1001','정생산','생산팀'),('D01','E2001','윤구매','구매팀'),('D01','E2002','오승인','구매팀'),
 ('D01','E3001','서자재','자재팀'),('D01','E3002','남품질','품질팀'),('D01','E9001','안구매','안성 구매팀');
INSERT INTO site_permission VALUES
 ('D01','IC','E1001','PUR_REQ','create'),('D01','IC','E1001','PUR_REQ','read'),('D01','IC','E1001','MST','read'),
 ('D01','IC','E2001','PUR_REQ','read'),('D01','IC','E2001','PUR_REQ','create'),('D01','IC','E2001','PUR_ORD','create'),('D01','IC','E2001','PUR_ORD','read'),
 ('D01','IC','E2001','PUR_ORD','close'),('D01','IC','E2001','PRC_FIX','create'),('D01','IC','E2001','PRC_FIX','read'),('D01','IC','E2001','MST','read'),('D01','IC','E2001','RCV','read'),
 ('D01','IC','E2002','PUR_REQ','read'),('D01','IC','E2002','PUR_REQ','approve'),('D01','IC','E2002','PUR_REQ','close'),('D01','IC','E2002','PUR_ORD','read'),
 ('D01','IC','E3001','RCV','create'),('D01','IC','E3001','RCV','read'),('D01','IC','E3001','RCV','post'),('D01','IC','E3001','PUR_ORD','read'),
 ('D01','IC','E3002','QC','create'),('D01','IC','E3002','RCV','read'),
 ('D01','AS','E9001','PUR_REQ','read'),('D01','AS','E9001','PUR_ORD','create'),('D01','AS','E9001','PUR_ORD','read'),('D01','AS','E9001','MST','read');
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
INSERT INTO employee VALUES
 ('D01','E1002','한생산','생산팀'),
 ('D01','E9002','배요청','안성 생산팀'),
 ('D01','E9003','문승인','안성 구매팀'),
 ('D01','E9004','탁자재','안성 자재팀');
INSERT INTO site_permission VALUES
 ('D01','IC','E1002','PUR_REQ','create'),
 ('D01','IC','E1002','PUR_REQ','read'),
 ('D01','IC','E1002','MST','read'),
 ('D01','IC','E3002','PUR_ORD','read'),
 ('D01','IC','E0001','MST','read'),
 ('D01','IC','E0001','MST','manage'),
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

-- 포장 단위·입수량과 거래처 사용여부(2026-12-08, 수행계획서 v1.0 §3.4). V470 은 거래를 멈춘 거래처(단가·발주 없음).
UPDATE item SET pack_uom_code='BX', pack_qty_milli=50000 WHERE company_code='D01' AND item_code='FG-50';
UPDATE item SET pack_uom_code='BX', pack_qty_milli=20000 WHERE company_code='D01' AND item_code='CL-50';
UPDATE item SET pack_uom_code='BX', pack_qty_milli=100000 WHERE company_code='D01' AND item_code='GSK-TR-25';
UPDATE vendor SET use_yn='N' WHERE company_code='D01' AND vendor_code='V470';
