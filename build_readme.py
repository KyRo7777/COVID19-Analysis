"""Writes README.md. Every number is read from src/metrics.py or results/*.csv, none is typed by hand."""
import sys

import pandas as pd

sys.path.insert(0, "src")
from metrics import compute  # noqa: E402

K, T = compute()
ck = pd.read_csv("results/guide_checks.csv").fillna("")
ic = pd.read_csv("results/independent_check.csv")
yr, ct, lag = T["years"], T["countries"], T["lag"]


def D(s): return pd.Timestamp(s).strftime("%-d %b %Y")
def M(v, d=1): return f"{v/1e6:,.{d}f} M"
def P(pairs, f): return ", ".join(f(c, v) for c, v in pairs)


n, nm, nd = len(ck), int((ck.status == "match").sum()), int((ck.status == "differs").sum())
sec = ck.groupby("section").status.agg(total="count", match=lambda s: int((s == "match").sum())).reset_index()
sec_rows = "\n".join(f"| {r.section} | {r.total} | {r.match} | {r.total - r.match} |" for r in sec.itertuples())
diff_rows = "\n".join(f"| {r.id} | {r.claim} | {r.guide} | {r.live} | {r.note} |" for r in ck[ck.status == "differs"].itertuples())
ni, nip = len(ic), int(ic.ok.sum())
cn = K["china_backfill_deaths"]
import pathlib
npng, nhtml = len(list(pathlib.Path("outputs").glob("*.png"))), len(list(pathlib.Path("outputs").glob("*.html")))
top3 = K["us_pop0_share_top3"]

