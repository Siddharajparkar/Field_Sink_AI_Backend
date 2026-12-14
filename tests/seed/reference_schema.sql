-- Stand-in for the Phase 0 Alembic migration, used ONLY by the local seed tests on a scratch database
-- (SEED_TEST_APPLY_SCHEMA=1). It has the master plan Part 3.2 table names and every column the C7 fixtures
-- fill. Never apply it to the shared Azure database: the real tables come from the Alembic chain.
-- If the real migration lacks a column below, the seed skips it and prints a warning (strict_columns = false).

CREATE SCHEMA IF NOT EXISTS svc;
CREATE SCHEMA IF NOT EXISTS app;

-- 151 catalogue
CREATE TABLE svc.product_models (
  model_id text PRIMARY KEY, short_code text UNIQUE NOT NULL, name text NOT NULL, family text NOT NULL,
  manufacturer text, category text, version_label text, description text,
  manual_doc_id text, sop_doc_id text, bulletin_doc_id text, labour_rate_inr_per_hour numeric(12,2)
);
CREATE TABLE svc.service_bulletins (
  bulletin_id text PRIMARY KEY, model_id text NOT NULL REFERENCES svc.product_models,
  title text NOT NULL, category text, compliance text, labour text, applies_to text, reason text,
  issue_date date, acl_role text NOT NULL
);
CREATE TABLE svc.fault_codes (
  fault_id text PRIMARY KEY, model_id text NOT NULL REFERENCES svc.product_models,
  code text NOT NULL, title text NOT NULL, severity text NOT NULL, probable_cause text,
  manual_doc_id text, manual_section text, subsystem text, symptom text, est_time text, access_level text,
  safety_related boolean NOT NULL DEFAULT false, in_sop boolean NOT NULL DEFAULT false,
  has_root_cause_catalogue boolean NOT NULL DEFAULT false,
  UNIQUE (model_id, code)
);
CREATE TABLE svc.parts (
  part_id text PRIMARY KEY, part_no text UNIQUE NOT NULL, name text NOT NULL, manufacturer text,
  consumable boolean NOT NULL DEFAULT false, unit_cost numeric(12,2) NOT NULL CHECK (unit_cost >= 0)
);
CREATE TABLE svc.part_model_compat (
  part_id text NOT NULL REFERENCES svc.parts, model_id text NOT NULL REFERENCES svc.product_models,
  ipc_section text, qty_per_unit text, source_doc_id text,
  PRIMARY KEY (part_id, model_id)
);
CREATE TABLE svc.root_causes (
  root_cause_id text PRIMARY KEY, fault_id text NOT NULL REFERENCES svc.fault_codes,
  model_id text NOT NULL REFERENCES svc.product_models, code text NOT NULL,
  description text NOT NULL, fix_type text NOT NULL, typical_fix text NOT NULL, typical_hours numeric(5,2) NOT NULL,
  requires_restricted_doc boolean NOT NULL DEFAULT false, required_certs text,
  primary_doc_id text, primary_section text
);
CREATE TABLE svc.root_cause_parts (
  root_cause_id text NOT NULL REFERENCES svc.root_causes, part_id text NOT NULL REFERENCES svc.parts,
  qty int NOT NULL CHECK (qty > 0),
  PRIMARY KEY (root_cause_id, part_id)
);
CREATE TABLE svc.root_cause_procedures (
  root_cause_id text NOT NULL REFERENCES svc.root_causes, seq int NOT NULL,
  doc_id text NOT NULL, section_ref text NOT NULL, section_title text, anchor text, acl_role text NOT NULL,
  PRIMARY KEY (root_cause_id, seq)
);
CREATE TABLE svc.fault_parts (
  fault_id text NOT NULL REFERENCES svc.fault_codes, part_id text NOT NULL REFERENCES svc.parts,
  PRIMARY KEY (fault_id, part_id)
);

