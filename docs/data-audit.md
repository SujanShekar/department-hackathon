# Dataset audit

The requested [Google spreadsheet](https://docs.google.com/spreadsheets/d/1wmtD-agP3q2p3MB5jvZljlIo9xLc-J39CcwX5eitw/edit?usp=sharing) was queried using the read-only Sheets metadata tool. It returned `Authentication required`. No cells were read or modified. Tab names, record counts, fields, years, populations, units, missingness, duplicates, geographic coverage, weights, strata and PSU availability remain unverified.

Provide a CSV or XLSX export of each tab, or reconnect the Sheets integration. Before publishing, inspect every tab, identify its observation grain, verify definitions and sampling design, and calculate missingness and duplicate counts. The import preview checks the normalized aggregate format described in the dictionary. Previewing does not publish data.

The bundled demo is synthetic and is intended solely to exercise geographic interactions. It cannot support scientific conclusions, clinical interpretation, or model training.

The workspace was inspected again for CSV, XLS/XLSX and parquet files. No survey exports were present. Existing application data consists of synthetic child stunting, wasting and underweight percentages, plus browser-local imports when a user supplies them. Browser-local records are not part of the filesystem audit. No measured nutrient, intake, adult height/weight, age or sex records were available to verify.

The new import workflow accepts documented assessment counts and eligible adult measurements. The proposed fields are listed in the README and downloadable templates. Imported values remain unverified until reviewed against the original survey documentation.
