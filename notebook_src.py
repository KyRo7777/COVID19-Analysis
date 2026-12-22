# %% [markdown]
# # COVID-19 retrospective from the Johns Hopkins CSSE time series
# **Author: KyRo7777** · Data: JHU CSSE COVID-19 Data Repository (CC BY 4.0), 22 Jan 2020 – 9 Mar 2023 ·
# every number below is produced by code in this notebook (`src/metrics.py`); nothing is typed in by hand.
#
# **Questions:** (1) global totals and wave peaks, (2) hardest-hit countries and fatality rates, (3) India's Delta vs Omicron waves,
# (4) how long deaths follow cases, (5) which US states had the highest death rates per 100k.

# %%
import sys, json, pathlib, urllib.request
sys.path.insert(0, "src")
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, matplotlib.ticker as mt, matplotlib.dates as mdates
import plotly.express as px
from IPython.display import Markdown, display
from covid import *
from metrics import compute, TERRITORIES, DELTA, OMICRON

OUT = pathlib.Path("outputs"); OUT.mkdir(exist_ok=True)
C_CASE, C_DEATH, C_GREY, C_ACC, C_OK = "#1f6fb2", "#b8302a", "#6b7280", "#d98e04", "#2f855a"
plt.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": "#e5e7eb", "grid.linewidth": .8,
                     "axes.titleweight": "bold", "axes.titlesize": 12, "axes.labelsize": 10.5, "font.size": 10})
K, T = compute()
def M(v, d=1): return f"{v/1e6:,.{d}f} M"
def save(fig, name):
    fig.savefig(OUT / name, dpi=130, facecolor="white", bbox_inches="tight"); plt.show()
def datefmt(ax, fmt="%b %Y", every=6):
    loc = mdates.YearLocator() if every == 12 else mdates.MonthLocator(bymonth=range(1, 13, every))
    ax.xaxis.set_major_locator(loc); ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
def kfmt(v, _): return f"{v/1e6:g}M" if abs(v) >= 1e6 else f"{v/1e3:g}k"
def mfmt(div, suffix): return mt.FuncFormatter(lambda v, _: f"{v/div:g}{suffix}")

# %% [markdown]
# ## Overview

# %%
ws, yr, ct, ind = T["world"], T["years"], T["countries"], T["india"]
fig = plt.figure(figsize=(14, 9.4), constrained_layout=True)
gs = fig.add_gridspec(3, 3, height_ratios=[.42, 1.6, 1.5])
for i, (big, small, col) in enumerate([(M(K["world_cases"]), "confirmed cases", C_CASE), (M(K["world_deaths"], 2), "deaths", C_DEATH),
                                       (f"{K['world_cfr_pct']:.2f} %", "overall case fatality rate", C_ACC)]):
    a = fig.add_subplot(gs[0, i]); a.axis("off")
    a.text(.5, .6, big, ha="center", va="center", fontsize=30, fontweight="bold", color=col); a.text(.5, .1, small, ha="center", fontsize=12, color="#374151")
a = fig.add_subplot(gs[1, :]); b = a.twinx()
a.fill_between(ws.index, ws.new_cases7 / 1e6, color=C_CASE, alpha=.22); a.plot(ws.index, ws.new_cases7 / 1e6, color=C_CASE, lw=1.8)
b.plot(ws.index, ws.new_deaths7 / 1e3, color=C_DEATH, lw=1.8); b.grid(False); b.spines["right"].set_visible(True)
a.set_ylabel("Cases per day (millions)", color=C_CASE); b.set_ylabel("Deaths per day (thousands)", color=C_DEATH); datefmt(a, "%Y", 12)
pc, pdh = pd.Timestamp(K["peak_cases_date"]), pd.Timestamp(K["peak_deaths_date"])
a.set_title(f"World, 7-day averages: cases peaked {pc:%b %Y}, deaths peaked {pdh:%b %Y}", loc="left", fontsize=13)
a.annotate(f"cases {pc:%d %b %Y}", xy=(pc, K["peak_cases"] / 1e6), xytext=(25, -4), textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontweight="bold", color=C_CASE)
b.annotate(f"deaths {pdh:%d %b %Y}", xy=(pdh, K["peak_deaths"] / 1e3), xytext=(40, -2), textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontweight="bold", color=C_DEATH)
a = fig.add_subplot(gs[2, 0]); bb = a.bar(["2020", "2021", "2022", "2023*"], yr.cfr_pct, color=C_ACC, width=.65); a.bar_label(bb, fmt="%.2f", padding=2, fontweight="bold")
a.set_title("Deaths per 100 cases, by year", loc="left"); a.margins(y=.15); a.grid(axis="x", visible=False)
a = fig.add_subplot(gs[2, 1]); a.fill_between(ind.index, ind.new_cases7 / 1e3, color=C_CASE, alpha=.22); a.plot(ind.index, ind.new_cases7 / 1e3, color=C_CASE, lw=1.8)
for nm in ("delta", "omicron"):
    d = pd.Timestamp(K[f"india_{nm}_date"]); a.plot(d, K[f"india_{nm}_cases"] / 1e3, "o", color=C_DEATH)
    a.annotate(f"{nm.title()}\n{K[f'india_{nm}_cases']/1e3:,.0f}k", xy=(d, K[f"india_{nm}_cases"] / 1e3), xytext=(-62 if nm == "delta" else 8, -6), textcoords="offset points", fontsize=9, fontweight="bold")