-- 152 installed base
CREATE TABLE svc.depots (
  depot_id text PRIMARY KEY, name text NOT NULL, city text NOT NULL, state text, pincode text,
  lat double precision NOT NULL, lon double precision NOT NULL
);
CREATE TABLE svc.customers (
  customer_id text PRIMARY KEY, name text NOT NULL, segment text, gstin text,
  billing_city text, billing_state text, email_domain text
);
CREATE TABLE svc.customer_contacts (
  contact_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES svc.customers,
  name text NOT NULL, role text, email text NOT NULL, phone text,
  is_signoff boolean NOT NULL DEFAULT false, portal_login_allowed boolean NOT NULL DEFAULT true
);
CREATE TABLE svc.sites (
  site_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES svc.customers,
  name text NOT NULL, site_type text, address text, city text NOT NULL, state text, pincode text, country text,
  lat double precision NOT NULL, lon double precision NOT NULL,
  depot_id text REFERENCES svc.depots, timezone text
);
CREATE TABLE svc.site_contacts (
  site_contact_id text PRIMARY KEY, site_id text NOT NULL REFERENCES svc.sites,
  name text NOT NULL, role text, email text, phone text, can_sign_off boolean NOT NULL DEFAULT false
);
CREATE TABLE svc.site_depot_distances (
  site_id text NOT NULL REFERENCES svc.sites, depot_id text NOT NULL REFERENCES svc.depots,
  road_km numeric(8,1) NOT NULL CHECK (road_km >= 0), is_nearest boolean NOT NULL,
  PRIMARY KEY (site_id, depot_id)
);
CREATE TABLE svc.assets (
  asset_id text PRIMARY KEY, site_id text NOT NULL REFERENCES svc.sites,
  customer_id text NOT NULL REFERENCES svc.customers, model_id text NOT NULL REFERENCES svc.product_models,
  serial_no text UNIQUE NOT NULL, qr_code text UNIQUE NOT NULL, install_date date NOT NULL,
  location_label text, software_version text, component_info jsonb,
  status text NOT NULL DEFAULT 'in_service', warranty_end date, run_hours int
);
CREATE TABLE svc.contracts (
  contract_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES svc.customers,
  asset_id text NOT NULL REFERENCES svc.assets, site_id text REFERENCES svc.sites,
  tier text NOT NULL, response_hours int NOT NULL, resolution_hours int, coverage_hours text,
  parts_included boolean, labour_included boolean, pm_visits_per_year int,
  start_date date NOT NULL, end_date date NOT NULL, annual_value_inr numeric(12,2), status text NOT NULL
);
CREATE TABLE svc.asset_bulletin_status (
  asset_id text NOT NULL REFERENCES svc.assets, bulletin_id text NOT NULL REFERENCES svc.service_bulletins,
  applicable boolean NOT NULL, status text NOT NULL,
  completed_wo_id text,            -- a svc.work_orders_history id; no FK (history loads in a later step)
  completed_on date,
  PRIMARY KEY (asset_id, bulletin_id)
);
CREATE TABLE svc.stock (
  depot_id text NOT NULL REFERENCES svc.depots, part_id text NOT NULL REFERENCES svc.parts,
  qty int NOT NULL CHECK (qty >= 0), reserved int NOT NULL DEFAULT 0 CHECK (reserved >= 0),
  min_level int, reorder_qty int, bin_location text, last_counted date,
  version int NOT NULL DEFAULT 1,
  PRIMARY KEY (depot_id, part_id),
  CHECK (reserved <= qty)
);

