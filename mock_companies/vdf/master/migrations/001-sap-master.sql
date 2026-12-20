ALTER TABLE item ADD COLUMN purchase_uom_code TEXT REFERENCES uom(code);
CREATE TABLE supplier_purchasing_org (
  company_id TEXT NOT NULL, vendor TEXT NOT NULL, purchasing_org TEXT NOT NULL,
  blocked INTEGER NOT NULL CHECK(blocked IN (0,1)),
  PRIMARY KEY(company_id, vendor, purchasing_org),
  FOREIGN KEY(company_id, vendor) REFERENCES supplier(company_id, code)
) STRICT;
