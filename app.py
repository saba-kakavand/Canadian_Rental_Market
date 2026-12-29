"""A data story of Canada's rental market: Streamlit dashboard. Run with `streamlit run app.py`."""

from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from balloons import balloon_html, guide_html, unplaced_cities
from data_prep import BEDROOM_LABELS, BEDROOMS, build_tables, looks_ok, year_from_filename

st.set_page_config(page_title="Canada's rental market", page_icon="🎈", layout="wide")

DATA_DIR = Path(__file__).parent / "data"
BIG_CITIES = ["Montréal", "Toronto", "Vancouver", "Calgary", "Edmonton", "Ottawa-Gatineau (Ont. part)"]
NAVY, ORANGE, GREY, STICK = "#1d2b4a", "#c8553d", "#93a9bd", "#bcd6ea"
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
        st.title("A data story of Canada's rental market")
        uploads = st.file_uploader("Drop CMHC Rental Market Survey files (.xlsx, year in the file name)",
                                   type="xlsx", accept_multiple_files=True)
        files = {year_from_filename(f.name): f.getvalue() for f in uploads}
    files.pop(None, None)  # ignore files without a year in their name
    if not files:
        st.stop()
    return files


def lollipop(d, column, unit, reference):
    """One stick + dot per city, sorted; the big six in navy."""
    d = d.dropna(subset=[column]).sort_values(column)
    labels = list(d.centre)
    fig = go.Figure([
        go.Scatter(x=[v for value in d[column] for v in (0, value, None)],
                   y=[v for label in labels for v in (label, label, None)],
                   mode="lines", line=dict(color=STICK, width=4), hoverinfo="skip"),
        go.Scatter(x=d[column], y=labels, mode="markers", hovertemplate="%{y}: %{x:,.1f}<extra></extra>",
                   marker=dict(size=13, color=[NAVY if c in BIG_CITIES else GREY for c in d.centre])),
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
    fig.update_layout(height=max(300, 24 * rows + 100), margin=dict(l=10, r=10, t=24, b=10), font_family="Inter",
                      dragmode=False,  # so a finger on the chart scrolls the page instead of zooming
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    fig.update_yaxes(range=[-0.7, rows - 0.3])  # no empty space above the first city
    fig.update_xaxes(gridcolor="#c2d9ea", tickprefix="$" if unit == "$" else "",
                     ticksuffix={"%": "%", "pts": " pts"}.get(unit, ""))
    return fig


# --- data: one table per year
years = {}
for year, content in read_files().items():
    years[year] = load(content)
    for problem in looks_ok(years[year][0]):
        st.warning(f"⚠️ {year} file: {problem}. CMHC may have changed the layout.")

def poster_page():
    """The first page: only the poster (it opens on the latest year; its time line switches years)."""
    st.html("<style>[data-testid='stMainBlockContainer'] { padding-top: 3.5rem; }</style>")  # title closer to the top
    st.iframe(balloon_html(years, max(years)), height="content")
    unplaced = sorted({name for c, _ in years.values() for name in unplaced_cities(c)})
    if unplaced:
        st.caption("📌 Not in the west-to-east list in balloons.py yet: " + ", ".join(unplaced))


def guide_page():
    """How to read a balloon: one measure at a time, with real cities from the latest year."""
    st.html("<style>[data-testid='stMainBlockContainer'] { padding-top: 3.5rem; }</style>")
    st.iframe(guide_html(*years[max(years)], max(years)), height="content")


def dig_page():
    """Second page: rankings, bedrooms and the cleaned table, for one year."""
    st.subheader("🔍 Dig deeper")
    year = st.segmented_control("Year", sorted(years), default=max(years)) or max(years)
    cities, national = years[year]
    only_big = st.toggle("Only the 6 big cities")
    shown = cities[cities.centre.isin(BIG_CITIES)] if only_big else cities
    tab_rank, tab_beds, tab_data = st.tabs(["🍭 Rank the cities", "🛏️ By bedrooms", "🗂️ The data"])

    with tab_rank:
        available = [m for m, (col, _) in METRICS.items() if shown[col].notna().any()]  # older files have fewer measures
        label = st.radio("Compare", available, horizontal=True)
        column, unit = METRICS[label]
        st.plotly_chart(lollipop(shown, column, unit, national[column]), width="stretch")

    with tab_beds:
        bedroom = st.radio("Bedrooms", BEDROOMS, index=2, horizontal=True, format_func=BEDROOM_LABELS.get)
        new, same = f"new_tenant_{bedroom}", f"same_tenant_{bedroom}"
        d = shown.dropna(subset=[new, same]).sort_values(new)
        if d.empty:
            st.info(f"No new vs. sitting tenant rents for {year}.")
        else:
            st.plotly_chart(dumbbell(list(d.centre), d[same].tolist(), d[new].tolist()), width="stretch")

    with tab_data:
        st.dataframe(cities, hide_index=True)
        st.download_button("⬇️ Download CSV", cities.to_csv(index=False), f"rent_by_city_{year}.csv", "text/csv")


# top bar: bigger text for all three pages; "how to read" is a dark pill with a red question mark
# sky gradient: a little darker at the top of the screen, fading slowly to light blue
st.html("""<style>[data-testid='stApp'] { background: linear-gradient(180deg, #b6d3eb 0%, #d6e9f6 55%, #e3f0f9 100%) fixed; }
[data-testid='stHeader'] { background: #b6d3eb; }</style>""")
st.html("""<style>a[data-testid='stTopNavLink'] * { font-size: 19px !important; }
a[data-testid='stTopNavLink'][href$='how-to-read'] { background: #1d2b4a; border-radius: 999px; padding: 2px 16px; }
a[data-testid='stTopNavLink'][href$='how-to-read'] * { color: #fff !important; }
a[data-testid='stTopNavLink'][href$='how-to-read'] p::after { content: "?"; color: #ff6b57 !important; font-weight: 800; margin-left: 2px; }</style>""")

# three pages in the top bar: the poster, the details, and how to read a balloon
pages = [st.Page(poster_page, title="Balloons", icon="🎈", default=True),
         st.Page(dig_page, title="Dig deeper", icon="🔍"),
         st.Page(guide_page, title="How to read the balloons", url_path="how-to-read")]
page = st.navigation(pages, position="top")

# phones: Streamlit hides the top bar behind a ">>" there (768px is its limit). Show two links on the page instead:
# the balloons and how to read them. "Dig deeper" is only for bigger screens.
st.html("""<style>.st-key-phone_links { display: none; }
@media (max-width: 768px) {
  .st-key-phone_links { display: flex; flex-wrap: nowrap; justify-content: center; gap: 4px; }
  /* "How to read a balloon" is the same navy button with a red question mark as in the laptop's top bar */
  .st-key-phone_links a[href$='how-to-read'] { background: #1d2b4a !important; border-radius: 999px; padding: 6px 16px; }
  .st-key-phone_links a[href$='how-to-read'] * { color: #fff !important; font-weight: 700; }
  .st-key-phone_links a[href$='how-to-read'] p::after { content: "?"; color: #ff6b57 !important; font-weight: 800; margin-left: 2px; }
  .st-key-phone_links p { font-size: min(14px, 3.6vw) !important; white-space: nowrap; }
  .st-key-phone_links a { padding: 4px 6px; }
  [data-testid='stMainBlockContainer'] { padding: 4.4rem .75rem 2rem !important; }
  [data-testid="stExpandSidebarButton"] { display: none !important; }
  .modebar { display: none !important; }
  [data-testid='stMainBlockContainer'] [data-testid='stIFrame'] { width: 100vw !important; margin-left: -.75rem; }
}</style>""")
with st.container(key="phone_links", horizontal=True):
    st.page_link(pages[0], label="Balloons")
    st.page_link(pages[2], label="How to read a balloon")

page.run()
