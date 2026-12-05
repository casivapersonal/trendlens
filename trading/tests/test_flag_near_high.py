import numpy as np, pandas as pd, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from arena.scanner import daily_setups


def frame(base_level):
    n = 330; r = np.random.default_rng(1); c = base_level * np.cumprod(1 + r.normal(0, 0.002, n)); c[300:310] = np.linspace(c[299], c[299] * 1.2, 10)
    c[310:314] = c[309] * (1 + np.array([0.002, -0.002, 0.001, 0.0])); c[314:] = c[313]
    c = c[:314]
    return pd.DataFrame({"close": c, "high": c * 1.003, "low": c * 0.997, "volume": 1e6})


def test_filter_keeps_flag_near_high_and_drops_far():
    d = frame(100); assert any(s["setup"] == "bull_flag" for s in daily_setups(d, ["bull_flag"]))
    assert any(s["setup"] == "bull_flag" for s in daily_setups(d, ["bull_flag"], -0.05))        # the rise makes a new high: near it
    far = d.copy(); far.iloc[:250, [0, 1, 2]] *= 3                                  # a much higher 252-day peak earlier
    assert any(s["setup"] == "bull_flag" for s in daily_setups(far, ["bull_flag"]))
    assert daily_setups(far, ["bull_flag"], -0.05) == []