a.set_title("India: new cases per day (thousands)", loc="left"); datefmt(a, "%Y", 12)
a = fig.add_subplot(gs[2, 2]); s = (ct.deaths / 1e3).nlargest(8).sort_values(); bb = a.barh(s.index, s.values, color=C_DEATH, height=.7); a.bar_label(bb, fmt="%.0f", padding=2, fontsize=9)
a.set_title("Deaths by country (thousands)", loc="left"); a.margins(x=.15); a.grid(axis="y", visible=False)
fig.suptitle("COVID-19 retrospective, Johns Hopkins CSSE data to 9 Mar 2023 (*2023 = first 68 days)", fontsize=14, fontweight="bold")
save(fig, "00_overview.png")

# %% [markdown]
# ## 1. Data cleaning
# The guide's loader merges provinces into countries, turns wide dates into rows, parses `1/22/20` and clips negative corrections.

# %%
conf, deaths = load("confirmed"), load("deaths")       # guide code, see src/covid.py
new_cases = conf.diff().clip(lower=0)                   # cumulative -> daily, clip corrections
new_deaths = deaths.diff().clip(lower=0)
tidy = (conf.stack().rename("confirmed").to_frame()     # tidy long table for plotting/merging
          .join(deaths.stack().rename("deaths")).reset_index()
          .rename(columns={"level_0": "date", "Country/Region": "country"}))
assert tidy.shape == (conf.size, 4)
log = pd.Series({
    "raw rows (provinces + countries)": K["raw_province_rows"], "country / region names after merge": K["n_columns"],
    "of which non-country rows (dropped for country analysis)": ", ".join(K["noncountry_rows"]),
    "daily columns": K["n_days"], "negative daily corrections clipped to 0 (cells)": K["neg_cells"],
    "  as share of all cells": f"{K['neg_cells_pct']:.3f} %", "negative daily death corrections": K["neg_death_cells"],
    "cases added by clipping (all countries)": f"{K['clip_added']:,.0f}",
    "countries with deaths > confirmed on some day": ", ".join(K["deaths_gt_conf_countries"]),
    "country-days with deaths > confirmed": K["deaths_gt_conf_country_days"],
    "countries excluded from the last-day CFR (deaths > confirmed on 9 Mar 2023)": ", ".join(K["flagged_cfr_countries"]) or "none",
    "countries without a population in the lookup table": K["n_pop_missing"],
    "recovered series: last day with a non-zero world total": K["recovered_last_nonzero"],
    "US rows with Population = 0": f"{K['us_pop0_rows']} of {K['us_rows']} (carry {K['us_pop0_deaths']:,} deaths)"})
display(log.to_frame("value"))

# %% [markdown]
# ## 2. Data-validation tests (the guide's asserts, run live)

