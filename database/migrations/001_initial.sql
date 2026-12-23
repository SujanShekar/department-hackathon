BEGIN;
CREATE TABLE IF NOT EXISTS schema_migrations (
  version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE geographic_units (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL, level text NOT NULL CHECK (level IN ('national','state','district','community')),
  parent_id bigint REFERENCES geographic_units(id), boundary_version text,
  UNIQUE (name, level, parent_id)
);
CREATE INDEX geographic_parent_idx ON geographic_units(parent_id);
CREATE TABLE data_sources (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL UNIQUE, original_url text, methodology text, limitations text
);
CREATE TABLE indicator_definitions (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code text NOT NULL UNIQUE, definition text NOT NULL, unit text NOT NULL,
  reference_standard text, reference_version text
);
CREATE TABLE survey_metadata (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_id bigint NOT NULL REFERENCES data_sources(id), name text NOT NULL,
  survey_year integer NOT NULL, sampling_method text, weights_description text
);
CREATE TABLE indicator_estimates (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  geographic_unit_id bigint NOT NULL REFERENCES geographic_units(id),
  indicator_id bigint NOT NULL REFERENCES indicator_definitions(id),
  survey_id bigint NOT NULL REFERENCES survey_metadata(id),
  population text NOT NULL, value numeric, lower_bound numeric, upper_bound numeric,
  quality_notes text, published boolean NOT NULL DEFAULT false,
  UNIQUE (geographic_unit_id, indicator_id, survey_id, population),
  CHECK (value IS NULL OR value BETWEEN 0 AND 100)
);
CREATE INDEX estimates_geography_idx ON indicator_estimates(geographic_unit_id, indicator_id);
-- Reserved for a future reviewed collection workflow. No public API reads these tables.
CREATE TABLE households (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  survey_id bigint NOT NULL REFERENCES survey_metadata(id),
  geographic_unit_id bigint NOT NULL REFERENCES geographic_units(id),
  pseudonym text NOT NULL, household_size integer CHECK (household_size > 0),
  UNIQUE (survey_id, pseudonym)
);
CREATE TABLE individuals (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  household_id bigint NOT NULL REFERENCES households(id), pseudonym text NOT NULL,
  age_months integer CHECK (age_months >= 0), sex text,
  UNIQUE (household_id, pseudonym)
);
CREATE TABLE dietary_records (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  household_id bigint REFERENCES households(id), individual_id bigint REFERENCES individuals(id),
  food_group text NOT NULL, observation_date date,
  CHECK ((household_id IS NOT NULL) <> (individual_id IS NOT NULL))
);
CREATE TABLE nutrition_measurements (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  individual_id bigint NOT NULL REFERENCES individuals(id),
  measurement text NOT NULL, value numeric NOT NULL, unit text NOT NULL, measured_on date
);
CREATE TABLE model_versions (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL, version text NOT NULL, methodology text NOT NULL, UNIQUE(name, version)
);
CREATE TABLE model_runs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  model_version_id bigint NOT NULL REFERENCES model_versions(id), run_at timestamptz DEFAULT now(),
  evaluation jsonb
);
CREATE TABLE prediction_results (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id bigint NOT NULL REFERENCES model_runs(id), result jsonb NOT NULL
);
CREATE TABLE cluster_results (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id bigint NOT NULL REFERENCES model_runs(id), profile jsonb NOT NULL
);
CREATE TABLE audit_logs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  event text NOT NULL, occurred_at timestamptz NOT NULL DEFAULT now(), details jsonb
);
INSERT INTO schema_migrations(version) VALUES ('001_initial');
COMMIT;

