# Canada's Rent Balloons

A Streamlit dashboard of CMHC's *Rental Market Survey* for 43 Canadian cities. Each city is a balloon that shows five numbers, and hovering it shows that city's story.

I got the idea from the house in *Up*: every city carries its rent around, and how steady that rent is decides whether people can stay put. My neighbours moved because of rent increases, so in cities where the rent rise jumps around from year to year, the balloon wobbles.

![Balloon poster, October 2025](docs/balloons.png)

## How it started

When I was checking the data I found myself lost in numbers. My first charts in the [notebook](notebooks/cmhc_analysis.ipynb) were the usual ones: a lollipop for ranking, a boxplot for distribution and a scatter plot for correlation. They answered questions, but they didn't give me a feeling for what is happening in the rent market. So I sketched a chart where each city is a balloon: colour for rent, size for vacancy, height for the rent rise and a wavy string for stability.

![My first sketch](docs/sketch.png)

## Key findings

October 2026, compared with 2025:
- Rent rises slowed down almost everywhere. Canada went from +5.0% to +2.6%, and vacancy rose from 3.1% to 4.3%.
- Calgary is the only city where 2-bedroom rent went down (-1.6%), and it has the most empty homes (6.6%).
- Thunder Bay had the biggest rise (+8.8%).
- Saguenay and Sherbrooke were the most wobbly: their rise dropped from about +10% to under +4%.

October 2025:

- The biggest rent increases are in smaller Quebec and Atlantic cities: Saguenay (+10.9%), Sherbrooke (+9.8%) and St. John's (+7.6%), all with low vacancy (1.3% to 2.7%).
- Vancouver, Toronto and Kelowna have the highest average rent across all sizes (about $1,880 to $1,930), but their rent rose slowly (2.2% to 3.4%).
- Kelowna has the most empty homes (6.4% vacancy) and one of the smallest increases (+2.4%).
- Lower vacancy tends to go with bigger rent increases (correlation -0.4 across 34 cities). I found the same pattern in my notebook.

## How to read a balloon

| Part | Data | How to measure it |
|---|---|---|
| Height | 2-bedroom rent change in one year | % axis on the right, dashed line = Canada |
| Size | vacancy rate (all sizes) | dashed outline = Canada's vacancy; bigger than the outline = more empty homes than Canada |
| Colour | average rent, all sizes (estimated, see below) | $200 or $250 steps, matched to the swatches in the legend |
| Band (diagonal lines, top corner) | how much more new tenants pay than sitting tenants (all sizes) | one line per 10%, rounded (21% = 2 lines); the hover card shows the exact % |
| String and sway | stability: change in the 2-bedroom rent increase vs. the year before | 1.5 px of wave depth and 0.5° of sway per point, with examples at 0/2/4 pts in the legend. A dashed string means CMHC hid last year's rise, so there's nothing to compare |

The legend is the column on the left. The boxes above the balloons point at the year's clearest stories: biggest rise, most expensive, most empty homes and most wobbly. They're picked from the data, so they change with the year. All years share the same scales, so when a later year has a city with more empty homes (Kelowna, 8.1% in 2026), every balloon gets a little smaller.

Hovering a balloon shows the exact numbers, last year's rise, how many homes got a new tenant, and the average rent for each apartment size:

<img src="docs/hover.png" alt="Hover card for Montréal" width="520">

Cities are ordered west to east. If CMHC hid a city's rent change, the city has no balloon and its name is grey.

## What I did

1. Cleaning (`data_prep.py`). I used the same `load_table` as in my notebook. It keeps columns by position, turns text like `"1,346"` into numbers, makes hidden values (`**`) gaps, and separates cities from province and Canada totals. Column names have no year in them: `vacancy` is the file's year and `vacancy_prev` is the year before.
2. Average rent for all sizes. CMHC only publishes the city average for 2-bedrooms. Table 6.0 gives the rent for new and sitting tenants across all sizes, and the turnover rate is the share of units with a new tenant, so:

   `average rent = turnover × new-tenant rent + (1 − turnover) × sitting-tenant rent`

   I tested it on 2-bedrooms, where CMHC does publish the average: it's off by 0.7% for the typical city and 4.4% at worst. For rent *change* the same trick didn't work (it put Montréal at +15.6%, while CMHC's same-building change is +7.2%), so height and string use CMHC's official 2-bedroom change. I also tried a rise for each size by comparing the two yearly averages. For the same city, the sizes were often 8 points apart, and even the 2-bedroom number was about 2 points off CMHC's official one, so that's mostly noise. The 2-bedroom change is the only rise CMHC measures on the same apartments, which is why it's the only one I show. Everything else on the poster (colour, size, band) is for all sizes.
3. Several years. The app loads every file in `data/` and reads the year from the file name. Each file also has last year's basic numbers, so a missing year is rebuilt from the next file. All years use the same scales, so you can compare them.
4. Poster (`balloons.py` + `balloons.html`). Python puts the cities in west-to-east order and passes the numbers as JSON to a small SVG page, which `st.iframe` shows in the app.
5. Dig deeper (`app.py`). A lollipop ranking for any measure (including "wobble", to compare every city's stability), new vs. sitting tenant rent by bedroom type, and the cleaned table as a CSV download.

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

The CMHC files are not in this repo. Download *Rental Market Survey, Canada* from CMHC (Rental Market Report data tables) and keep the year in the file name, e.g. `rmr-canada-2025-en.xlsx`. I use the 2025 and 2026 files, which give 2024 to 2026 (2024 comes from the 2025 file's "last year" columns, so it has no wobble). The app reads every file in `data/`, or asks you to upload them if the folder is empty.

### Streamlit Community Cloud (no install)

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and click **Create app**.
2. Repository `saba-kakavand/Canadian_Rental_Market`, branch `main`, main file `app.py`. Under **Advanced settings**, pick Python 3.12.
3. Click **Deploy**, then drop both CMHC files into the upload box.
4. After a new commit, use **Manage app → ⋮ → Reboot app** if the change doesn't show up.

### GitHub Codespaces

On the repo page, click **Code → Codespaces → Create codespace on main**. The `.devcontainer` installs the requirements and starts the app, which opens in a preview tab.

### On my computer

Put the file(s) in `data/`, then:

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

The app opens at http://localhost:8501.

## Test it

The tests compare the cleaned data with values I read straight from the 2025 file (Montréal $1,346, +7.2%, 2.9% vacancy; Canada $1,599, +5.0%, 3.1%). They also check that the all-sizes estimate stays close to CMHC's 2-bedroom average and that every city has a place on the west-to-east line. Tests that need the file are skipped if it isn't in `data/`.

```bash
pip install pytest
```

```bash
pytest
```

To check the app by hand, hover Montréal (orange name) and compare with the numbers above, move the year slider, and turn on "Only the 6 big cities".

## Data

Canada Mortgage and Housing Corporation (CMHC), *Rental Market Survey, Canada*. All rights belong to CMHC. The data files are not included in this repo. Values CMHC hides appear as gaps, and its quality ratings (a to d) are not used.
