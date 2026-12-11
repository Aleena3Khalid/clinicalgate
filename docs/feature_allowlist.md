# Feature Allow-list

Last updated: 7 Dec 2026

Only information available in the first 24 hours of the ICU stay can be a model input. If a column is not on this list, the model does not see it.

## Allowed

| Feature | Source | Why it's known in the first 24 hours |
|---|---|---|
| age_years, gender | patient | Recorded on admission |
| admissionheight, admissionweight | patient | Measured on admission |
| unittype, unitadmitsource | patient | Known when the patient arrives in the ICU |
| intubated, vent, dialysis, meds | apacheApsVar | APACHE first-day flags |
| eyes, motor, verbal | apacheApsVar | Glasgow Coma Scale parts, worst in first day |
| urine, wbc, temperature, respiratoryrate, sodium, heartrate, meanbp, ph, hematocrit, creatinine, albumin, pao2, pco2, bun, glucose, bilirubin, fio2 | apacheApsVar | Worst first-day values |

## Excluded

| Column | Reason |
|---|---|
| hospitaldischargestatus, hospitaldischargeoffset, unitdischargestatus, unitdischargeoffset, dischargeweight and other discharge columns | Only known when the patient leaves. Using them would leak the outcome. |
| actualhospitalmortality, actualiculos and other "actual" columns | Outcomes |
| apachescore, acutephysiologyscore, predictedhospitalmortality | APACHE IV is the clinical reference I compare against (gate G8), so it is kept out of the model to keep the comparison fair |
| hospitalid, region, numbedscategory, teachingstatus | Describe the hospital, not the patient. The model would learn sites instead of patients and would not transfer to new hospitals. |
| ethnicity | Kept out of the model and used only for checking performance across groups |
| apacheadmissiondx | Hundreds of free-text categories. Too many to use well with this sample size. Noted for a later version. |
| patientunitstayid, patienthealthsystemstayid, uniquepid, unitvisitnumber | IDs, or already used in the cohort rules |
| ph, pao2, pco2, fio2, bilirubin, albumin | Missing for over 50% of stays (82% for the blood gas values). Whether these tests are done depends on hospital practice, so the model could learn site habits instead of patient condition. |