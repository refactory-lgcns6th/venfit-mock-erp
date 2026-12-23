ALTER TABLE purchase_request_line ADD COLUMN deleted_at TEXT;
ALTER TABLE purchase_request_line ADD COLUMN deleted_by TEXT;
ALTER TABLE purchase_request_line ADD COLUMN deletion_reason TEXT CHECK ((deleted_at IS NULL) = (deleted_by IS NULL) AND (deleted_at IS NULL) = (deletion_reason IS NULL));
