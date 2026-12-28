# A data story of Canada's rental market

A Streamlit dashboard of CMHC's *Rental Market Survey* for 43 Canadian cities, from 2022 to 2026. Each city is a balloon that shows five numbers, and hovering it shows that city's story.

This was my Data Visualization Society mentorship project. After a big rent increase, I watched my neighbours move out one by one, and I wanted to know what is really happening in the rent market. My first charts were clear but single-purpose, and I wanted to *feel* the data. Rent should mean home and stability, but it is often unpredictable. I had been making lollipop charts, and when I turned one upright it looked like a balloon: it can grow with the rent, get darker when homes are hard to find, rise with the rent increase, and wobble when the rise jumps around from year to year (its string gets wavier and it sways more).

The poster opens with a house packed with balloons. Click it and it bursts, and the balloons fly out to their cities. Drag the dot along the time line at the top to move between 2022 and 2026, and the balloons float to their new height.

**Live app: [canadianrentalmarket.streamlit.app](https://canadianrentalmarket.streamlit.app/)**

![Balloon poster, October 2026](docs/balloons.png)

## Key findings

2022 to 2026, Canada:
- The 2-bedroom rent rise peaked in 2023 (+8.0%) and has slowed every year since: +5.2%, +5.0%, then +2.6% in 2026.
- Vacancy went the other way: from 1.5% in 2023 to 4.3% in 2026, so the balloons get lighter year after year.
- The average 2-bedroom rent still went from $1,302 in 2022 to $1,644 in 2026 (+26%), so the balloons also get bigger.

October 2026, compared with 2025:
- Rent rises slowed down almost everywhere. Canada went from +5.0% to +2.6%, and vacancy rose from 3.1% to 4.3%.
- Calgary is the only city where 2-bedroom rent went down (-1.6%), and it has the most empty homes (6.6%).
- Thunder Bay had the biggest rise (+8.8%).
- Saguenay and Sherbrooke were the most wobbly: their rise dropped from about +10% to under +4%, so their balloons sway the most.

October 2025:

- The biggest rent increases are in smaller Quebec and Atlantic cities: Saguenay (+10.9%), Sherbrooke (+9.8%) and St. John's (+7.6%), all with low vacancy (1.3% to 2.7%).
- Vancouver, Toronto and Kelowna have the highest average rent across all sizes (about $1,880 to $1,930), but their rent rose slowly (2.2% to 3.4%).
- Kelowna has the most empty homes (6.4% vacancy) and one of the smallest increases (+2.4%).
- Lower vacancy tends to go with bigger rent increases (correlation -0.4 across 34 cities). I found the same pattern in my notebook.

## How to read a balloon

| Part | Data | How to measure it |
|---|---|---|
| Height | 2-bedroom rent change in one year | % axis on the right, dashed line = Canadian average |
| Size | average 2-bedroom rent (CMHC) | twice the rent = twice as wide; dashed outline = Canada's average rent |
| Colour | vacancy rate (all sizes) | the fewer empty homes, the darker; one shade per 1%, and 5% or more is the lightest |
| Stripes (diagonal lines, top corner) | how much more new tenants pay than sitting tenants (2-bedrooms) | one line per 10%, rounded (21% = 2 lines); the hover card shows the exact % |
| String and sway | stability: change in the 2-bedroom rent increase vs. the year before | the bigger the change, the deeper the string's waves (every string has the same smooth rhythm) and the more the balloon sways: 1.5 px of wave depth and 0.5° of sway per point, with examples at 0/2/4 pts in the legend. A dashed string means there's no data for last year's rise, so there's nothing to compare |

After the house bursts, a short tour explains the five measures one at a time: each step lights up the lowest and highest city of the year and the matching part of the legend. The **How to read the balloons** page (the dark button at the end of the top bar) explains the same five measures any time, with a person holding two balloons. Hovering a part of the legend shows the tour card for just that part.

On a phone there is no legend or tour: you pick up to 5 cities and see their balloons side by side, with a table of the numbers below. The Dig deeper page is for bigger screens. On a laptop the legend is the column on the left. The boxes above the balloons point at the year's clearest stories: biggest rise, most expensive, most empty homes and most wobbly. They're picked from the data.

Hovering a balloon shows the exact numbers, last year's rise, how many homes got a new tenant, and the average rent for each apartment size:

<img src="docs/hover.png" alt="Hover card for Montréal" width="520">

Cities are ordered west to east. If CMHC hid a city's rent change, the city is left out of that year.

## What I did

1. Cleaning (`data_prep.py`). I used the same `load_table` as in my notebook. It keeps columns by position, turns text like `"1,346"` into numbers, makes hidden values (`**`) gaps, and separates cities from province and Canada totals. Column names have no year in them: `vacancy` is the file's year and `vacancy_prev` is the year before.
2. Average rent for all sizes. CMHC only publishes the city average for 2-bedrooms. Table 6.0 gives the rent for new and sitting tenants across all sizes, and the turnover rate is the share of units with a new tenant, so:

   `average rent = turnover × new-tenant rent + (1 − turnover) × sitting-tenant rent`

   I tested it on 2-bedrooms, where CMHC does publish the average: it's off by 0.7% for the typical city and 4.4% at worst. For rent *change* the same trick didn't work (it put Montréal at +15.6%, while CMHC's same-building change is +7.2%), so height and string use CMHC's official 2-bedroom change. I also tried a rise for each size by comparing the two yearly averages. For the same city, the sizes were often 8 points apart, and even the 2-bedroom number was about 2 points off CMHC's official one, so that's mostly noise. The 2-bedroom change is the only rise CMHC measures on the same apartments, which is why it's the only one I show. The files before 2025 only have new and sitting tenant rents for 2-bedrooms, so to keep every year comparable the size and band use 2-bedrooms too. Only the colour (vacancy) is for all apartments. The all-sizes estimate is still in the hover card and the Dig deeper tabs for 2025 and 2026, the years whose files have rent by size.
3. Years. The app loads every file in `data/` and reads the year from the file name. The poster opens on the latest year, and its time line switches between all of them. Each file also has last year's rent rise, which the string needs. The scales come from all the files, so the balloons stay comparable between years. Table 6.0 changed shape in 2025 (from 2-bedrooms only to every size), and `build_tables` reads both layouts.
4. Poster (`balloons.py` + `balloons.html`). Python puts the cities in west-to-east order and passes the numbers as JSON to a small SVG page, which `st.iframe` shows in the app.
5. Dig deeper (`app.py`, its own page in the top bar). A lollipop ranking for any measure (including "wobble", to compare every city's stability), new vs. sitting tenant rent by bedroom type, and the cleaned table as a CSV download.

## Files

```
app.py            Streamlit app: loads the years; pages for the poster, the guide and Dig deeper
guide.html        the "how to read a balloon" page, one measure per step
data_prep.py      cleans one CMHC file into a table per city
balloons.py       city positions (west to east) and data for the poster
balloons.html     draws the poster (SVG + JavaScript)
tests/test_data.py
notebooks/cmhc_analysis.ipynb   my original analysis with static charts
data/             the CMHC files (2022 to 2026)
```

## Run it

The CMHC files for 2022 to 2026 are in `data/`, so the app works as soon as it starts. To add a year, download *Rental Market Survey, Canada* from CMHC (Rental Market Report data tables), keep the year in the file name (e.g. `rmr-canada-2027-en.xlsx`) and put it in `data/`. If the folder is empty, the app asks you to upload the files instead.

### Streamlit Community Cloud (no install)

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and click **Create app**.
2. Repository `saba-kakavand/Canadian_Rental_Market`, branch `main`, main file `app.py`. Under **Advanced settings**, pick Python 3.12.
3. Click **Deploy**.
4. After a new commit, use **Manage app → ⋮ → Reboot app** if the change doesn't show up.

### GitHub Codespaces

On the repo page, click **Code → Codespaces → Create codespace on main**. The `.devcontainer` installs the requirements and starts the app, which opens in a preview tab.

### On my computer

The data is already in `data/`, so just run:

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

The app opens at http://localhost:8501.

## Test it

The tests compare the cleaned data with values I read straight from the 2025 file (Montréal $1,346, +7.2%, 2.9% vacancy; Canada $1,599, +5.0%, 3.1%). They also check that the all-sizes estimate stays close to CMHC's 2-bedroom average and that every city has a place on the west-to-east line. The last test checks that the 2026 file repeats the 2025 numbers in its "last year" columns.

```bash
pip install pytest
```

```bash
pytest
```

To check the app by hand, hover Montréal, check that the card matches its balloon, and turn on "Only the 6 big cities" under Dig deeper.

## Data

Canada Mortgage and Housing Corporation (CMHC), *Rental Market Survey, Canada*. All rights belong to CMHC. The files in `data/` are CMHC's, unchanged. Values CMHC hides appear as gaps, and its quality ratings (a to d) are not used.

## How it started

When I was checking the data I found myself lost in numbers. My first charts in the [notebook](notebooks/cmhc_analysis.ipynb) were the usual ones: a lollipop for ranking, a boxplot for distribution and a scatter plot for correlation. They answered questions, but they didn't give me a feeling for what is happening in the rent market. So I sketched a chart where each city is a balloon: colour for rent, size for vacancy, height for the rent rise and a wavy string for stability.

In the sketches, colour is the rent and size is vacancy. After testing a few versions I swapped them: bigger now means more expensive, and darker means homes are hard to find.

![My first sketch](docs/sketch.png)

## Thanks

To my mentor, Vishnuvardhan Reddy Kaithapuram, for helping me shape this from rough sketches into a working app, and to Juan Duran for testing the dashboard word by word.
