-- 추천견적(QT_IN) 권한 폐지(2026-12-20): 견적 기록은 견적요청(RFQ), 단가확정은 PRC_FIX 로 옮긴다. 가진 행위는 그대로 둔다.
INSERT OR IGNORE INTO site_permission SELECT company_code, site_code, employee_id, 'RFQ', action_code FROM site_permission WHERE menu_code = 'QT_IN';
INSERT OR IGNORE INTO site_permission SELECT company_code, site_code, employee_id, 'PRC_FIX', action_code FROM site_permission WHERE menu_code = 'QT_IN';
DELETE FROM site_permission WHERE menu_code = 'QT_IN';
