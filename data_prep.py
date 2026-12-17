"""Clean one CMHC Rental Market Survey file into a table with one row per city."""

import re
from io import BytesIO

import pandas as pd

BEDROOMS = ["studio", "1bed", "2bed", "3bed", "total"]
BEDROOM_LABELS = {"studio": "Studio", "1bed": "1 bedroom", "2bed": "2 bedrooms",
                  "3bed": "3+ bedrooms", "total": "All sizes"}


def load_table(sheets, sheet, columns):
    """columns = {position in the sheet: new name}. Position 0 must be the centre name."""
    raw = sheets[sheet]
    df = raw[list(columns)].rename(columns=columns).dropna(subset=["centre"]).copy()
    numeric = df.columns.drop("centre")
    df[numeric] = df[numeric].apply(lambda s: pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce"))
    df = df.dropna(subset=numeric, how="all")
    df["centre"] = df["centre"].str.strip()
    df["is_city"] = ~df["centre"].str.contains(r"10,000\+|^Canada")
    df["centre"] = df["centre"].str.replace(r"\s+(CMA|CA)\b", "", regex=True)
    return df


def table_60_columns():
    """Table 6.0 has one block per bedroom type: [last year, quality, this year, quality]."""
    columns = {0: "centre"}
    for i, b in enumerate(BEDROOMS):
        columns[2 + 4 * i], columns[4 + 4 * i] = f"new_tenant_{b}_prev", f"new_tenant_{b}"
        columns[24 + 4 * i], columns[26 + 4 * i] = f"same_tenant_{b}_prev", f"same_tenant_{b}"
    return columns


def average_rent(new, same, turnover):
    """Average rent of all units: new-tenant rent weighted by the turnover rate."""
    return turnover / 100 * new + (1 - turnover / 100) * same


def build_tables(excel_bytes):
    """Return (cities, national). `x` is the file's year, `x_prev` the year before."""
    sheets = pd.read_excel(BytesIO(excel_bytes), sheet_name=None, header=None)

    # Table 1.0: vacancy and turnover (all sizes), 2-bedroom rent and its change
    df = load_table(sheets, "Table 1.0", {0: "centre", 1: "vacancy_prev", 3: "vacancy",
                                          6: "turnover_prev", 8: "turnover",
                                          11: "rent_2bed_prev", 13: "rent_2bed",
                                          15: "rent_change_prev", 17: "rent_change"})

    # Table 6.0: rent for new vs sitting tenants by bedroom type (older files may not have it)
    if "Table 6.0" in sheets:
        t60 = load_table(sheets, "Table 6.0", table_60_columns()).drop(columns="is_city")
        df = df.merge(t60, on="centre", how="left")
    else:
        for name in list(table_60_columns().values())[1:]:
            df[name] = float("nan")

    for s in ["", "_prev"]:
        for b in BEDROOMS:  # estimated average rent per size; "total" is all sizes
            df[f"rent_est_{b}{s}"] = average_rent(df[f"new_tenant_{b}{s}"], df[f"same_tenant_{b}{s}"], df["turnover" + s])
        df["rent_all" + s] = df["rent_est_total" + s]
        df["new_tenant_premium" + s] = (df["new_tenant_total" + s] / df["same_tenant_total" + s] - 1) * 100

    # stability: how much the 2-bed rent rise changed from the year before (in points)
    df["stability"] = (df.rent_change - df.rent_change_prev).abs()

    cities = df[df.is_city].drop(columns="is_city").reset_index(drop=True)
    national = df[df.centre == "Canada CMAs"].iloc[0]
    return cities, national


def previous_year(cities, national):
    """Last year's tables from this year's `_prev` columns (no 2-year-old change, so no stability)."""
    def shift(table):
        out = table.copy()
        names = out.columns if isinstance(out, pd.DataFrame) else out.index
        for name in names:
            if name != "centre":
                out[name] = float("nan")
        for name in names:
            if name.endswith("_prev"):
                out[name.removesuffix("_prev")] = table[name]
        return out
    return shift(cities), shift(national)


def year_from_filename(filename):
    """'rmr-canada-2025-en.xlsx' -> 2025 (None if there's no year)."""
    match = re.search(r"(20\d\d)", filename)
    return int(match.group(1)) if match else None


def looks_ok(cities):
    """Values are read by column position: warn if a file's layout seems different."""
    problems = []
    if not 300 <= cities.rent_2bed.median() <= 6000:
        problems.append("2-bedroom rent looks odd")
    if not 0 <= cities.vacancy.median() <= 30:
        problems.append("vacancy looks odd")
    return problems
