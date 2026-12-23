ALTER TABLE approval_request_line ADD COLUMN deleted_at TEXT;
ALTER TABLE approval_request_line ADD COLUMN deleted_by TEXT;
ALTER TABLE approval_request_line ADD COLUMN deletion_reason TEXT CHECK ((deleted_at IS NULL) = (deleted_by IS NULL) AND (deleted_at IS NULL) = (deletion_reason IS NULL));

CREATE TABLE approval_request_event_upgrade (
  company_code TEXT NOT NULL, site_code TEXT NOT NULL, request_no TEXT NOT NULL, seq INTEGER NOT NULL CHECK (seq > 0),
  action TEXT NOT NULL CHECK (action IN ('create', 'submit', 'approve', 'reject', 'close', 'assign', 'delete')),
  emp TEXT NOT NULL, happened_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')), comment TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (company_code, site_code, request_no, seq),
  FOREIGN KEY (company_code, site_code, request_no) REFERENCES approval_request(company_code, site_code, request_no)
) STRICT;
INSERT INTO approval_request_event_upgrade SELECT * FROM approval_request_event;
DROP TABLE approval_request_event;
ALTER TABLE approval_request_event_upgrade RENAME TO approval_request_event;
