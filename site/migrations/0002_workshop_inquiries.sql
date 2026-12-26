-- Migration 0002: Allow 'workshop' inquiry type in inquiries table CHECK constraint.
-- SQLite requires recreating the table to modify a CHECK constraint cleanly while preserving rows.

CREATE TABLE inquiries_new (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL CHECK (type IN ('custom', 'bulk', 'workshop', 'notify_state', 'waitlist')),
  item_slug TEXT DEFAULT '',
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  phone TEXT DEFAULT '',
  city TEXT DEFAULT '',
  state TEXT DEFAULT '',
  quantity_tier TEXT DEFAULT '',
  budget_range TEXT DEFAULT '',
  target_date TEXT DEFAULT '',
  brief TEXT NOT NULL,
  reference_url TEXT DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

INSERT INTO inquiries_new (
  id, type, item_slug, name, email, phone, city, state,
  quantity_tier, budget_range, target_date, brief, reference_url, created_at
)
SELECT
  id, type, item_slug, name, email, phone, city, state,
  quantity_tier, budget_range, target_date, brief, reference_url, created_at
FROM inquiries;

DROP TABLE inquiries;
ALTER TABLE inquiries_new RENAME TO inquiries;

CREATE INDEX IF NOT EXISTS idx_inquiries_type_created ON inquiries (type, created_at);