README = f"""# COVID-19 Analysis: how the pandemic spread, peaked and killed

Python time-series analysis of the Johns Hopkins CSSE COVID-19 data ({D(K['first_date'])} to {D(K['last_date'])}): reshaping wide cumulative files into tidy data,
engineering epidemiological metrics, and testing the claims of the project guide against the data.

![Overview of the finished analysis](images/00_overview.png)

## Key findings

All numbers below are produced by code (`src/metrics.py`) when `build_readme.py` runs.

1. **Totals ({D(K['last_date'])}):** **{M(K['world_cases'])} confirmed cases and {M(K['world_deaths'], 2)} deaths**; overall case fatality rate (CFR) **{K['world_cfr_pct']:.2f} %**.
2. **The biggest wave was not the deadliest.** Cases peaked on **{D(K['peak_cases_date'])}** at {K['peak_cases']/1e6:.2f} M a day (7-day average); deaths peaked on **{D(K['peak_deaths_date'])}** at {K['peak_deaths']:,.0f} a day.
3. **By year:** {M(yr.new_cases[0])} cases and {M(yr.new_deaths[0], 2)} deaths in 2020; {M(yr.new_cases[2])} cases and {M(yr.new_deaths[2], 2)} deaths in 2022. Deaths per case fell from **{K['cfr_2020_pct']:.2f} % to {K['cfr_2022_pct']:.2f} %** (two-proportion z = {K['z_cfr']:,.0f}, p < 0.001).
4. **Most cases:** {P(K['top5_cases'], lambda c, v: f"{c} {v/1e6:.1f} M")}. **Most deaths:** {P(K['top5_deaths'], lambda c, v: f"{c} {v/1e3:,.0f} k")}.
5. **Fatality differs a lot** (countries with more than 1 M cases): highest {P(K['cfr_high3'], lambda c, v: f"{c} {v:.2f} %")}; lowest {P(K['cfr_low3'], lambda c, v: f"{c} {v:.2f} %")}.
6. **India:** the Delta peak was {D(K['india_delta_date'])} ({K['india_delta_cases']/1e3:,.0f} k cases a day), the Omicron peak {D(K['india_omicron_date'])} ({K['india_omicron_cases']/1e3:,.0f} k a day). Deaths per case inside the two wave windows: {K['india_delta_wave_cfr_pct']:.2f} % (Delta) vs {K['india_omicron_wave_cfr_pct']:.2f} % (Omicron).
7. **Deaths follow cases within about a week.** The strongest lagged Pearson correlation of world daily cases and deaths is at **{K['lag_best']} days (r = {K['lag_r']:.3f})**; the 7-day averages peak at {K['lag7_best']} days (r = {K['lag7_r']:.3f}). The daily bars repeat every 7 days because reporting follows a weekly cycle.
8. **US states** (deaths per 100k): highest {P(K['us_top4'], lambda c, v: f"{c} {v:.0f}")}; lowest of the {K['us_n_states']} entries (50 states and DC) is {K['us_low1'][0]} ({K['us_low1'][1]:.0f}). Rates differ across states (Kruskal-Wallis on county rates, p = {K['kw_p']:.1e}).
9. **The "recovered" series is unusable:** the last non-zero world total is {D(K['recovered_last_nonzero'])} and it is 0 on {D(K['last_date'])}, so no active-case series can be built.
10. **A data artefact to know about:** on {D(K['china_backfill_date'])} China reported {cn:,.0f} deaths in a single day (a back-fill); it is the spike at the end of the death curve.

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

**US counties:** deaths per 100k. {', '.join(K['map_blank_states'])} is blank on purpose: it reports deaths by health district, so its counties carry none (see the checks below).
The interactive versions (hover, and a month-by-month animation) are the HTML files in `outputs/`; GitHub shows them as source, so download and open them in a browser (they load plotly from a CDN).

## Deliverables

| Deliverable (guide section 8) | File |
|---|---|
| Notebook with narrative, asserts and charts (executed) | [covid_analysis.ipynb](covid_analysis.ipynb) |
| PNG / HTML charts | [outputs/](outputs/) ({npng} PNG, {nhtml} interactive HTML) |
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

**Guide check values vs live results:** {n} claims from the guide are recomputed in `src/checks.py`; **{nm} match, {nd} differ** (the difference is explained below). `tests/test_guide_checks.py` fails if any difference is unexplained or if a new one appears, and it re-runs the guide's own `assert` statements.

| Guide section | Checks | Match | Differ |
|---|---|---|---|
{sec_rows}

| Id | Claim | Guide | Live | Explanation |
|---|---|---|---|---|
{diff_rows}

**Independent recomputation:** `verify_independent.py` re-derives headline numbers with only the Python standard library (no pandas, numpy or scipy): totals, negative corrections, both world peaks, year-end totals, the CFR z statistic, the lag correlation, India's peaks and the US state rates. **{nip} of {ni} agree** with the pipeline.

**Things the guide gets loosely, and what the data says**

- *Rule 9 (exclude `Population = 0` rows from per-capita rates)* cannot be applied by simply dropping the rows: they hold deaths too. {K['us_pop0_rows']} rows carry {K['us_pop0_deaths']:,} deaths. Share of a state's deaths sitting in such rows: {P(top3, lambda c, v: f"{c} {100*v:.0f} %")}. Dropping them turns Utah's rate from {K['us_utah_rate_all']:.0f} into {K['us_utah_rate_excl']:.0f} (making it "lowest"), Oklahoma's from {K['us_ok_rate_all']:.0f} into {K['us_ok_rate_excl']:.0f}, and Puerto Rico's from {K['us_pr_rate_all']:.0f} into {K['us_pr_rate_excl']:.0f}. The guide's numbers (Arizona 455, Hawaii 130) only reproduce when all deaths are kept and divided by the state's population, which is what this project does.
- *"State rates range from 61 to 455 per 100k"*: the 61 is American Samoa, a territory. Among the 50 states and DC the range is {K['us_low1'][1]:.0f} to {K['us_top4'][0][1]:.0f}.
- *"Deaths followed cases within about 1 to 3 weeks"* (recommendation 2) is wider than the data: the strongest correlation is at {K['lag_best']} days, r is {lag[7]:.2f} at 7 days, {lag[14]:.2f} at 14 and {lag[21]:.2f} at 21, and the whole relationship is weak (best r = {K['lag_r']:.2f}).
- The global totals ({M(K['world_cases'], 2)} cases) include the {len(K['noncountry_rows'])} non-country rows of rule 7 ({K['noncountry_cases']:,} cases); the guide's own assert keeps them, the country tables drop them.
- Rule 11 flags countries with deaths above cases: {', '.join(K['deaths_gt_conf_countries'])}, on {K['deaths_gt_conf_country_days']:,} country-days in total.
- Negative corrections: {K['neg_cells']} of the case cells ({K['neg_cells_pct']:.3f} %) and {K['neg_death_cells']} death cells were clipped; clipping adds {K['clip_added']:,.0f} cases to the daily sum.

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
"""
open("README.md", "w", encoding="utf-8").write(README)
print("README.md written,", len(README), "characters")