-- 153 engineers and demo users
CREATE TABLE svc.certifications (
  cert_code text PRIMARY KEY, name text NOT NULL, issuer text, product_family text, validity_months int
);
CREATE TABLE svc.engineers (
  engineer_id text PRIMARY KEY, name text NOT NULL, depot_id text NOT NULL REFERENCES svc.depots,
  role text NOT NULL, level int, years_experience int, email text UNIQUE NOT NULL, phone text,
  home_city text, active boolean NOT NULL DEFAULT true
);
CREATE TABLE svc.engineer_skills (
  engineer_id text NOT NULL REFERENCES svc.engineers, model_id text NOT NULL REFERENCES svc.product_models,
  skill_level int NOT NULL, jobs_completed int NOT NULL DEFAULT 0,
  cert_code text REFERENCES svc.certifications, cert_expires_on date,
  PRIMARY KEY (engineer_id, model_id)
);
CREATE TABLE svc.engineer_certifications (
  engineer_id text NOT NULL REFERENCES svc.engineers, cert_code text NOT NULL REFERENCES svc.certifications,
  cert_no text NOT NULL, first_certified_on date, issued_on date NOT NULL, expires_on date NOT NULL, status text,
  PRIMARY KEY (engineer_id, cert_code)
);
CREATE TABLE svc.engineer_availability (
  engineer_id text NOT NULL REFERENCES svc.engineers, work_date date NOT NULL,
  status text NOT NULL, shift_start time, shift_end time,
  PRIMARY KEY (engineer_id, work_date)
);
CREATE TABLE app.users (
  user_id text PRIMARY KEY, email text UNIQUE NOT NULL, display_name text NOT NULL, role text NOT NULL,
  phone text, engineer_id text, contact_id text, customer_id text,   -- svc ids, no cross-schema FK
  password_hash text, active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- 154 historical work orders (one row per WO; parts, document refs and visit logs as jsonb)
CREATE TABLE svc.work_orders_history (
  wo_id text PRIMARY KEY, ticket_id text, wo_type text NOT NULL, status text NOT NULL,
  asset_id text NOT NULL, site_id text, customer_id text, model_id text NOT NULL, serial_no text,
  contract_id text, contract_tier text, response_hours_target int,
  fault_id text, fault_code text, fault_title text, severity text,
  root_cause_id text, root_cause text, fix_type text,
  reported_problem text, diagnosis text, corrective_action text, verification text, engineer_notes_raw text,
  engineer_id text, depot_id text,
  reported_at timestamptz, arrived_at timestamptz, completed_at timestamptz, closed_at timestamptz,
  actual_response_hours numeric(6,2), response_sla_met boolean,
  labour_hours numeric(6,2), travel_hours numeric(6,2), travel_km_one_way numeric(8,1), visits int,
  outcome text, first_time_fix boolean,
  labour_cost_inr numeric(12,2), parts_cost_inr numeric(12,2), travel_cost_inr numeric(12,2), total_cost_inr numeric(12,2),
  coverage text, signed_off_by text, customer_rating int, follow_up_of_wo_id text,
  parts_used jsonb NOT NULL DEFAULT '[]', doc_refs jsonb NOT NULL DEFAULT '[]', visit_logs jsonb NOT NULL DEFAULT '[]'
);

-- 156 labelled tickets (the agent's inputs; the labels stay in fixtures/eval/)
CREATE TABLE svc.tickets (
  ticket_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES svc.customers,
  site_id text REFERENCES svc.sites, asset_id text NOT NULL REFERENCES svc.assets,
  reported_by_contact_id text REFERENCES svc.customer_contacts,
  subject text NOT NULL, description text NOT NULL, reported_fault_code text,
  fault_id text REFERENCES svc.fault_codes, status text NOT NULL, priority text,
  safety_concern boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL, response_due_at timestamptz,
  version int NOT NULL DEFAULT 1
);
CREATE TABLE svc.ticket_events (
  event_id text PRIMARY KEY, ticket_id text NOT NULL REFERENCES svc.tickets,
  type text NOT NULL, from_status text, to_status text, at timestamptz NOT NULL, actor text, payload jsonb
);
CREATE TABLE app.uploads (
  upload_id text PRIMARY KEY, ticket_id text,   -- svc id, no cross-schema FK
  kind text NOT NULL, blob_path text NOT NULL, filename text, mime_type text, sha256 text, phash text,
  caption text, extracted_code text, trust text, location jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