# %%
assert conf.index.is_monotonic_increasing and conf.index.is_unique
assert (conf.diff().dropna() < 0).sum().sum() < 0.01 * conf.size            # corrections are rare
assert conf.iloc[-1].sum() == 676_570_149                                    # matches the raw file's last column
bad = (deaths > conf).any()
print("deaths > cases on some day:", bad[bad].index.tolist())
assert new_cases.sum().sum() + conf.iloc[0].sum() >= conf.iloc[-1].sum()      # clipping only adds
print("all validation asserts passed; clipping adds", f"{K['clip_added']:,.0f}", "cases to the daily sum")

# %% [markdown]
# ## 3. Global picture

# %%
ws = T["world"]
fig, ax = plt.subplots(2, 2, figsize=(14, 8), constrained_layout=True, sharex=True)
for r, (cum, new7, col, lab, div, suf, nlab) in enumerate([
        ("cases", "new_cases7", C_CASE, "Confirmed cases", 1e6, "M", "million"),
        ("deaths", "new_deaths7", C_DEATH, "Deaths", 1e6, "M", "thousand")]):
    ax[r, 0].plot(ws.index, ws[cum], color=col, lw=2.2)
    ax[r, 0].yaxis.set_major_formatter(mfmt(1e6, "M")); ax[r, 0].set_ylabel(f"{lab}, cumulative")
    scale = 1e6 if r == 0 else 1e3
    ax[r, 1].fill_between(ws.index, ws[new7] / scale, color=col, alpha=.22); ax[r, 1].plot(ws.index, ws[new7] / scale, color=col, lw=1.8)
    ax[r, 1].set_ylabel(f"{'Cases' if r == 0 else 'Deaths'} per day ({nlab}s)")
    pk = pd.Timestamp(K["peak_cases_date" if r == 0 else "peak_deaths_date"]); v = K["peak_cases" if r == 0 else "peak_deaths"] / scale
    ax[r, 1].annotate(f"Peak {pk:%d %b %Y}\n{v:,.2f} M per day" if r == 0 else f"Peak {pk:%d %b %Y}\n{v*1e3:,.0f} per day",
                      xy=(pk, v), xytext=(-175, -45) if r == 0 else (60, 6), textcoords="offset points",
                      arrowprops=dict(arrowstyle="->", color="#374151"), fontsize=10, fontweight="bold", color="#111827")
cd = pd.Timestamp(K["china_backfill_date"])
ax[1, 1].annotate(f"China back-filled\n{K['china_backfill_deaths']/1e3:,.0f} k deaths in one\nday ({cd:%d %b %Y})", xy=(cd, ws.new_deaths7[cd] / 1e3),
                  xytext=(pd.Timestamp("2022-05-10"), 4.0), textcoords="data", arrowprops=dict(arrowstyle="->", color="#374151"), fontsize=9)
[datefmt(a, "%Y", 12) for a in ax.flat]
ax[0, 0].set_title("Cumulative"); ax[0, 1].set_title("Daily, 7-day average")
fig.suptitle("The world, 22 Jan 2020 – 9 Mar 2023: the largest wave was not the deadliest", fontsize=14, fontweight="bold")
save(fig, "01_global_cases_deaths.png")

# %%
yr = T["years"]
fig, axs = plt.subplots(1, 3, figsize=(14, 4.8), constrained_layout=True)
lab = ["2020", "2021", "2022", "2023\n(to 9 Mar)"]
for ax, (s, col, t, f) in zip(axs, [(yr.new_cases / 1e6, C_CASE, "New cases (millions)", "%.1f"),
                                    (yr.new_deaths / 1e6, C_DEATH, "New deaths (millions)", "%.2f"),
                                    (yr.cfr_pct, C_ACC, "Deaths per 100 cases (%)", "%.2f")]):
    b = ax.bar(lab, s, color=col, width=.65); ax.bar_label(b, fmt=f, padding=3, fontweight="bold"); ax.set_title(t, loc="left")
    ax.margins(y=.15); ax.grid(axis="x", visible=False)
fig.suptitle("Year by year: 2022 had the most cases but a fraction of the deaths per case", fontsize=13, fontweight="bold")
save(fig, "02_year_by_year.png")
display(yr.assign(new_cases=lambda d: d.new_cases.map("{:,.0f}".format), new_deaths=lambda d: d.new_deaths.map("{:,.0f}".format),
                  cum_cases=lambda d: d.cum_cases.map("{:,.0f}".format), cum_deaths=lambda d: d.cum_deaths.map("{:,.0f}".format),
                  cfr_pct=lambda d: d.cfr_pct.round(2)))

