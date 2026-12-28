-- 사업장의 담당 구매자. 옛 시연 DB 는 계정이 있는 시연 사업장만 채운다.
ALTER TABLE plant ADD COLUMN buyer TEXT;
UPDATE plant SET buyer=CASE code WHEN 'IC' THEN 'P20101' WHEN 'PT' THEN 'P30101' ELSE 'P10031' END
WHERE company_id='C01' AND EXISTS (SELECT 1 FROM member m WHERE m.company_id=plant.company_id AND m.plant_code=plant.code
  AND m.login=CASE plant.code WHEN 'IC' THEN 'P20101' WHEN 'PT' THEN 'P30101' WHEN 'AS' THEN 'P10031' END);
