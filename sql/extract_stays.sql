-- One row per ICU stay, first-day information only, plus the outcome label.
-- APACHE results are filtered to one version so each stay appears once.
WITH apache AS (
    SELECT patientunitstayid,
           apachescore,
           acutephysiologyscore,
           predictedhospitalmortality
    FROM apachepatientresult
    WHERE apacheversion = 'IVa'
)
SELECT
    p.patientunitstayid, p.patienthealthsystemstayid, p.uniquepid,
    p.hospitalid, h.region, h.numbedscategory, h.teachingstatus,
    p.gender, p.age, p.ethnicity,
    p.unittype, p.unitadmitsource, p.hospitaladmitsource,
    p.unitvisitnumber, p.admissionheight, p.admissionweight,
    p.apacheadmissiondx,
    a.apachescore, a.acutephysiologyscore, a.predictedhospitalmortality,
    v.intubated, v.vent, v.dialysis, v.eyes, v.motor, v.verbal, v.meds,
    v.urine, v.wbc, v.temperature, v.respiratoryrate, v.sodium,
    v.heartrate, v.meanbp, v.ph, v.hematocrit, v.creatinine, v.albumin,
    v.pao2, v.pco2, v.bun, v.glucose, v.bilirubin, v.fio2,
    p.hospitaldischargestatus
FROM patient AS p
LEFT JOIN hospital     AS h ON p.hospitalid        = h.hospitalid
LEFT JOIN apache       AS a ON p.patientunitstayid = a.patientunitstayid
LEFT JOIN apacheapsvar AS v ON p.patientunitstayid = v.patientunitstayid;