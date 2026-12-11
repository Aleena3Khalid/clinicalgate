"""Data readiness checks and the locked site split.

Run from the project root with:  python -m src.data.readiness
Does not look at outcomes.
"""
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAYS = PROJECT_ROOT / "data" / "processed" / "stays.csv"
OUT_CLEAN = PROJECT_ROOT / "data" / "processed" / "stays_clean.csv"
REPORTS = PROJECT_ROOT / "reports"

# From docs/feature_allowlist.md
APS_NUMERIC = ["eyes", "motor", "verbal", "urine", "wbc", "temperature",
               "respiratoryrate", "sodium", "heartrate", "meanbp", "ph",
               "hematocrit", "creatinine", "albumin", "pao2", "pco2", "bun",
               "glucose", "bilirubin", "fio2"]
APS_FLAGS = ["intubated", "vent", "dialysis", "meds"]
NUMERIC_FEATURES = ["age_years", "admissionheight", "admissionweight"] + APS_NUMERIC
CATEGORICAL_FEATURES = ["gender", "unittype", "unitadmitsource"]
ALL_FEATURES = NUMERIC_FEATURES + APS_FLAGS + CATEGORICAL_FEATURES

# Values outside these ranges are treated as recording errors.
PLAUSIBLE_RANGES = {"admissionheight": (100, 250), "admissionweight": (25, 300)}
G1_LIMIT = 30  # percent missing


def recode_missing(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """APACHE stores 'not recorded' as -1. Turn it, and impossible values, into missing."""
    df = df.copy()
    log = []
    for col in APS_NUMERIC + APS_FLAGS:
        n = int((df[col] == -1).sum())
        df[col] = df[col].replace(-1, np.nan)
        log.append((col, "-1 code", n))
    for col, (lo, hi) in PLAUSIBLE_RANGES.items():
        bad = df[col].notna() & ~df[col].between(lo, hi)
        log.append((col, f"outside {lo} to {hi}", int(bad.sum())))
        df.loc[bad, col] = np.nan
    return df, pd.DataFrame(log, columns=["feature", "issue", "values_set_to_missing"])


def missing_report(df: pd.DataFrame) -> pd.DataFrame:
    pct = (df[ALL_FEATURES].isna().mean() * 100).round(1)
    return pct.sort_values(ascending=False).rename_axis("feature").reset_index(name="pct_missing")


def g1_by_hospital(df: pd.DataFrame) -> pd.DataFrame:
    """Gate G1 per hospital: which features are over the limit at each hospital."""
    pct = df.groupby("hospitalid")[ALL_FEATURES].apply(lambda g: g.isna().mean() * 100)
    over = pct.gt(G1_LIMIT)
    return pd.DataFrame({
        "stays": df.groupby("hospitalid").size(),
        "features_over_limit": over.sum(axis=1),
        "which": over.apply(lambda r: ", ".join(r.index[r]), axis=1),
    }).reset_index()


def lock_site_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, str]:
    """Development = region with most stays. Uses stay counts only, never outcomes."""
    region = df["region"].fillna("Unknown")
    counts = region.value_counts()
    dev_region = counts.drop("Unknown", errors="ignore").index[0]
    split = (df.assign(region=region)[["hospitalid", "region"]]
             .drop_duplicates()
             .assign(dataset=lambda d: np.where(d["region"] == dev_region, "development", "external"))
             .sort_values(["dataset", "region", "hospitalid"]))
    return split, counts, dev_region


def main() -> None:
    df = pd.read_csv(STAYS)
    print(f"Loaded {len(df)} stays")
    print("\nGender values:\n", df["gender"].value_counts(dropna=False).to_string())

    df, quality_log = recode_missing(df)
    print("\nValues set to missing:\n", quality_log[quality_log.values_set_to_missing > 0].to_string(index=False))

    missing = missing_report(df)
    over = missing[missing.pct_missing > G1_LIMIT]
    print(f"\nFeatures over {G1_LIMIT}% missing overall:\n", over.to_string(index=False) if len(over) else "None")

    g1 = g1_by_hospital(df)
    n_fail = int((g1.features_over_limit > 0).sum())
    print(f"\nG1: {n_fail} of {len(g1)} hospitals have at least one feature over {G1_LIMIT}% missing")

    split, counts, dev_region = lock_site_split(df)
    print("\nStays per region:\n", counts.to_string())
    print(f"\nDevelopment region: {dev_region}")
    print(split.groupby("dataset")["hospitalid"].count().rename("hospitals").to_string())

    REPORTS.mkdir(exist_ok=True)
    quality_log.to_csv(REPORTS / "data_quality_log.csv", index=False)
    missing.to_csv(REPORTS / "missing_by_feature.csv", index=False)
    g1.to_csv(REPORTS / "g1_by_hospital.csv", index=False)
    split.to_csv(REPORTS / "site_split.csv", index=False)

    df = df.assign(region=df["region"].fillna("Unknown"))
    df = df.merge(split[["hospitalid", "dataset"]], on="hospitalid", how="left")
    df.to_csv(OUT_CLEAN, index=False)
    print(f"\nSaved {OUT_CLEAN.name} and four report files")


if __name__ == "__main__":
    main()