# %% [markdown]
# ## 4. Countries

# %%
ct = T["countries"]
fig, axs = plt.subplots(2, 2, figsize=(14, 9), constrained_layout=True)
panels = [("Confirmed cases (millions)", ct.cases / 1e6, C_CASE, "%.1f"),
          ("Deaths (thousands)", ct.deaths / 1e3, C_DEATH, "%.0f"),
          ("Deaths per million people (population ≥ 1 M)", ct.deaths_pm[ct.population >= 1e6], C_DEATH, "%.0f"),
          ("Case fatality rate, % (countries with > 1 M cases)", ct.cfr_pct[ct.cases > 1e6], C_ACC, "%.2f")]
for ax, (t, s, col, f) in zip(axs.flat, panels):
    s = s.nlargest(10).sort_values(); b = ax.barh(s.index, s.values, color=col, height=.7)
    ax.bar_label(b, fmt=f, padding=3, fontsize=9); ax.set_title(t, loc="left"); ax.margins(x=.14); ax.grid(axis="y", visible=False)
fig.suptitle("Top 10 countries on four measures (non-country rows removed)", fontsize=14, fontweight="bold")
save(fig, "03_top10_countries.png")

# %%
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.6), constrained_layout=True, gridspec_kw={"width_ratios": [2.2, 1]})
pal = ["#1f6fb2", "#d98e04", "#2f855a", "#b8302a", "#7b3fa0", "#0f9ba8", "#6b7280", "#e377c2"]
for (c, s), col in zip(T["traj"].items(), pal):
    s = s[:1100]; a1.plot(s.index, s.values, color=col, lw=2, label=c)
x = np.arange(0, 1100); a1.plot(x, 100 * 2 ** (x / 14), color="#9ca3af", ls="--", lw=1); a1.text(95, 2.0e8 * .35, "doubling every 14 days", color="#6b7280", fontsize=9)
a1.set_yscale("log"); a1.set_ylim(100, 2e8); a1.set_xlim(0, 1100); a1.legend(ncol=2, frameon=False, loc="lower right")
a1.set_xlabel("Days since the 100th confirmed case"); a1.set_ylabel("Cumulative confirmed cases (log scale)")
a1.set_title("Trajectories since the 100th case", loc="left")
dt = T["doubling"]; b = a2.bar([f"{d:%b %Y}" for d in dt.index], dt.values, color=C_CASE, width=.6); a2.bar_label(b, fmt="%.0f d", padding=3)
a2.set_title("World doubling time of cumulative cases", loc="left"); a2.set_ylabel("Days to double (7-day growth)"); a2.grid(axis="x", visible=False)
a2.tick_params(axis="x", rotation=45); a2.margins(y=.15)
save(fig, "04_days_since_100th_case.png")

# %% [markdown]
# ## 5. India deep-dive: Delta vs Omicron

# %%
ind = T["india"]
fig, ax = plt.subplots(3, 1, figsize=(13, 11), constrained_layout=True, sharex=True)
ax[0].fill_between(ind.index, ind.new_cases7 / 1e3, color=C_CASE, alpha=.22); ax[0].plot(ind.index, ind.new_cases7 / 1e3, color=C_CASE, lw=1.8)
ax[1].fill_between(ind.index, ind.new_deaths7 / 1e3, color=C_DEATH, alpha=.22); ax[1].plot(ind.index, ind.new_deaths7 / 1e3, color=C_DEATH, lw=1.8)
for nm, off in (("delta", (-170, -10)), ("omicron", (30, -4))):
    d = pd.Timestamp(K[f"india_{nm}_date"]); ax[0].annotate(f"{nm.title()} peak {d:%d %b %Y}\n{K[f'india_{nm}_cases']/1e3:,.0f} k per day",
        xy=(d, K[f"india_{nm}_cases"] / 1e3), xytext=off, textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontweight="bold")
    d = pd.Timestamp(K[f"india_{nm}_deaths_date"]); ax[1].annotate(f"{nm.title()} deaths peak {d:%d %b %Y}\n{K[f'india_{nm}_deaths']:,.0f} per day",
        xy=(d, K[f"india_{nm}_deaths"] / 1e3), xytext=(-260, -24) if nm == "delta" else (30, 20), textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontweight="bold")
