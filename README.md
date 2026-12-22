# COVID-19 Analysis: how the pandemic spread, peaked and killed

Python time-series analysis of the Johns Hopkins CSSE COVID-19 data (22 Jan 2020 to 9 Mar 2023): reshaping wide cumulative files into tidy data,
engineering epidemiological metrics, and testing the claims of the project guide against the data.

![Overview of the finished analysis](images/00_overview.png)

## Key findings

All numbers below are produced by code (`src/metrics.py`) when `build_readme.py` runs.

1. **Totals (9 Mar 2023):** **676.6 M confirmed cases and 6.88 M deaths**; overall case fatality rate (CFR) **1.02 %**.
2. **The biggest wave was not the deadliest.** Cases peaked on **24 Jan 2022** at 3.44 M a day (7-day average); deaths peaked on **26 Jan 2021** at 14,860 a day.
3. **By year:** 83.8 M cases and 1.90 M deaths in 2020; 371.7 M cases and 1.22 M deaths in 2022. Deaths per case fell from **2.27 % to 0.33 %** (two-proportion z = 1,944, p < 0.001).
4. **Most cases:** US 103.8 M, India 44.7 M, France 39.9 M, Germany 38.2 M, Brazil 37.1 M. **Most deaths:** US 1,124 k, Brazil 699 k, India 531 k, Russia 388 k, Mexico 333 k.
5. **Fatality differs a lot** (countries with more than 1 M cases): highest Peru 4.89 %, Mexico 4.45 %, Ecuador 3.41 %; lowest Singapore 0.08 %, Korea, South 0.11 %, New Zealand 0.11 %.
6. **India:** the Delta peak was 8 May 2021 (391 k cases a day), the Omicron peak 25 Jan 2022 (312 k a day). Deaths per case inside the two wave windows: 1.29 % (Delta) vs 0.64 % (Omicron).
7. **Deaths follow cases within about a week.** The strongest lagged Pearson correlation of world daily cases and deaths is at **7 days (r = 0.261)**; the 7-day averages peak at 5 days (r = 0.251). The daily bars repeat every 7 days because reporting follows a weekly cycle.
8. **US states** (deaths per 100k): highest Arizona 455, Oklahoma 454, Mississippi 449, West Virginia 444; lowest of the 51 entries (50 states and DC) is Hawaii (130). Rates differ across states (Kruskal-Wallis on county rates, p = 3.0e-215).
9. **The "recovered" series is unusable:** the last non-zero world total is 4 Aug 2021 and it is 0 on 9 Mar 2023, so no active-case series can be built.
10. **A data artefact to know about:** on 15 Jan 2023 China reported 59,961 deaths in a single day (a back-fill); it is the spike at the end of the death curve.

## Gallery

<p><img src="images/01_global_cases_deaths.png" width="49%" alt="Global cases and deaths"> <img src="images/02_year_by_year.png" width="49%" alt="Year by year"></p>

**Left, global:** cumulative and 7-day average, peaks annotated. **Right, by year:** cases, deaths and deaths per 100 cases.

<p><img src="images/03_top10_countries.png" width="49%" alt="Top 10 countries"> <img src="images/04_days_since_100th_case.png" width="49%" alt="Trajectories since the 100th case"></p>

**Left, countries:** top 10 by cases, deaths, deaths per million and CFR. **Right:** days since the 100th case (log scale) and world doubling time.

<p><img src="images/05_india_delta_vs_omicron.png" width="49%" alt="India Delta vs Omicron"> <img src="images/06_us_deaths_per_100k.png" width="49%" alt="US deaths per 100k by state"></p>

**Left, India:** Delta vs Omicron, cases, deaths and CFR over time. **Right, US:** deaths per 100k by state.

<p><img src="images/07_lagged_correlation.png" width="49%" alt="Lagged correlation"> <img src="images/08_month_seasonality.png" width="49%" alt="Month of year heat maps"></p>

**Left, lag:** cases vs deaths shifted 0 to 35 days. **Right:** month-of-year heat maps.

<p><img src="images/09_trend_around_peaks.png" width="49%" alt="Trends around peaks"> <img src="images/10_world_cases_per_million.png" width="49%" alt="World map of cases per million"></p>

**Left, trend significance** around the three main peaks. **Right, map:** cases per million people (colour capped at 600 k).

![US county map](images/12_us_county_deaths_per_100k.png)

**US counties:** deaths per 100k. Utah is blank on purpose: it reports deaths by health district, so its counties carry none (see the checks below).
The interactive versions (hover, and a month-by-month animation) are the HTML files in `outputs/`; GitHub shows them as source, so download and open them in a browser (they load plotly from a CDN).

## Deliverables

| Deliverable (guide section 8) | File |
|---|---|
| Notebook with narrative, asserts and charts (executed) | [covid_analysis.ipynb](covid_analysis.ipynb) |
| PNG / HTML charts | [outputs/](outputs/) (12 PNG, 3 interactive HTML) |
| README summary with key charts | this file |
| Guide copy, data profile, original licence | [PROJECT_GUIDE.md](PROJECT_GUIDE.md), [DATA_PROFILE.md](DATA_PROFILE.md), [LICENSE](LICENSE) |
| Cleaning and metric code | [src/covid.py](src/covid.py), [src/metrics.py](src/metrics.py) |
| Guide check values vs live results | [src/checks.py](src/checks.py), [tests/test_guide_checks.py](tests/test_guide_checks.py), [results/guide_checks.csv](results/guide_checks.csv) |
| Independent recomputation (standard library only) | [verify_independent.py](verify_independent.py), [results/independent_check.csv](results/independent_check.csv) |
| Notebook source and builders | [notebook_src.py](notebook_src.py), [build_notebook.py](build_notebook.py), [build_readme.py](build_readme.py), [run_all.sh](run_all.sh) |
| Raw data (hash-checked) | [data/](data/), [data/SHA256SUMS](data/SHA256SUMS) |

