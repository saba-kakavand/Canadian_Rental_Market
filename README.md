# Canada's Rent Balloons

An interactive Streamlit dashboard of CMHC's *Rental Market Survey* for 43 Canadian cities. Each city is a balloon that shows five things at once, and hovering a balloon tells that city's story.

The idea comes from the house in *Up*: every city carries its rent around, and how steady the rent is decides whether people can stay put. I've watched neighbours move because of rent increases, so the balloons of cities with unsteady rent increases visibly wobble.

![Balloon poster, October 2025](docs/balloons.png)

**Key findings (October 2025)**
- The biggest rent increases are in smaller Quebec and Atlantic cities: Saguenay (+10.9%), Sherbrooke (+9.8%) and St. John's (+7.6%), all with low vacancy (1.3–2.7%).
- Vancouver, Toronto and Kelowna have the highest average rent across all sizes (about $1,880–1,930), but their rent rose slowly (2.2–3.4%).
- Kelowna has the most empty homes (6.4% vacancy) and one of the smallest increases (+2.4%).
- Lower vacancy tends to go with bigger rent increases (correlation −0.4 across 34 cities), the same pattern as in my notebook.

## How to read a balloon

| Part | Data | How to measure it |
|---|---|---|
| Height | 2-bedroom rent change in one year | % axis on the right, dashed line = Canada |
| Size | vacancy rate (all sizes) | dashed outline = Canada's vacancy; bigger than the outline = more empty homes than Canada |
| Colour | average rent, all sizes (estimated, see below) | $200–250 steps, matched to the swatches in the legend |
| Band (diagonal lines, top corner) | how much more new tenants pay than sitting tenants (all sizes) | one line per 10%, rounded (21% = 2 lines); the hover card shows the exact % |
| String and sway | stability: change in the 2-bedroom rent increase vs. the year before | 1.5 px of wave depth and 0.5° of sway per point, ruler at 0/2/4 pts. Steady cities barely move. |

Cities are ordered west to east. Cities whose rent change CMHC hid have no balloon (their name is greyed out).

## What I did

1. **Cleaning** (`data_prep.py`): the same `load_table` as in my notebook. It keeps columns by position, turns text like `"1,346"` into numbers, makes hidden values (`**`) gaps, and separates cities from province and Canada totals. Column names have no year in them: `vacancy` is the file's year and `vacancy_prev` is the year before.
2. **Average rent for all sizes:** CMHC only publishes the city average for 2-bedrooms. Table 6.0 gives the rent for new and sitting tenants across all sizes, and the turnover rate is the share of units with a new tenant, so:

   `average rent = turnover × new-tenant rent + (1 − turnover) × sitting-tenant rent`

   I checked this method on 2-bedrooms, where CMHC's official average exists: it's off by 0.7% for the typical city and by 4.4% at most. I did **not** use the same idea for rent *change*, because comparing two yearly averages put Montréal at +15.6% when CMHC's same-building change is +7.2%. Height and string therefore use CMHC's official 2-bedroom change.
3. **Several years:** every file in `data/` is loaded, and the year is read from the file name. Each file also contains the previous year's basic numbers, so if a year's file is missing it is rebuilt from the next one. All years share the same scales, so they can be compared.
4. **Poster** (`balloons.py` + `balloons.html`): Python puts the cities in west-to-east order and passes the numbers as JSON to a small SVG page, which `st.iframe` shows in the app.
5. **Dig deeper** (`app.py`): a lollipop ranking for any measure (including "wobble", to compare every city's stability), new vs. sitting tenant rent by bedroom type, and the cleaned table as a CSV download.

## Files

```
app.py            Streamlit app: loads the years, controls, poster, tabs
data_prep.py      cleans one CMHC file into a table per city
balloons.py       city positions (west to east) and data for the poster
balloons.html     draws the poster (SVG + JavaScript)
tests/test_data.py
notebooks/cmhc_analysis.ipynb   my original analysis with static charts
data/             CMHC files go here (not on GitHub)
```

## Run it

Put the CMHC file(s) in `data/` with the year in the name, e.g. `data/rmr-canada-2025-en.xlsx`. Without them, the app asks you to upload them.

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

## Test it

The tests check the cleaned data against values read directly from the 2025 file (Montréal $1,346, +7.2%, 2.9% vacancy; Canada $1,599, +5.0%, 3.1%), check that the all-sizes estimate stays close to CMHC's 2-bedroom average, and check that every city has a place on the west-to-east line. Tests that need the file are skipped if it isn't in `data/`.

```bash
pip install pytest
```

```bash
pytest
```

In the app, a quick manual check: hover Montréal (orange name) and compare with the numbers above, move the year slider, and turn on "Only the 6 big cities".

## Data

Canada Mortgage and Housing Corporation (CMHC), *Rental Market Survey, Canada*. All rights belong to CMHC. The data files are not included in this repo. Values CMHC hides appear as gaps, and its quality ratings (a–d) are not used.
