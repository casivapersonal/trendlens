import sys, pathlib
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "pipeline"))
import core

def frames(vals):
    idx = pd.bdate_range("2024-01-01", periods=len(vals))
    c = pd.DataFrame({"AAA": vals}, index=idx, dtype=float)
    return c, c.copy(), c.copy(), c.copy()

def test_spike_is_flattened():
    c, o, h, l = frames([100, 101, 102, 190, 103, 104])
    c2, *_, notes = core.repair_prices(c, o, h, l)
    assert c2["AAA"].iloc[3] == 102 and notes[0][2] == "spike"

def test_unadjusted_split_scales_earlier_prices():
    c, o, h, l = frames([1000, 1010, 1005, 400, 405, 410])      # 5:2 split, never adjusted
    c2, *_, notes = core.repair_prices(c, o, h, l)
    assert abs(c2["AAA"].iloc[0] - 1000 * 0.398) < 5 and abs(c2["AAA"].iloc[-1] - 410) < 1e-9
    assert notes and notes[0][2].startswith("gap")

def test_normal_moves_untouched():
    c, o, h, l = frames([100, 110, 99, 105, 120, 118])          # +10%, -10%, +14% are real moves
    c2, *_, notes = core.repair_prices(c, o, h, l)
    assert notes == [] and (c2["AAA"].values == c["AAA"].values).all()

def test_thin_session_dropped():
    idx = pd.bdate_range("2024-01-01", periods=30)
    d = pd.DataFrame(100.0, index=idx, columns=list("ABCDEFGHIJ"))
    d.iloc[20, 2:] = np.nan                                    # half-cached day
    assert idx[20] not in core.drop_thin_sessions(d).index
