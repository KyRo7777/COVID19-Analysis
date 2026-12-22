import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from checks import checks          # noqa: E402
from covid import daily, load      # noqa: E402
from metrics import compute        # noqa: E402

EXPECTED_DIFFERENCES = {"O27"}      # guide claims that do not reproduce as written (explained in the note column)


@pytest.fixture(scope="module")
def run():
    K, T = compute()
    df = checks(K, T)
    (ROOT / "results").mkdir(exist_ok=True)
    df.to_csv(ROOT / "results" / "guide_checks.csv", index=False)
    return K, T, df


def test_every_difference_is_explained(run):
    df = run[2]
    bad = df[(df.status == "differs") & (df.note.str.len() == 0)]
    assert bad.empty, bad


def test_only_expected_differences(run):
    df = run[2]
    assert set(df[df.status == "differs"].id) == EXPECTED_DIFFERENCES


def test_most_checks_match(run):
    df = run[2]
    assert len(df) >= 60 and (df.status == "match").sum() >= len(df) - 2


def test_guide_assert_statements():
    conf, deaths = load("confirmed"), load("deaths")
    new_cases = daily(conf)
    assert conf.index.is_monotonic_increasing and conf.index.is_unique
    assert (conf.diff().dropna() < 0).sum().sum() < 0.01 * conf.size
    assert conf.iloc[-1].sum() == 676_570_149
    bad = (deaths > conf).any()
    assert bad[bad].index.tolist() == ["Korea, North", "Sudan", "United Kingdom"]
    assert new_cases.sum().sum() + conf.iloc[0].sum() >= conf.iloc[-1].sum()
