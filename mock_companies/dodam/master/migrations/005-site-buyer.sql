-- 사업장의 담당 구매자. 옛 시연 DB 는 사원이 있는 시연 사업장만 채운다.
ALTER TABLE site ADD COLUMN buyer_emp_no TEXT;
UPDATE site SET buyer_emp_no=CASE site_code WHEN 'IC' THEN 'E2001' ELSE 'E9001' END
WHERE company_code='D01' AND EXISTS (SELECT 1 FROM employee e WHERE e.company_code=site.company_code
  AND e.employee_id=CASE site.site_code WHEN 'IC' THEN 'E2001' WHEN 'AS' THEN 'E9001' END);
