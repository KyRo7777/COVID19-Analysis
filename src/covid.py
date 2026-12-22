"""Loading, cleaning and metric helpers for the JHU CSSE COVID-19 analysis."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
NON_COUNTRY = ["Diamond Princess", "MS Zaandam", "Summer Olympics 2020",
               "Winter Olympics 2022", "Antarctica"]


def load(kind):
    """Guide code: global wide file -> dates as rows, one column per country."""
    df = pd.read_csv(DATA / f"time_series_covid19_{kind}_global.csv")
    df = (df.drop(columns=["Province/State", "Lat", "Long"])
            .groupby("Country/Region").sum(numeric_only=True))  # 1. merge provinces into countries
    long = df.T                                                  # 2. wide -> dates as rows
    long.index = pd.to_datetime(long.index, format="%m/%d/%y")   # 3. parse "1/22/20"
    return long


def daily(cum):
    """Cumulative -> daily new values; negative corrections clipped to 0."""
    return cum.diff().clip(lower=0)


def rolling7(x):
    return x.rolling(7).mean()


def load_us(kind):
    """US county file; returns (id frame, date frame with datetime columns)."""
    df = pd.read_csv(DATA / f"time_series_covid19_{kind}_US.csv")
    dcols = [c for c in df.columns if c[0].isdigit()]
    dates = df[dcols].copy()
    dates.columns = pd.to_datetime(dcols, format="%m/%d/%y")
    return df.drop(columns=dcols), dates


def population():
    """Country population from the JHU lookup table (country-level rows only)."""
    lk = pd.read_csv(DATA / "UID_ISO_FIPS_LookUp_Table.csv")
    c = lk[lk["Province_State"].isna()].drop_duplicates("Country_Region")
    return c.set_index("Country_Region")["Population"], lk


def lagged_corr(x, y, lags=range(0, 36)):
    """Pearson r between x(t) and y(t+lag) for each lag in days."""
    return pd.Series({k: x.corr(y.shift(-k)) for k in lags})
