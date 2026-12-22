"""Every derived number in this project comes from compute(); notebook, tests and README all use it."""
import numpy as np
import pandas as pd
from scipy import stats

from covid import (NON_COUNTRY, daily, lagged_corr, load, load_us, population, rolling7)

TERRITORIES = ["American Samoa", "Guam", "Northern Mariana Islands", "Puerto Rico",
               "Virgin Islands", "Diamond Princess", "Grand Princess"]
DELTA = ("2021-03-01", "2021-09-30")      # search window for India's Delta peak
OMICRON = ("2021-12-01", "2022-04-30")    # search window for India's Omicron peak
TRAJ = ["US", "India", "Brazil", "Italy", "United Kingdom", "South Africa", "Korea, South", "Japan"]


def _peak(s, lo=None, hi=None):
    s = s if lo is None else s[lo:hi]
    return s.idxmax(), float(s.max())


def _trend(name, s7, peak, days=28):
    rows = []
    for phase, seg in [("rise", s7[peak - pd.Timedelta(days=days):peak]),
                       ("fall", s7[peak:peak + pd.Timedelta(days=days)])]:
        t = np.arange(len(seg))
        tau, p = stats.kendalltau(t, seg.values)
        sl = stats.linregress(t, seg.values).slope
        rows.append(dict(series=name, phase=phase, tau=tau, p_value=p, slope_per_day=sl,
                         slope_pct_of_peak=100 * sl / s7[peak]))
    return rows


