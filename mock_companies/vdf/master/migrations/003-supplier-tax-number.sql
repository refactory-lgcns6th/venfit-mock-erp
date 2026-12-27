ALTER TABLE supplier ADD COLUMN tax_number TEXT CHECK(length(tax_number)=10 AND tax_number NOT GLOB '*[^0-9]*');
