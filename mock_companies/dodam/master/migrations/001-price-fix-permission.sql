-- 추천견적(QT_IN) 권한 폐지(2026-12-20). QT_IN 은 다른 메뉴로 옮기지 않고 지운다.
-- 단가확정(PRC_FIX) 작성·조회는 그 사업장에서 이미 견적요청(RFQ) 작성 권한이 있는 구매 담당에게만 준다. QT_IN 만 가진 사번에는 새 권한을 주지 않는다.
INSERT OR IGNORE INTO site_permission
SELECT p.company_code, p.site_code, p.employee_id, 'PRC_FIX', a.action_code
FROM site_permission p CROSS JOIN (SELECT 'create' AS action_code UNION ALL SELECT 'read') a
WHERE p.menu_code = 'RFQ' AND p.action_code = 'create';
DELETE FROM site_permission WHERE menu_code = 'QT_IN';
