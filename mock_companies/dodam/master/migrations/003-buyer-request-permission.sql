DELETE FROM site_permission
WHERE company_code='D01' AND employee_id IN ('E2001','E9001')
  AND menu_code='PUR_REQ' AND action_code='create';

-- 002 스키마로 새로 만든 시연 DB에는 구매 담당의 청구품의 조회 권한이 빠져 있었다.
INSERT OR IGNORE INTO site_permission
SELECT company_code, site_code, employee_id, 'PUR_REQ', 'read'
FROM site_permission
WHERE company_code='D01' AND ((site_code='IC' AND employee_id='E2001') OR (site_code='AS' AND employee_id='E9001'))
  AND menu_code='PUR_ORD' AND action_code='create';