## Pipeline

```mermaid
flowchart LR
  A["data/*.csv<br/>JHU CSSE"] --> B["src/covid.py<br/>load, merge provinces, diff"]
  B --> C["src/metrics.py<br/>every derived number"]
  C --> D["notebook_src.py to<br/>covid_analysis.ipynb"]
  D --> G["outputs/ and images/<br/>PNG and HTML"]
  C --> E["src/checks.py + pytest<br/>guide check values"]
  A --> F["verify_independent.py<br/>standard library only"]
  E --> H["results/*.csv"]
  F --> H
  C --> I["build_readme.py<br/>README.md"]
  H --> I
  G --> I
```

## Checks

**Guide check values vs live results:** 69 claims from the guide are recomputed in `src/checks.py`; **68 match, 1 differ** (the difference is explained below). `tests/test_guide_checks.py` fails if any difference is unexplained or if a new one appears, and it re-runs the guide's own `assert` statements.

| Guide section | Checks | Match | Differ |
|---|---|---|---|
| 2 Dataset | 9 | 9 | 0 |
| 3 Cleaning | 7 | 7 | 0 |
| 5 Testing | 10 | 10 | 0 |
| 6 Observations | 43 | 42 | 1 |

| Id | Claim | Guide | Live | Explanation |
|---|---|---|---|---|
| O27 | Hawaii is still lowest if Population = 0 rows are dropped (guide rule 9) | Hawaii | Utah | Dropping the Population = 0 rows also drops their deaths. Utah's health-district rows carry Population = 0, so Utah falls to 106 per 100k (all deaths: 165) and Puerto Rico to 0 (all deaths: 155). The guide's Hawaii/455 values only reproduce when the deaths of those rows are kept and only the population is zero. |

**Independent recomputation:** `verify_independent.py` re-derives headline numbers with only the Python standard library (no pandas, numpy or scipy): totals, negative corrections, both world peaks, year-end totals, the CFR z statistic, the lag correlation, India's peaks and the US state rates. **26 of 26 agree** with the pipeline.

**Things the guide gets loosely, and what the data says**

- *Rule 9 (exclude `Population = 0` rows from per-capita rates)* cannot be applied by simply dropping the rows: they hold deaths too. 115 rows carry 19,525 deaths. Share of a state's deaths sitting in such rows: Utah 36 %, Illinois 12 %, Oklahoma 12 %. Dropping them turns Utah's rate from 165 into 106 (making it "lowest"), Oklahoma's from 454 into 399, and Puerto Rico's from 155 into 0. The guide's numbers (Arizona 455, Hawaii 130) only reproduce when all deaths are kept and divided by the state's population, which is what this project does.
- *"State rates range from 61 to 455 per 100k"*: the 61 is American Samoa, a territory. Among the 50 states and DC the range is 130 to 455.
- *"Deaths followed cases within about 1 to 3 weeks"* (recommendation 2) is wider than the data: the strongest correlation is at 7 days, r is 0.26 at 7 days, 0.24 at 14 and 0.21 at 21, and the whole relationship is weak (best r = 0.26).
- The global totals (676.57 M cases) include the 5 non-country rows of rule 7 (2,132 cases); the guide's own assert keeps them, the country tables drop them.
- Rule 11 flags countries with deaths above cases: Korea, North, Sudan, United Kingdom, on 302 country-days in total.
- Negative corrections: 171 of the case cells (0.074 %) and 199 death cells were clipped; clipping adds 851,329 cases to the daily sum.

**Choices of mine, not the guide's:** per-million rankings use countries with at least 1 M people; CFR rankings use countries with more than 1 M cases (as the guide does); India's wave windows are Mar-Sep 2021 and Dec 2021-Apr 2022; trend tests use 28 days either side of each peak; population comes from the JHU lookup table.

**Not verified:** the interactive HTML maps were generated and their PNG snapshots inspected, but the HTML pages themselves were not opened in several browsers; the independent check covers headline numbers, not every chart value; the lookup-table populations were not cross-checked with another source.

## How to open or rerun

- Read the results: open [covid_analysis.ipynb](covid_analysis.ipynb) on GitHub (outputs are saved), or the PNGs in `images/`.
- Rebuild everything from the raw CSVs (about two minutes):

```bash
./run_all.sh
```

`run_all.sh` verifies the data hashes, runs the tests and the independent check, executes the notebook, copies the charts to `images/` and rewrites this README. The map snapshots need Chrome's system libraries (see the comment at the top of the script).

## Data and licence

Johns Hopkins University CSSE COVID-19 Data Repository, time series files up to 9 Mar 2023, licensed CC BY 4.0 (<https://github.com/CSSEGISandData/COVID-19>). The five time-series files were checked against the project guide's copies with SHA-256 (`data/SHA256SUMS`); `UID_ISO_FIPS_LookUp_Table.csv` (population) and the county outline file `geojson-counties-fips.json` come from the public JHU and plotly repositories. The original `LICENSE` file is kept unchanged.
