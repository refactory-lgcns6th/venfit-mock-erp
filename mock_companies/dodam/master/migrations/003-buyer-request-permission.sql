-- 옛 시연 DB의 구매 담당(E2001·E9001) 청구품의 등록 권한을 뺀다. 청구품의는 요청자가 등록한다.
DELETE FROM site_permission
WHERE company_code='D01' AND employee_id IN ('E2001','E9001')
  AND menu_code='PUR_REQ' AND action_code='create';
