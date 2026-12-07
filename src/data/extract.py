"""Build the analysis dataset: one row per ICU stay, after cohort rules.

Run from the project root with:  python -m src.data.extract
"""
from pathlib import Path

import pandas as pd

from src.data.load_data import load_tables, make_connection

# This file is src/data/extract.py, so parents[2] is the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

SQL_FILE = PROJECT_ROOT / "sql" / "extract_stays.sql"
OUT_DATA = PROJECT_ROOT / "data" / "processed" / "stays.csv"
OUT_FLOW = PROJECT_ROOT / "reports" / "cohort_flow.csv"


def check_apache_versions(conn) -> None:
    """Print rows per APACHE version, so we can see why there are extra rows."""
    q = "SELECT apacheversion, COUNT(*) AS n_rows FROM apachepatientresult GROUP BY apacheversion"
    print("\nRows per APACHE version:")
    print(pd.read_sql(q, conn))


def extract(conn) -> pd.DataFrame:
    sql = SQL_FILE.read_text()
    df = pd.read_sql(sql, conn)
    # Check: the joins must not have duplicated any stay.
    assert df["patientunitstayid"].is_unique, "Duplicate stays after join"
    return df


def clean_age(age: pd.Series) -> pd.Series:
    """eICU stores age as text. '> 89' means over 89, so we use 90."""
    return pd.to_numeric(age.replace("> 89", "90"), errors="coerce")


def apply_cohort(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply each cohort rule in turn and record how many stays it removes."""
    flow = [("All ICU stays", len(df))]

    df = df.assign(age_years=clean_age(df["age"]))
    df = df[df["age_years"] >= 18]
    flow.append(("Adults (age 18 or over, age recorded)", len(df)))

    df = df[df["unitvisitnumber"] == 1]
    flow.append(("First ICU stay of the hospital admission", len(df)))

    df = df[df["apachescore"].notna() & df["heartrate"].notna()]
    flow.append(("APACHE IVa result and first-day variables present", len(df)))

    df = df[df["hospitaldischargestatus"].isin(["Alive", "Expired"])]
    flow.append(("Hospital discharge status recorded", len(df)))

    df = df.assign(died=(df["hospitaldischargestatus"] == "Expired").astype(int))

    flow_df = pd.DataFrame(flow, columns=["step", "stays_remaining"])
    flow_df["removed"] = (-flow_df["stays_remaining"].diff()).fillna(0).astype(int)
    return df, flow_df


def main() -> None:
    conn = make_connection(load_tables())
    check_apache_versions(conn)

    df = extract(conn)
    print(f"\nRows after join: {len(df)} (one per stay: {df['patientunitstayid'].is_unique})")

    cohort, flow = apply_cohort(df)
    print("\nCohort flow:")
    print(flow.to_string(index=False))

    OUT_DATA.parent.mkdir(parents=True, exist_ok=True)
    cohort.to_csv(OUT_DATA, index=False)
    flow.to_csv(OUT_FLOW, index=False)
    print(f"\nSaved {len(cohort)} stays to {OUT_DATA.name} and the flow table to {OUT_FLOW.name}")


if __name__ == "__main__":
    main()