# PoshanAI

India’s map-led nutrition intelligence prototype. Explore state and district boundaries, switch indicators, inspect provenance, and preview aggregate CSV or Excel imports.

## Run the published survey explorer

Requirements are Node.js 22+ and Python 3.13 with scikit-learn 1.9.1.
The supplied service is extracted under `services/poshan-ai`. Its working directory must contain both `backend/` and `data/`.

In one PowerShell terminal

```powershell
Set-Location services/poshan-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open [the explorer](http://localhost:3000) and [FastAPI docs](http://127.0.0.1:8000/docs). The frontend uses a same-origin Next.js route to reach the service. Set `NEXT_PUBLIC_POSHAN_API_BASE_URL` in `.env.local` to change its address, then restart Next.js. No model training runs at startup. The Local workspace remains available for browser-local imports and demonstrations.

### Endpoint mapping

| Endpoint | Use |
| --- | --- |
| GET /api/v1/india/overview | National observations, biomarkers and coverage |
| GET /api/v1/states?indicator=... | NFHS-5 state map |
| GET /api/v1/states/{state} | State profile and district list |
| GET /api/v1/districts/{geo_key} | District observations, benchmarks and saved cluster |
| GET /api/v1/geo/districts?state=... | Cached state-filtered district boundaries |
| GET /api/v1/cnns/states?indicator=... | National and state CNNS measurements |
| GET /api/v1/locations?query=... | Geographic search with saved district keys |
| GET /api/v1/ml/metadata | Model metrics and group profiles |
| POST /api/v1/ml/predict-and-classify | District regression and classification |
| POST /api/v1/ml/assign-cluster | District pattern assignment |
| POST /api/v1/community/apply-privacy | Community aggregate suppression |

### Integration checks

From the service directory, install `httpx` for tests and run `python -W error -m unittest discover -s tests -v`. From the repository root run `npm test` and `npm run test:browser`. Browser tests start or reuse both local services.

NFHS-5 covers 2019-21. CNNS covers 2016-18 and provides national and state biomarkers only. Anaemia and iron use ages 5-9; the other displayed biomarkers use ages 1-4. Missing values remain unavailable. Saved models use district aggregates and may impute missing inputs using their fitted preprocessing. The explorer identifies imputed prediction inputs. The supplied data has no individual height or weight, mean BMI, or district CNNS measurements. See the supplied audit, dictionary and limitations in `services/poshan-ai/docs/`.

## Data and imports

The requested Google Sheet returned an authentication error through the read-only connector. Please provide an exported CSV or XLSX for every tab, or reconnect the integration. No original sheet was modified. See [audit](docs/data-audit.md), [dictionary](docs/data-dictionary.md) and [limitations](docs/data-limitations.md).

Open **Workspace → Survey management** to download a template, inspect each tab, review validation and save aggregate estimates locally. The aggregate schema accepts stunting, wasting and underweight percentages. Missing values remain blank. Exact geographic names must match the boundary catalogue. The separate community template accepts village summaries with household and individual counts. Groups below ten are rejected. Search for a saved village in the map to open its summary and district context.

Local imports replace the previous import of the same type in that browser. They are unverified and remain on the device. Do not upload individual records or personal information. A village has no mapped boundary in this prototype.

## Database

The optional PostgreSQL migration creates geographic, source, indicator, survey, estimate and reserved record tables. Set `DATABASE_URL` in the backend terminal, then run the migration against an empty database.

```powershell
$env:DATABASE_URL = "<your PostgreSQL connection string>"
.\.venv\Scripts\python.exe scripts/migrate.py
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8001
```

Only published aggregate estimates from supported indicators and geographic levels are returned by the catalogue. The migration has not been tested against a live PostgreSQL instance. The local import workflow does not write to PostgreSQL.

## Analytics and scientific scope

The published explorer uses the supplied NFHS-5 and CNNS aggregates and the saved district models. ExtraTrees estimates stunting, Random Forest classifies prevalence tiers, and the saved clustering pipeline uses PCA, Isolation Forest and K-Means. Model outputs support population planning and cannot diagnose individuals. The Local workspace retains clearly labelled synthetic and user-provided data.

The legacy optional database analytics service uses a separate port if run alongside the published service. Local imports remain in the browser. Do not use this prototype for individual health records.

## Checks

```powershell
npm test
npm run build
npx playwright install chromium
npm run test:browser
```

Run the Python integration tests from `services/poshan-ai` using the command in the Integration checks section. Browser tests start or reuse both services on ports 3000 and 8000.

## Project layout

- `app/` and `components/` contain the App Router interface, map, charts and reusable controls.
- `lib/` contains indicator definitions and import validation.
- `backend/` contains FastAPI services and offline clustering.
- `database/migrations/` contains the initial relational schema.
- `public/geo/` contains boundary assets and `scripts/prepare_geography.py` regenerates compact assets.
- `docs/` contains the audit, dictionary and limitations.

## Boundary provenance

The pinned [India Maps Data catalogue](https://github.com/udit-001/india-maps-data/tree/2884453) supplied the source geometry. Its boundaries and names may differ from current official units. Verify boundary rights and official geographic definitions before publication. The bundled assets are intended for visualization.

## Nutrition intelligence extension

The homepage now includes nutrient status and intake, adequacy, adult and child status, potential health associations, dietary patterns and descriptive regional insights. The map and dashboard share source, geography, indicator, population, age, sex and year filters. Missing results remain unavailable.

### Import and calculation

Open **Workspace → Survey management → Nutrient & BMI data import**. Download the template for assessment counts or adult measurements. CSV and XLSX files are read in the browser and reviewed before saving. Only calculated aggregates are saved locally. A source link opens the map with the imported source selected.

Assessment rows require `kind`, `indicator`, `geography`, `level`, `source`, `population`, `age_group`, `sex`, `year`, `reference` and `assessed`. Districts require `parent` containing the state. Communities also require `state` and use the district as parent. National geography is India.

- `biochemical` and `intake` use nutrient IDs `iron`, `vitamin_a`, `vitamin_d`, `vitamin_b12`, `folate`, `calcium`, `zinc`, `iodine` or `protein`. Protein supports intake only. Supply `below` and, when measured, `within` and `above` counts.
- `adult_bmi` uses indicator `adult_bmi` and counts `underweight`, `normal`, `overweight`, `obese` summing to assessed. `mean_bmi` is optional. The reference must describe the classification used.
- `child_growth` uses precomputed, age- and sex-specific `stunting`, `wasting`, `underweight` or `thinness` counts. Supply the exact WHO standard or reference and version in `reference`. Raw child measurements are not classified by this prototype.
- `dietary` uses `dietary_diversity` and `food_security` uses `food_insecurity`. The `below` count represents the source-defined concern threshold. Describe the threshold in `reference`.

Counts must refer to the same assessed sample. Missing within/above counts remain unavailable. A remainder can be unclassified. Percentages are unweighted sample proportions, and are not survey-weighted population estimates. The importer does not infer biomarkers from food consumption. Source references and eligibility require review before use. Comparisons require matching source, year, population, age, sex, indicator and reference.

For raw adult measurements, supply `age_years`, `height_cm`, `weight_kg`, `pregnant`, `postpartum` and optionally `sex`. Pregnancy and postpartum must be explicitly false. Choose an adult age group and sex in the import form. Sex-specific imports require matching `sex` values. Calculations use kg/m² and international BMI cutoffs of 18.5, 25 and 30. Ages outside 18–120, heights outside 50–250 cm, weights outside 10–400 kg, and BMI outside 10–80 are excluded as data-quality checks. These bounds are not diagnostic criteria. Excluded counts appear in the preview. No identifiers are required.

The Next.js calculation endpoint runs the same Python module as FastAPI. With no `ANALYTICS_URL`, Python must be available on PATH. Set `PYTHON_EXECUTABLE` to the desired interpreter if needed. With `ANALYTICS_URL` configured, the running FastAPI service handles calculations via `POST /nutrition/analyze`. The local bridge requires the Python source tree alongside the Next.js application. Use the FastAPI service for deployments where subprocess execution is unavailable.

### Evidence and limitations

The linked NIH Office of Dietary Supplements fact sheets describe potential associations. They do not establish disease prevalence in a selected region. WHO provides [adult BMI definitions](https://www.who.int/docs/default-source/nutritionlibrary/events/9789241505529-eng.pdf), [child growth standards](https://www.who.int/tools/child-growth-standards) and [the 5–19 reference](https://www.who.int/tools/growth-reference-data-for-5to19-years). The [WHO ferritin guideline](https://www.who.int/publications/i/item/9789240000124) discusses interpretation of iron status, including inflammation. [ICMR-NIN reference guidance](https://www.nin.res.in/rdabook/brief_note.pdf) distinguishes population requirements from individual recommendations.

Map colours use fixed display bands shown in the legend. They are visual comparison bands, not clinical cutoffs. Higher within-range or normal-BMI percentages use green. Grey indicates unavailable data. Descriptive differences have no statistical significance test. Complex survey inference, sampling uncertainty and raw biomarker classification require additional source-specific methods.


