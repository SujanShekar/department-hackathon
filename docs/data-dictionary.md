# Data dictionary

The original spreadsheet schema is unknown pending read-only access. The prototype uses the following proposed aggregate import schema, not a claim about the source sheet.

| Field | Type | Meaning |
| --- | --- | --- |
| geography | text | Exact geographic name in the boundary catalogue, or India |
| level | enum | national, state, district |
| parent | text | Parent geography, required for districts |
| indicator | enum | stunting, wasting, underweight |
| value | number | Percentage from 0 to 100, blank if unavailable |
| population | text | Defined population, e.g. children under 5 |
| year | integer | Survey year |
| source | text | Original dataset name |

The demo contains synthetic percentages for selected state and Karnataka district names. It has no individual records, survey weights, strata or PSU identifiers. Do not use these values as Indian survey estimates.

Mapping uses level, geography and parent. Indicator, population, year and source determine comparable observations. No features or labels currently support valid supervised prediction, classification or household clustering.

## Nutrition assessment import

The [README](../README.md#nutrition-intelligence-extension) documents the assessment kinds, nutrient IDs and adult measurement fields. Counts are unweighted assessed-sample counts. The `reference` field must describe the source's classification and version. `below`, `within` and `above` describe distinct categories when supplied. A blank category remains unavailable.
