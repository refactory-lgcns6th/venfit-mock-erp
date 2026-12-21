CREATE TABLE member_new (company_id TEXT NOT NULL, plant_code TEXT NOT NULL, login TEXT NOT NULL, dept_code TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('requester','buyer','approver','admin','reader')), name TEXT NOT NULL DEFAULT '', password_hash TEXT, locked INTEGER NOT NULL DEFAULT 0 CHECK(locked IN (0,1)), PRIMARY KEY(company_id,plant_code,login), FOREIGN KEY(company_id,plant_code,dept_code) REFERENCES department(company_id,plant_code,code)) STRICT;
INSERT INTO member_new(company_id, plant_code, login, dept_code, role, name)
SELECT company_id, plant_code, login, dept_code, role, name FROM member;
DROP TABLE member;
ALTER TABLE member_new RENAME TO member;
CREATE UNIQUE INDEX member_login ON member(login);
CREATE TABLE oauth_grant (
  grant_id TEXT PRIMARY KEY, company TEXT NOT NULL, plant TEXT NOT NULL, login TEXT NOT NULL,
  client_id TEXT NOT NULL, scope TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, revoked_at TEXT,
  FOREIGN KEY(company, plant, login) REFERENCES member(company_id, plant_code, login)
) STRICT;
