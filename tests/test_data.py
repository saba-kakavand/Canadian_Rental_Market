"""Checks the cleaned data against values read directly from the CMHC 2025 file.

Run with `pytest`. Tests that need the file are skipped if
data/rmr-canada-2025-en.xlsx is not there (and the last test also needs the 2026 file).
"""

import json
from pathlib import Path

import pytest

from balloons import find_place, guide_html, unplaced_cities
from data_prep import average_rent, build_tables, looks_ok, year_from_filename

FILE = Path(__file__).parents[1] / "data" / "rmr-canada-2025-en.xlsx"
needs_file = pytest.mark.skipif(not FILE.exists(), reason="CMHC 2025 file not in data/")


@pytest.fixture(scope="module")
def tables():
    return build_tables(FILE.read_bytes())


def city(cities, name):
    return cities[cities.centre == name].iloc[0]


def test_year_from_filename():
    assert year_from_filename("rmr-canada-2025-en.xlsx") == 2025
    assert year_from_filename("rental.xlsx") is None


def test_find_place():
    assert find_place("Trois-Rivières") == ("QC", -72.54)
    assert find_place("Ottawa-Gatineau (Qué. part)")[0] == "QC"
    assert find_place("Ottawa-Gatineau (Ont. part)")[0] == "ON"


@needs_file
def test_cities_and_canada(tables):
    cities, national = tables
    assert len(cities) == 43
    assert looks_ok(cities) == []
    assert unplaced_cities(cities) == []          # every city has a spot west -> east
    assert (national.rent_2bed, national.rent_change, national.vacancy) == (1599, 5.0, 3.1)


@needs_file
def test_montreal(tables):
    m = city(tables[0], "Montréal")
    assert (m.rent_2bed, m.rent_change, m.vacancy, m.turnover) == (1346, 7.2, 2.9, 9.4)
    assert round(m.new_tenant_premium, 1) == 25.9   # 2-bedrooms: new tenants vs those who stayed


@needs_file
def test_hidden_values_are_gaps(tables):
    assert city(tables[0], "Calgary").rent_change != city(tables[0], "Calgary").rent_change  # NaN


@needs_file
def test_rent_estimate_matches_official_2bed(tables):
    """The all-sizes estimate, applied to 2-bedrooms, should be close to CMHC's 2-bed average."""
    c = tables[0]
    error = (average_rent(c.new_tenant_2bed, c.same_tenant_2bed, c.turnover) / c.rent_2bed - 1).abs().dropna()
    assert error.median() < 0.015 and error.max() < 0.05


@needs_file
def test_rent_by_size(tables):
    """Hover card: bigger apartments cost more (Montréal: studio $988 ... 3+ bed $1,611)."""
    m = city(tables[0], "Montréal")
    sizes = [round(m[f"rent_est_{b}"]) for b in ["studio", "1bed", "2bed", "3bed"]]
    assert sizes == sorted(sizes) and sizes[0] == 988 and sizes[3] == 1611
    assert m.rent_all == m.rent_est_total


@needs_file
def test_stability(tables):
    """Same 'steadiest cities' numbers as in my notebook."""
    c = tables[0]
    assert round(city(c, "Toronto").stability, 1) == 0.7
    assert round(city(c, "Moncton").stability, 1) == 0.1


FILE_2026 = FILE.with_name("rmr-canada-2026-en.xlsx")


@pytest.mark.skipif(not (FILE.exists() and FILE_2026.exists()), reason="2025 and 2026 files not in data/")
def test_years_agree(tables):
    """The 2026 file's 'last year' columns should repeat the 2025 file exactly."""
    new, _ = build_tables(FILE_2026.read_bytes())
    both = tables[0].merge(new, on="centre", suffixes=("", "_next"))
    assert len(both) == 43
    for name in ["vacancy", "rent_2bed", "rent_change", "rent_all"]:
        assert (both[name] - both[name + "_prev_next"]).abs().max() < 0.01
    assert city(new, "Calgary").rent_change == -1.6


OLD_FILE = Path(__file__).parents[1] / "data" / "rmr-canada-2022-en.xlsx"


@pytest.mark.skipif(not OLD_FILE.exists(), reason="CMHC 2022 file not in data/")
def test_older_file_layout():
    """Files before 2025 have a smaller Table 6.0 (2-bedrooms only); the poster numbers still work."""
    cities, national = build_tables(OLD_FILE.read_bytes())
    assert looks_ok(cities) == [] and unplaced_cities(cities) == []
    assert (national.rent_2bed, national.rent_change, national.vacancy) == (1302, 5.5, 1.9)
    assert cities.new_tenant_premium.notna().sum() > 25     # the band still has data
    assert cities.rent_est_studio.isna().all()              # sizes other than 2-bed: not in this file



@needs_file
def test_guide_examples(tables):
    # the "how to read" page picks the lowest and highest city for each measure (2025 file)
    html = guide_html(*tables, 2025)
    assert "__DATA__" not in html
    data = json.loads(html.split("const DATA = ")[1].split(";\n")[0])
    for measure in ["height", "size", "band", "colour", "string"]:
        low, high = data[measure]
        assert low["value"] <= high["value"]