c = ind.cfr_pct["2020-04-01":]; ax[2].plot(c.index, c.values, color=C_ACC, lw=2); ax[2].set_ylim(0, 4)
ax[0].set_ylabel("New cases per day (thousands)"); ax[1].set_ylabel("New deaths per day (thousands)"); ax[2].set_ylabel("Cumulative deaths / cases (%)")
ax[0].set_title("Cases, 7-day average", loc="left"); ax[1].set_title("Deaths, 7-day average", loc="left"); ax[2].set_title("Case fatality rate over time", loc="left")
datefmt(ax[2]); fig.suptitle("India: Delta (2021) vs Omicron (2022)", fontsize=14, fontweight="bold")
save(fig, "05_india_delta_vs_omicron.png")
print(f"Wave CFR (deaths / cases inside the search window): Delta {K['india_delta_wave_cfr_pct']:.2f} %, Omicron {K['india_omicron_wave_cfr_pct']:.2f} %")

# %% [markdown]
# ## 6. United States by state

# %%
st = T["states"]; s51 = st[st.is_state].sort_values("rate")
nat = 1e5 * s51.deaths.sum() / s51.population.sum()
fig, ax = plt.subplots(figsize=(10, 13), constrained_layout=True)
cols = [C_DEATH if r >= s51.rate.nlargest(4).min() else (C_OK if r <= s51.rate.min() else "#9db4cc") for r in s51.rate]
b = ax.barh(s51.index, s51.rate, color=cols, height=.75); ax.bar_label(b, fmt="%.0f", padding=3, fontsize=8)
ax.axvline(nat, color="#111827", ls="--", lw=1.2); ax.text(nat + 4, 1.0, f"US states + DC: {nat:.0f}", fontsize=9, fontweight="bold")
ax.set_xlabel("Deaths per 100,000 residents (to 9 Mar 2023)"); ax.tick_params(axis="y", labelsize=8.5); ax.grid(axis="y", visible=False); ax.margins(x=.08)
ax.set_title("COVID-19 deaths per 100k by state (red = top 4, green = lowest)", loc="left", fontsize=13)
save(fig, "06_us_deaths_per_100k.png")
kw = pd.Series({"Kruskal-Wallis H": K["kw_stat"], "p-value": K["kw_p"], "states / territories compared (> 1 county)": K["kw_groups"]})
display(kw.to_frame("county death rates per 100k grouped by state"))

# %% [markdown]
# ## 7. Relationships: lag and seasonality

# %%
lag, lag7 = T["lag"], T["lag7"]
fig, ax = plt.subplots(figsize=(11, 5), constrained_layout=True)
ax.bar(lag.index, lag.values, color=[C_DEATH if k == K["lag_best"] else "#c5d3e3" for k in lag.index], width=.8, label="daily counts")
ax.plot(lag7.index, lag7.values, color=C_CASE, lw=2, marker="o", ms=3.5, label="7-day averages")
ax.annotate(f"strongest at {K['lag_best']} days, r = {K['lag_r']:.3f}", xy=(K["lag_best"], K["lag_r"]), xytext=(12, K["lag_r"] + .03),
            arrowprops=dict(arrowstyle="->"), fontweight="bold")
ax.set_xlabel("Lag: deaths shifted this many days after cases"); ax.set_ylabel("Pearson correlation r"); ax.set_ylim(0, .33); ax.legend(frameon=False)
ax.text(.99, .6, "Daily bars peak at 0, 7, 14, 21, 28 days:\nreports follow a weekly cycle", transform=ax.transAxes, ha="right", fontsize=9.5, color="#4b5563")
ax.set_title("World daily cases vs daily deaths, shifted 0–35 days", loc="left", fontsize=13)
save(fig, "07_lagged_correlation.png")

