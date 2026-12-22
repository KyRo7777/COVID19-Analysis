"""Independent re-computation with only the Python standard library (no pandas, no numpy, no scipy).
Compares the headline numbers with src/metrics.py and writes results/independent_check.csv."""
import csv
import math
import sys
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, "src")
from metrics import compute  # noqa: E402

D = "data/time_series_covid19_{}.csv"


def read_global(kind):
    """country -> list of cumulative values (provinces summed), plus the date list."""
    with open(D.format(kind + "_global"), newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd)
        dates = head[4:]
        out = defaultdict(lambda: [0] * len(dates))
        for row in rd:
            for i, v in enumerate(row[4:]):
                out[row[1]][i] += int(v)
    return dict(out), dates


def daily(c):
    return [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]


def avg7(x):
    return [sum(x[i - 6:i + 1]) / 7 for i in range(6, len(x))]


def pearson(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def d_of(dates, i):  # i is an index into the daily list (day i+1 of the cumulative series)
    m, d, y = dates[i + 1].split("/")
    return date(2000 + int(y), int(m), int(d))


conf, dates = read_global("confirmed")
dead, _ = read_global("deaths")
n = len(dates)
tot_c = [sum(c[i] for c in conf.values()) for i in range(n)]
tot_d = [sum(c[i] for c in dead.values()) for i in range(n)]
wn_c = [sum(x) for x in zip(*[daily(c) for c in conf.values()])]
wn_d = [sum(x) for x in zip(*[daily(c) for c in dead.values()])]
a_c, a_d = avg7(wn_c), avg7(wn_d)
ic, ig = max(range(len(a_c)), key=a_c.__getitem__), max(range(len(a_d)), key=a_d.__getitem__)
idx = {d: i for i, d in enumerate(dates)}
y20, y21, y22 = idx["12/31/20"], idx["12/31/21"], idx["12/31/22"]
c20, d20 = tot_c[y20], tot_d[y20]
c22, d22 = tot_c[y22] - tot_c[y21], tot_d[y22] - tot_d[y21]
p0 = (d20 + d22) / (c20 + c22)
z = (d20 / c20 - d22 / c22) / math.sqrt(p0 * (1 - p0) * (1 / c20 + 1 / c22))
best = max(range(36), key=lambda k: pearson(wn_c[: len(wn_c) - k], wn_d[k:]))
rbest = pearson(wn_c[: len(wn_c) - best], wn_d[best:])
neg = sum(1 for c in conf.values() for i in range(1, n) if c[i] < c[i - 1])
ind_c = avg7(daily(conf["India"]))
dl = max(range(len(ind_c)), key=lambda i: ind_c[i] if date(2021, 3, 1) <= d_of(dates, i + 6) <= date(2021, 9, 30) else -1)
om = max(range(len(ind_c)), key=lambda i: ind_c[i] if date(2021, 12, 1) <= d_of(dates, i + 6) <= date(2022, 4, 30) else -1)
# US states: all deaths / all population per state
st = defaultdict(lambda: [0, 0])
with open(D.format("deaths_US"), newline="", encoding="utf-8") as f:
    rd = csv.reader(f); head = next(rd); pi = head.index("Population"); si = head.index("Province_State")
    for row in rd:
        st[row[si]][0] += int(row[-1]); st[row[si]][1] += int(row[pi])
rate = {k: 1e5 * v[0] / v[1] for k, v in st.items() if v[1] > 0}
terr = {"American Samoa", "Guam", "Northern Mariana Islands", "Puerto Rico", "Virgin Islands"}
s51 = {k: v for k, v in rate.items() if k not in terr}
top4 = sorted(s51, key=s51.get, reverse=True)[:4]
low = min(s51, key=s51.get)

K, T = compute()
rows = []


def cmp(name, mine, theirs, tol=0.0):
    ok = (mine == theirs) if isinstance(mine, (str, list)) else abs(mine - theirs) <= tol + 1e-9
    rows.append(dict(check=name, independent=mine, pipeline=theirs, ok=ok))


cmp("world cases", tot_c[-1], K["world_cases"]); cmp("world deaths", tot_d[-1], K["world_deaths"])
cmp("negative daily cells", neg, K["neg_cells"])
cmp("case peak date", str(d_of(dates, ic + 6)), K["peak_cases_date"]); cmp("case peak value", a_c[ic], K["peak_cases"], 1e-6)
cmp("death peak date", str(d_of(dates, ig + 6)), K["peak_deaths_date"]); cmp("death peak value", a_d[ig], K["peak_deaths"], 1e-6)
cmp("cum cases end-2021", tot_c[y21], int(T["years"].cum_cases[1])); cmp("cum deaths end-2022", tot_d[y22], int(T["years"].cum_deaths[2]))
cmp("CFR 2020 %", 100 * d20 / c20, K["cfr_2020_pct"], 1e-9); cmp("CFR 2022 %", 100 * d22 / c22, K["cfr_2022_pct"], 1e-9)
cmp("z statistic", z, K["z_cfr"], 1e-6)
cmp("best lag (days)", best, K["lag_best"]); cmp("best lag r", rbest, K["lag_r"], 1e-9)
cmp("top cases country", max(conf, key=lambda c: conf[c][-1]), K["top5_cases"][0][0])
cmp("India cases", conf["India"][-1], K["india_cases"]); cmp("India deaths", dead["India"][-1], K["india_deaths"])
cmp("India Delta peak date", str(d_of(dates, dl + 6)), K["india_delta_date"]); cmp("India Delta peak", ind_c[dl], K["india_delta_cases"], 1e-6)
cmp("India Omicron peak date", str(d_of(dates, om + 6)), K["india_omicron_date"]); cmp("India Omicron peak", ind_c[om], K["india_omicron_cases"], 1e-6)
cmp("US top-4 states", top4, [s for s, _ in K["us_top4"]]); cmp("US lowest state", low, K["us_low1"][0])
cmp("Arizona rate", s51["Arizona"], dict(K["us_top4"])["Arizona"], 1e-9); cmp("Hawaii rate", s51["Hawaii"], K["us_low1"][1], 1e-9)
cmp("American Samoa rate", rate["American Samoa"], K["us_rate_min_all"][1], 1e-9)
with open("results/independent_check.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["check", "independent", "pipeline", "ok"]); w.writeheader(); w.writerows(rows)
for r in rows:
    print(("PASS " if r["ok"] else "FAIL ") + f"{r['check']:<24} {r['independent']}  vs  {r['pipeline']}")
print(f"{sum(r['ok'] for r in rows)} of {len(rows)} independent checks agree")
sys.exit(0 if all(r["ok"] for r in rows) else 1)