def compute():
    K, T = {}, {}
    conf, deaths, rec = load("confirmed"), load("deaths"), load("recovered")
    nc, nd = daily(conf), daily(deaths)
    nonc = [c for c in NON_COUNTRY if c in conf.columns]
    ctry = [c for c in conf.columns if c not in nonc]
    tc, td = conf.sum(axis=1), deaths.sum(axis=1)

    # --- validation counts ---------------------------------------------------
    K.update(n_days=len(conf), n_columns=conf.shape[1], n_countries=len(ctry), last_date=str(conf.index[-1].date()),
             first_date=str(conf.index[0].date()))
    K["neg_cells"] = int((conf.diff().dropna() < 0).sum().sum())
    K["neg_cells_pct"] = 100 * K["neg_cells"] / conf.size
    K["neg_death_cells"] = int((deaths.diff().dropna() < 0).sum().sum())
    K["clip_added"] = float(nc.sum().sum() + conf.iloc[0].sum() - conf.iloc[-1].sum())
    bad = (deaths > conf)
    K["deaths_gt_conf_countries"] = sorted(bad.any()[bad.any()].index)
    K["deaths_gt_conf_country_days"] = int(bad.sum().sum())
    K["noncountry_rows"] = nonc
    K["noncountry_cases"] = int(conf[nonc].iloc[-1].sum())
    raw = pd.read_csv("data/time_series_covid19_confirmed_global.csv")
    K["raw_province_rows"] = int(raw.shape[0])
    K["china_rows"] = int((raw["Country/Region"] == "China").sum())
    K["province_blank_pct"] = float(100 * raw["Province/State"].isna().mean())
    K["raw_rows_recovered"] = int(pd.read_csv("data/time_series_covid19_recovered_global.csv").shape[0])
    K["raw_rows_us"] = int(pd.read_csv("data/time_series_covid19_deaths_US.csv", usecols=["UID"]).shape[0])
    K["monotonic_unique_index"] = bool(conf.index.is_monotonic_increasing and conf.index.is_unique)
    # --- totals --------------------------------------------------------------
    K.update(world_cases=int(tc.iloc[-1]), world_deaths=int(td.iloc[-1]),
             world_cfr_pct=100 * td.iloc[-1] / tc.iloc[-1])
    ws = pd.DataFrame({"cases": tc, "deaths": td, "new_cases": nc.sum(axis=1), "new_deaths": nd.sum(axis=1)})
    ws["new_cases7"], ws["new_deaths7"] = rolling7(ws.new_cases), rolling7(ws.new_deaths)
    T["world"] = ws
    d, v = _peak(ws.new_cases7); K.update(peak_cases_date=str(d.date()), peak_cases=v)
    d, v = _peak(ws.new_deaths7); K.update(peak_deaths_date=str(d.date()), peak_deaths=v)
    # years (differences of year-end cumulative totals)
    ends = [pd.Timestamp(f"{y}-12-31") for y in (2020, 2021, 2022)] + [conf.index[-1]]
    cum_c, cum_d = [tc[e] for e in ends], [td[e] for e in ends]
    yr = pd.DataFrame({"year": ["2020", "2021", "2022", "2023 (to 9 Mar)"],
                       "new_cases": np.diff([0] + cum_c), "new_deaths": np.diff([0] + cum_d),
                       "cum_cases": cum_c, "cum_deaths": cum_d})
    yr["cfr_pct"] = 100 * yr.new_deaths / yr.new_cases
    T["years"] = yr
    c20, d20, c22, d22 = yr.new_cases[0], yr.new_deaths[0], yr.new_cases[2], yr.new_deaths[2]
    p0 = (d20 + d22) / (c20 + c22)
    z = (d20 / c20 - d22 / c22) / np.sqrt(p0 * (1 - p0) * (1 / c20 + 1 / c22))
    K.update(cfr_2020_pct=100 * d20 / c20, cfr_2022_pct=100 * d22 / c22, z_cfr=float(z),
             p_cfr=float(2 * stats.norm.sf(abs(z))))
    # --- countries -----------------------------------------------------------
    pops, lk = population()
    ct = pd.DataFrame({"cases": conf.iloc[-1][ctry], "deaths": deaths.iloc[-1][ctry]})
    ct["population"] = pops.reindex(ct.index)
    ct["cases_pm"], ct["deaths_pm"] = 1e6 * ct.cases / ct.population, 1e6 * ct.deaths / ct.population
    flag = (deaths.iloc[-1] > conf.iloc[-1])[ctry]
    ct["cfr_pct"] = (100 * ct.deaths / ct.cases).where(~flag & (ct.cases > 0))
    ct["iso3"] = lk[lk.Province_State.isna()].drop_duplicates("Country_Region").set_index("Country_Region").iso3.reindex(ct.index)
    T["countries"] = ct
    K["top5_cases"] = [(c, int(x)) for c, x in ct.cases.nlargest(5).items()]
    K["top5_deaths"] = [(c, int(x)) for c, x in ct.deaths.nlargest(5).items()]
    big = ct[ct.cases > 1e6]
    K["cfr_big_n"] = len(big)
    K["cfr_high3"] = [(c, float(x)) for c, x in big.cfr_pct.nlargest(3).items()]
    K["cfr_low3"] = [(c, float(x)) for c, x in big.cfr_pct.nsmallest(3).items()]
    K["n_pop_missing"] = int(ct.population.isna().sum())
    pm = ct[ct.population >= 1e6]
    K["top_deaths_pm"] = [(c, float(x)) for c, x in pm.deaths_pm.nlargest(3).items()]
    K["flagged_cfr_countries"] = sorted(flag[flag].index)
    # trajectories since the 100th case
    T["traj"] = {c: conf[c][conf[c] >= 100].reset_index(drop=True) for c in TRAJ}
    # growth and doubling time of world cases (7-day window)
    g = (tc / tc.shift(7)) ** (1 / 7) - 1
    dt = np.log(2) / np.log1p(g)
    T["doubling"] = dt[[pd.Timestamp(x) for x in ("2020-02-15", "2020-03-15", "2020-04-15", "2020-06-15", "2020-09-15", "2021-01-15")]]
    # --- India ---------------------------------------------------------------
    ind = pd.DataFrame({"new_cases7": rolling7(nc["India"]), "new_deaths7": rolling7(nd["India"]),
                        "cfr_pct": 100 * deaths["India"] / conf["India"].where(conf["India"] > 0)})
    T["india"] = ind
    for nm, w in (("delta", DELTA), ("omicron", OMICRON)):
        d, v = _peak(ind.new_cases7, *w); K[f"india_{nm}_date"], K[f"india_{nm}_cases"] = str(d.date()), v
        d, v = _peak(ind.new_deaths7, *w); K[f"india_{nm}_deaths_date"], K[f"india_{nm}_deaths"] = str(d.date()), v
        K[f"india_{nm}_wave_cfr_pct"] = 100 * nd["India"][w[0]:w[1]].sum() / nc["India"][w[0]:w[1]].sum()
    K.update(india_cases=int(conf["India"].iloc[-1]), india_deaths=int(deaths["India"].iloc[-1]))
    # --- relationships -------------------------------------------------------
    lag = lagged_corr(ws.new_cases.iloc[1:], ws.new_deaths.iloc[1:])
    lag7 = lagged_corr(ws.new_cases7.dropna(), ws.new_deaths7.dropna())
    T["lag"], T["lag7"] = lag, lag7
    lb = int(lag.idxmax())
    K.update(lag_best=lb, lag_r=float(lag.max()), lag7_best=int(lag7.idxmax()), lag7_r=float(lag7.max()),
             lag0_r=float(lag[0]),
             lag_corr_p=float(stats.pearsonr(ws.new_cases.iloc[1:len(ws) - lb].values, ws.new_deaths.iloc[1 + lb:].values)[1]))
    m = ws[["new_cases", "new_deaths"]].iloc[1:].resample("MS").sum()
    for k in ("new_cases", "new_deaths"):
        T["season_" + k] = m[k].groupby([m.index.month, m.index.year]).sum().unstack()
    full = m.iloc[:-1]
    K["season_best_month_cases"] = int(full.new_cases.groupby(full.index.month).mean().idxmax())
    K["season_best_month_deaths"] = int(full.new_deaths.groupby(full.index.month).mean().idxmax())
    rows = []
    pc, pdth = pd.Timestamp(K["peak_cases_date"]), pd.Timestamp(K["peak_deaths_date"])
    rows += _trend("World cases (Omicron peak)", ws.new_cases7, pc)
    rows += _trend("World deaths (Jan 2021 peak)", ws.new_deaths7, pdth)
    rows += _trend("India cases (Delta peak)", ind.new_cases7, pd.Timestamp(K["india_delta_date"]))
    T["trend"] = pd.DataFrame(rows)
    # --- recovered -----------------------------------------------------------
    rt = rec.sum(axis=1)
    K["recovered_last_nonzero"] = str(rt[rt > 0].index[-1].date())
    K["recovered_last_total"] = int(rt.iloc[-1]); K["recovered_max_total"] = int(rt.max())
    K["recovered_max_date"] = str(rt.idxmax().date()); K["recovered_rows"] = int(rec.shape[1])
    # --- US ------------------------------------------------------------------
    ic, dcn = load_us("confirmed"); idd, ddn = load_us("deaths")
    assert ic.UID.equals(idd.UID)
    us = idd[["UID", "FIPS", "Admin2", "Province_State", "Population"]].copy()   # merge on UID (same order, asserted)
    us["cases"], us["deaths"] = dcn.iloc[:, -1].values, ddn.iloc[:, -1].values
    K["us_pop0_rows"] = int((us.Population == 0).sum()); K["us_rows"] = len(us)
    K["us_pop0_deaths"] = int(us.deaths[us.Population == 0].sum()); K["us_deaths"] = int(us.deaths.sum())
    K["us_cases"] = int(us.cases.sum())
    ok = us[us.Population > 0].copy(); ok["rate"] = 1e5 * ok.deaths / ok.Population
    T["counties"] = ok
    # State rate = ALL deaths of the state / state population. Rows with Population = 0 add deaths but no people
    # ("Unassigned", Utah health districts, Puerto Rico), so dropping them (guide rule 9) understates those states.
    st = us.groupby("Province_State").agg(deaths=("deaths", "sum"), population=("Population", "sum"),
                                          counties=("UID", "count"))
    st = st[st.population > 0].copy()
    st["rate"] = 1e5 * st.deaths / st.population
    st["is_state"] = ~st.index.isin(TERRITORIES)
    T["states"] = st.sort_values("rate", ascending=False)
    s50 = st[st.is_state]
    K["us_top4"] = [(c, float(x)) for c, x in s50.rate.nlargest(4).items()]
    K["us_low1"] = (s50.rate.idxmin(), float(s50.rate.min())); K["us_n_states"] = len(s50)
    K["us_rate_min_all"] = (st.rate.idxmin(), float(st.rate.min())); K["us_rate_max_all"] = (st.rate.idxmax(), float(st.rate.max()))
    ex = ok.groupby("Province_State").agg(d=("deaths", "sum"), p=("Population", "sum"))
    ex_rate = 1e5 * ex.d / ex.p
    ex50 = ex_rate[~ex_rate.index.isin(TERRITORIES)]
    K["us_low1_excl_pop0"] = (ex50.idxmin(), float(ex50.min()))
    K["us_utah_rate_all"], K["us_utah_rate_excl"] = float(st.rate["Utah"]), float(ex_rate["Utah"])
    K["us_pr_rate_all"], K["us_pr_rate_excl"] = float(st.rate["Puerto Rico"]), float(ex_rate["Puerto Rico"])
    pop0d = us.deaths.where(us.Population == 0, 0).groupby(us.Province_State).sum()
    share = (pop0d / us.groupby("Province_State").deaths.sum()).drop(["Puerto Rico", "Grand Princess", "Diamond Princess"], errors="ignore")
    K["us_pop0_share_top3"] = [(c, float(x)) for c, x in share.nlargest(3).items()]
    K["map_blank_states"] = sorted(share[share > 0.2].index)
    K["us_ok_rate_excl"], K["us_ok_rate_all"] = float(ex_rate["Oklahoma"]), float(st.rate["Oklahoma"])
    cn = nd["China"]
    K["china_backfill_date"], K["china_backfill_deaths"] = str(cn.idxmax().date()), float(cn.max())
    groups = [g.rate.values for _, g in ok.groupby("Province_State") if len(g) > 1]
    kw = stats.kruskal(*groups)
    K.update(kw_stat=float(kw.statistic), kw_p=float(kw.pvalue), kw_groups=len(groups))
    K["us_county_rate_max"] = (ok.loc[ok.rate.idxmax(), "Admin2"], ok.loc[ok.rate.idxmax(), "Province_State"], float(ok.rate.max()))
    return K, T


if __name__ == "__main__":
    K, T = compute()
    for k, v in K.items():
        print(k, v)
    print(T["years"]); print(T["trend"]); print(T["doubling"])