# %%
mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fig, axs = plt.subplots(1, 2, figsize=(13, 6.2), constrained_layout=True)
for ax, key, div, fmt, cmap, t in [(axs[0], "season_new_cases", 1e6, "{:.1f}", "Blues", "New cases (millions)"),
                                   (axs[1], "season_new_deaths", 1e3, "{:.0f}", "Reds", "New deaths (thousands)")]:
    h = T[key].reindex(range(1, 13)) / div
    im = ax.imshow(h.values, aspect="auto", cmap=cmap)
    ax.set_xticks(range(h.shape[1]), h.columns); ax.set_yticks(range(12), mon); ax.grid(False)
    for i in range(12):
        for j in range(h.shape[1]):
            v = h.values[i, j]
            if not np.isnan(v): ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=8.5, color="white" if v > np.nanmax(h.values) * .55 else "#111827")
    ax.set_title(t, loc="left"); fig.colorbar(im, ax=ax, shrink=.8)
fig.suptitle("Month-of-year heat map (Jan 2020 starts on the 22nd, Mar 2023 ends on the 9th)", fontsize=13, fontweight="bold")
save(fig, "08_month_seasonality.png")
print("Calendar month with the highest average cases:", mon[K["season_best_month_cases"] - 1], "| deaths:", mon[K["season_best_month_deaths"] - 1])

# %% [markdown]
# ## 8. Trend significance around each peak
# Mann–Kendall (Kendall's τ against time) and the least-squares slope on the 7-day average, 28 days before and after each peak.

# %%
tr = T["trend"]
display(tr.assign(tau=tr.tau.round(3), p_value=tr.p_value.map("{:.2e}".format), slope_per_day=tr.slope_per_day.round(1), slope_pct_of_peak=tr.slope_pct_of_peak.round(2)))
fig, axs = plt.subplots(1, 3, figsize=(14, 4.8), constrained_layout=True)
for ax, (nm, s7, pk, col) in zip(axs, [("World cases", ws.new_cases7, K["peak_cases_date"], C_CASE), ("World deaths", ws.new_deaths7, K["peak_deaths_date"], C_DEATH),
                                       ("India cases", ind.new_cases7, K["india_delta_date"], C_CASE)]):
    pk = pd.Timestamp(pk); w = s7[pk - pd.Timedelta(days=28):pk + pd.Timedelta(days=28)]
    ax.plot(w.index, w.values, color=col, lw=2)
    for seg in (w[:pk], w[pk:]):
        t = np.arange(len(seg)); sl, ic = np.polyfit(t, seg.values, 1); ax.plot(seg.index, ic + sl * t, color="#111827", ls="--", lw=1.5)
    rows = tr[tr.series.str.startswith(nm)]
    ax.set_title(f"{nm}: rise {rows.slope_pct_of_peak.iloc[0]:+.1f} %/day, fall {rows.slope_pct_of_peak.iloc[1]:+.1f} %/day", loc="left", fontsize=11)
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=14)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b")); ax.yaxis.set_major_formatter(mt.FuncFormatter(kfmt))
fig.suptitle("Rise and fall around each peak (dashed = least-squares line; % of the peak value per day)", fontsize=13, fontweight="bold")
save(fig, "09_trend_around_peaks.png")

# %% [markdown]
# ## 9. Interactive maps (plotly HTML + PNG snapshots)

# %%
import plotly.io as pio
def snap(fig, stem, w=1400, h=760):
    fig.write_html(OUT / f"{stem}.html", include_plotlyjs="cdn"); fig.write_image(OUT / f"{stem}.png", width=w, height=h, scale=1.4)
m = ct.dropna(subset=["iso3", "cases_pm"]).reset_index(names="country")
f1 = px.choropleth(m, locations="iso3", color="cases_pm", hover_name="country", color_continuous_scale="YlOrRd", range_color=(0, 600_000),
                   labels={"cases_pm": "Cases per million"}, title="Confirmed cases per million people, 9 Mar 2023")
f1.update_layout(margin=dict(l=0, r=0, t=50, b=0), coloraxis_colorbar=dict(title="per million<br>(capped at 600k)", len=.7))
f1.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, lataxis_range=[-58, 85])
snap(f1, "10_world_cases_per_million")
pm = (conf[ct.index].resample("MS").last().stack().rename("cases").reset_index().rename(columns={"level_0": "month", "Country/Region": "country"}))
pm.columns = ["month", "country", "cases"]
pm = pm.merge(ct[["iso3", "population"]], left_on="country", right_index=True).dropna(subset=["iso3", "population"])
pm["cases_pm"] = 1e6 * pm.cases / pm.population; pm["month"] = pm.month.dt.strftime("%Y-%m")
f2 = px.choropleth(pm, locations="iso3", color="cases_pm", hover_name="country", animation_frame="month", color_continuous_scale="YlOrRd",
                   range_color=(0, 600_000), labels={"cases_pm": "Cases per million"}, title="Cumulative cases per million, month by month")
