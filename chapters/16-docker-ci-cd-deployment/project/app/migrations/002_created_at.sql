-- EXPAND only: a new column with a default. The version before does not know it and still works, so a rollback is safe.
ALTER TABLE jobs ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
