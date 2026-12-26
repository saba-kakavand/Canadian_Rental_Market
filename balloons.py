"""Prepare the data for the balloon poster (drawn in balloons.html)."""

import json
import re
import unicodedata
from pathlib import Path

TEMPLATE = Path(__file__).parent / "balloons.html"
PROVINCES = ["BC", "AB", "SK", "MB", "ON", "QC", "NB", "PE", "NS", "NL"]  # west -> east

# (province, longitude) per city, written in simple form (lowercase, no accents)
PLACES = {
    "victoria": ("BC", -123.37), "nanaimo": ("BC", -123.94), "vancouver": ("BC", -123.12),
    "abbotsford": ("BC", -122.30), "chilliwack": ("BC", -121.95), "kamloops": ("BC", -120.33),
    "kelowna": ("BC", -119.50), "prince george": ("BC", -122.75),
    "calgary": ("AB", -114.07), "edmonton": ("AB", -113.49), "red deer": ("AB", -113.81),
    "lethbridge": ("AB", -112.84), "medicine hat": ("AB", -110.68),
    "grande prairie": ("AB", -118.80), "wood buffalo": ("AB", -111.38),
    "saskatoon": ("SK", -106.67), "regina": ("SK", -104.62), "winnipeg": ("MB", -97.14),
    "thunder bay": ("ON", -89.25), "windsor": ("ON", -83.03), "sarnia": ("ON", -82.40),
    "london": ("ON", -81.25), "greater sudbury": ("ON", -80.99), "kitchener": ("ON", -80.49),
    "guelph": ("ON", -80.25), "brantford": ("ON", -80.26), "hamilton": ("ON", -79.87),
    "barrie": ("ON", -79.69), "toronto": ("ON", -79.38), "st catharines": ("ON", -79.24),
    "oshawa": ("ON", -78.86), "peterborough": ("ON", -78.32), "belleville": ("ON", -77.38),
    "kingston": ("ON", -76.48), "cornwall": ("ON", -74.73),
    "montreal": ("QC", -73.57), "saint jean sur richelieu": ("QC", -73.25), "granby": ("QC", -72.73),
    "trois rivieres": ("QC", -72.54), "drummondville": ("QC", -72.48), "sherbrooke": ("QC", -71.89),
    "quebec": ("QC", -71.21), "saguenay": ("QC", -71.06), "rimouski": ("QC", -68.52),
    "fredericton": ("NB", -66.64), "saint john": ("NB", -66.06), "moncton": ("NB", -64.78),
    "charlottetown": ("PE", -63.13), "halifax": ("NS", -63.57), "cape breton": ("NS", -60.19),
    "st johns": ("NL", -52.71),
}


def simple(name):
    """'Trois-Rivières' -> 'trois rivieres', "St. John's" -> 'st johns'."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"[^a-z ()]", "", name.replace("-", " "))
    return re.sub(r"\s+", " ", name).strip()


def find_place(name):
    """(province, longitude) for a CMHC centre name, or (None, None)."""
    s = simple(name)
    if s.startswith("ottawa gatineau"):  # CMHC splits it into an Ontario and a Quebec part
        return ("QC", -75.70) if "que" in s else ("ON", -75.70)
    return next((place for key, place in PLACES.items() if s.startswith(key)), (None, None))


def unplaced_cities(cities):
    return [name for name in cities.centre if find_place(name)[0] is None]


def number(value):
    """NaN (hidden by CMHC) -> None, which JavaScript reads as null."""
    return None if value != value else round(float(value), 2)


def city_rows(cities):
    rows = []
    for _, c in cities.iterrows():
        province, longitude = find_place(c.centre)
        rows.append({
            "name": c.centre,
            "province": province or "?",
            "order": [PROVINCES.index(province) if province else 99, longitude or 0],
            "change": number(c.rent_change),                         # height
            "vacancy": number(c.vacancy),                            # size
            "rent": number(c.rent_2bed),                             # colour
            "premium": number(c.new_tenant_premium),                 # band
            "swing": number(c.stability),                            # string and sway
            # extra lines in the hover card
            "change_prev": number(c.rent_change_prev),
            "turnover": number(c.turnover),
            "by_size": [number(c[f"rent_est_{b}"]) for b in ["studio", "1bed", "2bed", "3bed"]],
        })
    return rows


def balloon_html(years, year):
    """The poster page. All years go in: the year bar switches between them, on the same scales."""
    data = {
        "year": year,
        "provinces": PROVINCES,
        "years": {str(y): {"cities": city_rows(c),
                           "canada": {"change": number(n.rent_change), "rent": number(n.rent_2bed),
                                      "vacancy": number(n.vacancy),
                                      "premium": number(n.new_tenant_premium), "swing": number(n.stability)}}
                  for y, (c, n) in years.items()},
    }
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")  # keep </script> out of the data
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", text)



GUIDE = Path(__file__).parent / "guide.html"


def guide_html(cities, national, year):
    """The 'how to read a balloon' page: for each measure, the lowest and highest city of the year."""
    cities = cities.dropna(subset=["rent_change"])          # the cities that are on the poster

    def pair(column):
        d = cities.dropna(subset=[column]).sort_values(column)
        low, high = d.iloc[0], d.iloc[-1]
        return [{"name": low.centre, "value": number(low[column])}, {"name": high.centre, "value": number(high[column])}]

    def whole(name):                                        # every measure of one city, for the last step
        c = cities[cities.centre == name].iloc[0]
        return {"name": name, "change": number(c.rent_change), "vacancy": number(c.vacancy), "rent": number(c.rent_2bed),
                "premium": number(c.new_tenant_premium), "swing": number(c.stability)}

    height = pair("rent_change")
    data = {"year": year, "together": [whole(height[0]["name"]), whole(height[1]["name"])], "height": height, "size": pair("vacancy"), "band": pair("new_tenant_premium"),
            "colour": pair("rent_2bed"), "string": pair("stability"),
            "canada": {"change": number(national.rent_change), "vacancy": number(national.vacancy), "rent": number(national.rent_2bed),
                       "premium": number(national.new_tenant_premium), "swing": number(national.stability)}}
    return GUIDE.read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False))