f2.update_layout(margin=dict(l=0, r=0, t=50, b=0)); f2.write_html(OUT / "11_cases_per_million_animated.html", include_plotlyjs="cdn")
gj = pathlib.Path("data/geojson-counties-fips.json")
if not gj.exists():
    urllib.request.urlretrieve("https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json", gj)
counties = json.loads(gj.read_text())
cdf = T["counties"].dropna(subset=["FIPS"]).query("Province_State not in @K['map_blank_states']").assign(fips=lambda d: d.FIPS.astype(int).astype(str).str.zfill(5))
f3 = px.choropleth(cdf, geojson=counties, locations="fips", color="rate", scope="usa", color_continuous_scale="Reds", range_color=(0, 600),
                   hover_name="Admin2", hover_data={"Province_State": True, "fips": False, "rate": ":.0f"},
                   labels={"rate": "Deaths per 100k"}, title="COVID-19 deaths per 100,000 residents by county, 9 Mar 2023<br><sup>Colour capped at 600. Blank: " + ", ".join(K["map_blank_states"]) + " (deaths are reported by health district, not county)</sup>",
                   )
f3.update_layout(margin=dict(l=0, r=0, t=70, b=0), coloraxis_colorbar=dict(title="per 100k")); f3.update_traces(marker_line_width=0)
snap(f3, "12_us_county_deaths_per_100k")
print("map files:", sorted(p.name for p in OUT.glob("1[0-2]_*")))

# %% [markdown]
# ## 10. Findings (generated from the numbers above)

# %%
top = ", ".join(f"{c} {v/1e6:.1f} M" for c, v in K["top5_cases"]); topd = ", ".join(f"{c} {v/1e3:,.0f} k" for c, v in K["top5_deaths"])
hi = ", ".join(f"{c} {v:.1f} %" for c, v in K["cfr_high3"]); lo = ", ".join(f"{c} {v:.2f} %" for c, v in K["cfr_low3"])
ust = ", ".join(f"{c} ({v:.0f})" for c, v in K["us_top4"])
display(Markdown(f"""
1. **Totals ({K['last_date']}):** {M(K['world_cases'])} confirmed cases and {M(K['world_deaths'], 2)} deaths; overall CFR {K['world_cfr_pct']:.2f} %.
2. **Waves:** cases peaked on {K['peak_cases_date']} at {K['peak_cases']/1e6:.2f} M a day; deaths peaked on {K['peak_deaths_date']} at {K['peak_deaths']:,.0f} a day.
3. **Years:** {M(yr.new_cases[0])} cases / {M(yr.new_deaths[0], 2)} deaths in 2020; {M(yr.new_cases[2])} / {M(yr.new_deaths[2], 2)} in 2022. CFR {K['cfr_2020_pct']:.2f} % → {K['cfr_2022_pct']:.2f} % (z = {K['z_cfr']:,.0f}, p ≈ {K['p_cfr']:.0e}).
4. **Most cases:** {top}. **Most deaths:** {topd}.
5. **CFR, countries with > 1 M cases:** highest {hi}; lowest {lo}.
6. **India:** Delta peak {K['india_delta_date']} ({K['india_delta_cases']/1e3:,.0f} k a day), Omicron peak {K['india_omicron_date']} ({K['india_omicron_cases']/1e3:,.0f} k a day); deaths per case in the wave windows {K['india_delta_wave_cfr_pct']:.2f} % vs {K['india_omicron_wave_cfr_pct']:.2f} %.
7. **Lag:** strongest correlation at {K['lag_best']} days (r = {K['lag_r']:.3f}); 7-day averages peak at {K['lag7_best']} days (r = {K['lag7_r']:.3f}).
8. **US states (deaths per 100k):** highest {ust}; lowest {K['us_low1'][0]} ({K['us_low1'][1]:.0f}). Kruskal–Wallis across states: p = {K['kw_p']:.1e}.
9. **Recovered** stops after {K['recovered_last_nonzero']}; no active-case series can be built.
"""))
