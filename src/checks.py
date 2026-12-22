"""Guide 'Check' values compared with live results. Each row is match or differs (and a differing row must carry a note)."""
import math

import pandas as pd


def checks(K, T):
    R = []

    def add(cid, section, claim, guide, live, tol=0.0, note=""):
        if isinstance(guide, (int, float)) and not isinstance(guide, bool):
            ok = abs(live - guide) <= tol + 1e-9
        else:
            ok = live == guide
        R.append(dict(id=cid, section=section, claim=claim, guide=guide, live=live,
                      status="match" if ok else "differs", note=note))

    def add_lt(cid, section, claim, bound, live, note=""):
        R.append(dict(id=cid, section=section, claim=claim, guide=f"< {bound}", live=live,
                      status="match" if live < bound else "differs", note=note))

    top = dict(K["top5_cases"]); topd = dict(K["top5_deaths"])
    hi = dict(K["cfr_high3"]); lo = dict(K["cfr_low3"]); us = dict(K["us_top4"])
    yr = T["years"].set_index("year")
    S2, S3, S5, S6 = "2 Dataset", "3 Cleaning", "5 Testing", "6 Observations"
    add("D1", S2, "confirmed_global rows", 289, K["raw_province_rows"])
    add("D2", S2, "recovered_global rows", 274, K["raw_rows_recovered"])
    add("D3", S2, "US file rows", 3342, K["raw_rows_us"])
    add("D4", S2, "daily date columns", 1143, K["n_days"])
    add("D5", S2, "distinct Country/Region values", 201, K["n_columns"])
    add("D6", S2, "last-day confirmed total (profile)", 676_570_149, K["world_cases"])
    add("D7", S2, "last-day deaths total (profile)", 6_881_802, K["world_deaths"])
    add("D8", S2, "US last-day confirmed (profile)", 103_802_702, K["us_cases"])
    add("D9", S2, "US last-day deaths (profile)", 1_123_836, K["us_deaths"])
    add("C1", S3, "China province rows", 34, K["china_rows"])
    add("C2", S3, "Province/State blank (%)", 68.5, K["province_blank_pct"], 0.05)
    add("C3", S3, "US rows with Population = 0", 115, K["us_pop0_rows"])
    add("C4", S3, "last day of the recovered series with a non-zero total", "2021-08-04", K["recovered_last_nonzero"])
    add("C5", S3, "recovered total on the last day", 0, K["recovered_last_total"])
    add("C6", S3, "non-country rows named in rule 7 present in the file", 5, len(K["noncountry_rows"]))
    add("C7", S3, "countries with deaths > confirmed on some date",
        ["Korea, North", "Sudan", "United Kingdom"], K["deaths_gt_conf_countries"])
    add_lt("T1", S5, "share of negative daily corrections (% of cells), guide: < 1%", 1.0, K["neg_cells_pct"])
    add("T2", S5, "index monotonic and unique", True, K["monotonic_unique_index"])
    add("T3", S5, "clipping only adds (new_cases.sum + first row >= last total): excess", True, K["clip_added"] >= 0)
    add("T4", S5, "lag of the strongest case->death correlation within 0-7 days", True, 0 <= K["lag_best"] <= 7)
    add("T5", S5, "global lagged Pearson r at the peak", 0.26, K["lag_r"], 0.005)
    add("T6", S5, "CFR 2020 (%)", 2.3, K["cfr_2020_pct"], 0.05)
    add("T7", S5, "CFR 2022 (%)", 0.3, K["cfr_2022_pct"], 0.05)
    add("T8", S5, "two-proportion z-test rejects equal CFR (p < 0.001)", True, K["p_cfr"] < 0.001)
    add("T9", S5, "Kruskal-Wallis p across US states (log10 of p, guide 3e-215)", round(math.log10(3e-215), 2),
        round(math.log10(K["kw_p"]), 2), 0.01)
    add("T10", S5, "lowest state rate in the 61..455 range = American Samoa (a territory)", 61, K["us_rate_min_all"][1], 0.5,
        "The guide's lower bound 61 is American Samoa. Among the 50 states and DC the lowest is Hawaii (130).")
    add("O1", S6, "world cases (M)", 676.6e6, K["world_cases"], 0.05e6)
    add("O2", S6, "world deaths (M)", 6.88e6, K["world_deaths"], 0.005e6)
    add("O3", S6, "overall CFR (%)", 1.02, K["world_cfr_pct"], 0.005)
    add("O4", S6, "case peak date (7-day average)", "2022-01-24", K["peak_cases_date"])
    add("O5", S6, "case peak value", 3.4e6, K["peak_cases"], 0.05e6)
    add("O6", S6, "death peak date (7-day average)", "2021-01-26", K["peak_deaths_date"])
    add("O7", S6, "death peak value", 14_900, K["peak_deaths"], 50)
    add("O8", S6, "2020 new cases (M)", 83.8e6, yr.new_cases["2020"], 0.05e6)
    add("O9", S6, "2020 deaths (M)", 1.9e6, yr.new_deaths["2020"], 0.05e6)
    add("O10", S6, "cumulative cases end-2021 (M)", 288.7e6, yr.cum_cases["2021"], 0.05e6)
    add("O11", S6, "cumulative deaths end-2021 (M)", 5.47e6, yr.cum_deaths["2021"], 0.005e6)
    add("O12", S6, "cumulative cases end-2022 (M)", 660.5e6, yr.cum_cases["2022"], 0.05e6)
    add("O13", S6, "cumulative deaths end-2022 (M)", 6.69e6, yr.cum_deaths["2022"], 0.005e6)
    for c, g in [("US", 103.8), ("India", 44.7), ("France", 39.9), ("Germany", 38.2), ("Brazil", 37.1)]:
        add(f"O14 {c}", S6, f"{c} cases (M)", g * 1e6, top[c], 0.05e6)
    for c, g, t in [("US", 1.12e6, 5e3), ("Brazil", 699e3, 500), ("India", 531e3, 500), ("Russia", 388e3, 500), ("Mexico", 333e3, 500)]:
        add(f"O15 {c}", S6, f"{c} deaths", g, topd[c], t)
    for c, g in [("Peru", 4.9), ("Mexico", 4.5), ("Ecuador", 3.4)]:
        add(f"O16 {c}", S6, f"{c} CFR (%), > 1 M cases", g, hi[c], 0.05)
    for c, g in [("Singapore", 0.08), ("Korea, South", 0.11), ("New Zealand", 0.11)]:
        add(f"O17 {c}", S6, f"{c} CFR (%), > 1 M cases", g, lo[c], 0.005)
    add("O18", S6, "India Delta peak date", "2021-05-08", K["india_delta_date"])
    add("O19", S6, "India Delta peak (cases/day)", 391e3, K["india_delta_cases"], 500)
    add("O20", S6, "India Omicron peak date", "2022-01-25", K["india_omicron_date"])
    add("O21", S6, "India Omicron peak (cases/day)", 312e3, K["india_omicron_cases"], 500)
    add("O22", S6, "India final cases (M)", 44.7e6, K["india_cases"], 0.05e6)
    add("O23", S6, "India final deaths", 531e3, K["india_deaths"], 500)
    for st, g in [("Arizona", 455), ("Oklahoma", 454), ("Mississippi", 449), ("West Virginia", 444)]:
        add(f"O24 {st}", S6, f"{st} deaths per 100k", g, us[st], 0.5)
    add("O25", S6, "lowest of the 50 states + DC", "Hawaii", K["us_low1"][0])
    add("O26", S6, "Hawaii deaths per 100k", 130, K["us_low1"][1], 0.5)
    add("O27", S6, "Hawaii is still lowest if Population = 0 rows are dropped (guide rule 9)", "Hawaii", K["us_low1_excl_pop0"][0],
        note=f"Dropping the Population = 0 rows also drops their deaths. Utah's health-district rows carry Population = 0, "
             f"so Utah falls to {K['us_utah_rate_excl']:.0f} per 100k (all deaths: {K['us_utah_rate_all']:.0f}) and Puerto Rico to "
             f"{K['us_pr_rate_excl']:.0f} (all deaths: {K['us_pr_rate_all']:.0f}). The guide's Hawaii/455 values only reproduce "
             f"when the deaths of those rows are kept and only the population is zero.")
    add_lt("O28", S6, "deaths peaked before cases (peak-death date earlier than peak-case date)", 1,
           int(pd.Timestamp(K["peak_deaths_date"]) > pd.Timestamp(K["peak_cases_date"])))
    return pd.DataFrame(R)
