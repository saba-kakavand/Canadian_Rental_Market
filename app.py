"""Canada's Rent Balloons: Streamlit dashboard. Run with `streamlit run app.py`."""

import random
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from balloons import balloon_html, unplaced_cities
from data_prep import BEDROOM_LABELS, BEDROOMS, build_tables, looks_ok, previous_year, year_from_filename

st.set_page_config(page_title="Canada's Rent Balloons", page_icon="🎈", layout="wide")

DATA_DIR = Path(__file__).parent / "data"
BIG_CITIES = ["Montréal", "Toronto", "Vancouver", "Calgary", "Edmonton", "Ottawa-Gatineau (Ont. part)"]
NAVY, ORANGE, GREY, STICK = "#1d2b4a", "#c8553d", "#c9c0b0", "#e4dccf"
METRICS = {  # label: (column, unit)
    "Average rent, all sizes (estimated)": ("rent_all", "$"),
    "Average 2-bedroom rent": ("rent_2bed", "$"),
    "2-bedroom rent change (1 year)": ("rent_change", "%"),
    "Vacancy rate": ("vacancy", "%"),
    "New-tenant premium": ("new_tenant_premium", "%"),
    "Turnover rate": ("turnover", "%"),
    "Wobble: change in the rent rise vs. last year": ("stability", "pts"),
}


@st.cache_data
def load(content):
    return build_tables(content)


def read_files():
    """{year: file content} from data/*.xlsx, or from uploads if the folder is empty."""
    files = {year_from_filename(p.name): p.read_bytes() for p in DATA_DIR.glob("*.xlsx")}
    if not files:
        st.title("🎈 Canada's Rent Balloons")
        uploads = st.file_uploader("Drop CMHC Rental Market Survey files (.xlsx, year in the file name)",
                                   type="xlsx", accept_multiple_files=True)
        files = {year_from_filename(f.name): f.getvalue() for f in uploads}
    files.pop(None, None)  # ignore files without a year in their name
    if not files:
        st.stop()
    return files


def lollipop(d, column, unit, city, reference):
    """One stick + dot per city, sorted; your city in orange, the big six in navy."""
    d = d.dropna(subset=[column]).sort_values(column)
    labels = [f"⭐ {c}" if c == city else c for c in d.centre]
    fig = go.Figure([
        go.Scatter(x=[v for value in d[column] for v in (0, value, None)],
                   y=[v for label in labels for v in (label, label, None)],
                   mode="lines", line=dict(color=STICK, width=4), hoverinfo="skip"),
        go.Scatter(x=d[column], y=labels, mode="markers", hovertemplate="%{y}: %{x:,.1f}<extra></extra>",
                   marker=dict(size=[20 if c == city else 13 for c in d.centre],
                               color=[ORANGE if c == city else NAVY if c in BIG_CITIES else GREY for c in d.centre])),
    ])
    if reference == reference:  # not NaN
        fig.add_vline(x=reference, line_dash="dash", annotation_text="Canada")
    fig.update_layout(showlegend=False)
    return style(fig, unit, len(d))


def dumbbell(labels, sitting, new):
    """Sitting-tenant rent (grey) and new-tenant rent (orange) joined by a stick."""
    fig = go.Figure([
        go.Scatter(x=[v for a, b in zip(sitting, new) for v in (a, b, None)],
                   y=[v for label in labels for v in (label, label, None)],
                   mode="lines", line=dict(color=STICK, width=5), hoverinfo="skip", showlegend=False),
        go.Scatter(x=sitting, y=labels, mode="markers", name="Stayed", marker=dict(color="#8a8a8a", size=13)),
        go.Scatter(x=new, y=labels, mode="markers", name="Just moved in", marker=dict(color=ORANGE, size=13)),
    ])
    fig.update_layout(legend=dict(orientation="h", y=1.02, yanchor="bottom"))
    return style(fig, "$", len(labels))


def style(fig, unit, rows):
    fig.update_layout(height=max(300, 24 * rows + 100), margin=dict(l=10, r=10, t=40, b=10),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(gridcolor="#eee8dd", tickprefix="$" if unit == "$" else "",
                     ticksuffix={"%": "%", "pts": " pts"}.get(unit, ""))
    return fig


# --- data: one table per year
years = {}
for year, content in read_files().items():
    years[year] = load(content)
    for problem in looks_ok(years[year][0]):
        st.warning(f"⚠️ {year} file: {problem}. CMHC may have changed the layout.")

# a missing previous year is rebuilt from the next file's `_prev` columns
partial = {year - 1 for year in years if year - 1 not in years}
for year in partial:
    years[year] = previous_year(*years[year + 1])

# --- sidebar
with st.sidebar:
    year = st.select_slider("📅 Year (October survey)", sorted(years), value=max(set(years) - partial))
    cities, national = years[year]
    names = sorted(cities.centre)
    if st.session_state.get("city") not in names:
        st.session_state.city = "Montréal" if "Montréal" in names else names[0]
    city = st.selectbox("📍 Your city", names, key="city")
    st.button("🎲 Surprise me!", width="stretch",
              on_click=lambda: st.session_state.update(city=random.choice(names)))
    only_big = st.toggle("Only the 6 big cities")


def pick(table):
    """The rows to show: everyone, or the big six plus your city."""
    return table[table.centre.isin(set(BIG_CITIES) | {city})] if only_big else table


# --- poster
if year in partial:
    st.info(f"ℹ️ {year} is rebuilt from the {year + 1} file, so there is no stability (string) data. "
            f"Add the {year} file to the data folder to fill it in.")
st.iframe(balloon_html({y: (pick(c), n) for y, (c, n) in years.items()}, year, city), height="content")
if unplaced_cities(cities):
    st.caption("📌 Not in the west-to-east list in balloons.py yet: " + ", ".join(unplaced_cities(cities)))

# --- dig deeper
st.header("🔍 Dig deeper")
tab_rank, tab_beds, tab_data = st.tabs(["🍭 Rank the cities", "🛏️ By bedrooms", "🗂️ The data"])

with tab_rank:
    label = st.radio("Compare", list(METRICS), horizontal=True)
    column, unit = METRICS[label]
    st.plotly_chart(lollipop(pick(cities), column, unit, city, national[column]), width="stretch")

with tab_beds:
    bedroom = st.radio("Bedrooms", BEDROOMS, index=2, horizontal=True, format_func=BEDROOM_LABELS.get)
    new, same = f"new_tenant_{bedroom}", f"same_tenant_{bedroom}"
    d = pick(cities).dropna(subset=[new, same]).sort_values(new)
    if d.empty:
        st.info(f"No new vs. sitting tenant rents for {year}.")
    else:
        labels = [f"⭐ {c}" if c == city else c for c in d.centre]
        st.plotly_chart(dumbbell(labels, d[same].tolist(), d[new].tolist()), width="stretch")

with tab_data:
    st.dataframe(cities, hide_index=True)
    st.download_button("⬇️ Download CSV", cities.to_csv(index=False), f"rent_by_city_{year}.csv", "text/csv")
