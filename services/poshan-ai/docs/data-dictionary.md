# PoshanAI – Data Dictionary

## NFHS-5 Districts (`nfhs5_districts_clean.csv`)
| Column | Missing (%) | Min | Median | Max |
| :--- | ---: | ---: | ---: | ---: |
| `geo_key` | 0.0% | - | - | - |
| `state` | 0.0% | - | - | - |
| `district` | 0.0% | - | - | - |
| `geo_district_raw` | 9.07% | - | - | - |
| `st_cen_cd` | 0.0% | - | - | - |
| `dt_cen_cd` | 9.21% | - | - | - |
| `has_low_sample_caveat` | 0.0% | - | - | - |
| `child_stunting_pct` | 0.0% | 13.2 | 32.8 | 60.6 |
| `child_wasting_pct` | 0.0% | 4.5 | 18.1 | 48.0 |
| `child_severe_wasting_pct` | 0.0% | 0.5 | 6.9 | 30.5 |
| `child_underweight_pct` | 0.0% | 7.2 | 29.4 | 62.4 |
| `child_overweight_pct` | 0.0% | 0.0 | 3.5 | 21.1 |
| `child_anaemia_pct` | 0.0% | 24.9 | 67.7 | 95.5 |
| `women_anaemia_pct` | 0.0% | 14.9 | 57.2 | 93.5 |
| `pregnant_anaemia_pct` | 18.98% | 2.0 | 49.6 | 79.5 |
| `women_bmi_below_normal_pct` | 0.0% | 1.2 | 17.9 | 43.6 |
| `women_overweight_obese_pct` | 0.0% | 3.8 | 21.3 | 53.0 |
| `adequate_diet_children_pct` | 0.85% | 0.9 | 10.9 | 50.1 |
| `exclusive_breastfeeding_pct` | 37.11% | 22.3 | 66.4 | 94.0 |
| `iodized_salt_pct` | 0.0% | 47.9 | 97.0 | 100.0 |
| `mothers_ifa_100days_pct` | 0.0% | 1.6 | 47.8 | 95.0 |
| `mothers_4plus_anc_pct` | 0.0% | 4.4 | 62.4 | 98.7 |
| `women_10plus_schooling_pct` | 0.0% | 13.6 | 39.2 | 88.2 |
| `women_married_before_18_pct` | 0.0% | 0.0 | 18.4 | 80.9 |
| `improved_sanitation_pct` | 0.0% | 29.2 | 73.8 | 99.9 |
| `clean_cooking_fuel_pct` | 0.0% | 8.6 | 50.5 | 99.8 |
| `child_diarrhoea_pct` | 0.0% | 0.0 | 5.5 | 39.3 |
| `child_ari_pct` | 0.0% | 0.0 | 2.1 | 11.2 |

## CNNS State Biomarkers (`cnns_states_clean.csv`)
| Column | Missing (%) | Sample Values |
| :--- | ---: | :--- |
| `state` | 0.0% | India, Delhi, Haryana |
| `region` | 0.0% | National, North, Central |
| `anaemia_any_5_9_pct` | 0.0% | 23.5, 19.6, 18.3 |
| `anaemia_mild_5_9_pct` | 0.0% | 10.2, 7.8, 7.6 |
| `anaemia_moderate_5_9_pct` | 0.0% | 12.6, 11.1, 10.5 |
| `anaemia_severe_5_9_pct` | 0.0% | 0.7, 0.6, 0.2 |
| `anaemia_5_9_unweighted_n` | 0.0% | 15139, 689, 427 |
| `iron_deficiency_5_9_pct` | 3.23% | 17.0, 16.1, 35.6 |
| `iron_5_9_weighted_n` | 0.0% | 10682, 544, 335 |
| `crp_elevated_5_9_pct` | 3.23% | 5.1, 5.6, 2.2 |
| `crp_5_9_weighted_n` | 0.0% | 15060, 728, 419 |
| `vitamin_a_deficiency_1_4_pct` | 6.45% | 17.6, 17.8, 26.1 |
| `vitamin_a_1_4_weighted_n` | 6.45% | 6694.0, 424.0, 127.0 |
| `vitamin_d_deficiency_1_4_pct` | 0.0% | 13.8, 32.5, 27.6 |
| `vitamin_d_1_4_weighted_n` | 0.0% | 9964, 469, 273 |
| `zinc_deficiency_1_4_pct` | 3.23% | 18.9, 6.2, 41.1 |
| `zinc_1_4_weighted_n` | 3.23% | 8662.0, 479.0, 147.0 |
| `vitamin_b12_deficiency_1_4_pct` | 0.0% | 13.8, 7.8, 11.6 |
| `vitamin_b12_1_4_weighted_n` | 0.0% | 9073, 456, 259 |
| `folate_deficiency_1_4_pct` | 0.0% | 23.3, 1.3, 14.6 |
| `folate_1_4_weighted_n` | 0.0% | 10468, 540, 262 |
| `urinary_iodine_median_1_4_ug_l` | 0.0% | 213, 241, 252 |
| `urinary_iodine_low_1_4_pct` | 0.0% | 4.6, 0.7, 1.7 |
| `urinary_iodine_1_4_weighted_n` | 0.0% | 12448, 453, 285 |
| `who_anaemia_5_9_severity` | 0.0% | Moderate (20.0-39.9%), Mild (5.0-19.9%), Severe (>=40%) |
| `who_vitamin_a_1_4_severity` | 6.45% | Moderate (10.0-19.9%), Severe (>=20%), Mild (2.0-9.9%) |
| `who_iodine_1_4_status` | 0.0% | Above requirements (200-299 ug/L), Adequate (100-199 ug/L), Excessive (>=300 ug/L) |
| `data_source` | 0.0% | CNNS 2016-18 (MoHFW & UNICEF) |
| `geo_level` | 0.0% | National, State |