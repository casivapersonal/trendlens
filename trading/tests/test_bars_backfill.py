"""Dec 2026: the website shows an idea only if picks.json has chart bars for it. DEEPAKFERT (posted 2 Dec 09:53) was hidden until the
10:44 data refresh because its price download failed; the intraday idea PHOENIXLTD (1 Dec) was hidden all day. ensure_bars fills the gaps.
Run: python -m unittest discover tests"""
from __future__ import annotations
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd
from arena import ideas, review


def daily(n=40, px=100.0):
    idx = pd.bdate_range(end="2026-12-01", periods=n)
    return pd.DataFrame({"open": px, "high": px + 1, "low": px - 1, "close": px, "volume": 1000}, index=idx)


def history(t, closes):
    p = Path(t) / "history.json"
    n = max([len(c) for c in closes.values()] + [1])
    p.write_text(json.dumps({"dates": [str(d.date()) for d in pd.bdate_range(end="2026-12-01", periods=n)], "closes": closes}))
    return p


class BarsBackfill(unittest.TestCase):
    def pub(self):
        return {"live": [{"sym": "HAS"}, {"sym": "MOMX"}], "closed": [], "bars": {"HAS": [["2026-12-01", 1, 1, 1, 1, 1]]},
                "intraday": {"live": [{"sym": "INTRA"}], "closed": [{"sym": "OLDI"}], "bars": {}}}

    def test_fetch_fills_live_momentum_and_intraday(self):
        with tempfile.TemporaryDirectory() as t:
            pub = self.pub(); asked = []
            def fetch(syms): asked.extend(syms); return {s: daily() for s in syms}
            got = ideas.ensure_bars(pub, fetch, history(t, {}))
            self.assertEqual(sorted(asked), ["INTRA", "MOMX", "OLDI"])            # HAS already had bars: not fetched again
            self.assertEqual(got, ["INTRA", "MOMX", "OLDI"])
            self.assertEqual(len(pub["bars"]["MOMX"]), 40)
            self.assertIn("INTRA", pub["intraday"]["bars"]); self.assertNotIn("INTRA", pub["bars"])

    def test_failed_download_falls_back_to_history_closes(self):
        with tempfile.TemporaryDirectory() as t:
            pub = self.pub()
            def fetch(syms): raise RuntimeError("yahoo down")
            got = ideas.ensure_bars(pub, fetch, history(t, {"MOMX": [10.0, 11.0, 12.0], "INTRA": [5.0, 6.0]}))
            self.assertEqual(got, ["INTRA", "MOMX"])                               # OLDI: no data anywhere, left alone
            self.assertEqual(pub["bars"]["MOMX"][-1], ["2026-12-01", 12.0, 12.0, 12.0, 12.0, 0])
            self.assertEqual(pub["intraday"]["bars"]["INTRA"][0][4], 5.0)

    def test_nothing_missing_does_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            pub = {"live": [{"sym": "HAS"}], "closed": [], "bars": {"HAS": [["2026-12-01", 1, 1, 1, 1, 1]]}}
            self.assertEqual(ideas.ensure_bars(pub, lambda s: self.fail("fetched"), history(t, {})), [])


    def test_failed_download_is_not_repeated_the_same_day(self):
        with tempfile.TemporaryDirectory() as t:
            pub = self.pub(); calls = []; skip = set()
            def fetch(syms): calls.append(list(syms)); return {}
            ideas.ensure_bars(pub, fetch, history(t, {}), no_fetch=skip)
            self.assertEqual(skip, {"INTRA", "MOMX", "OLDI"})
            ideas.ensure_bars(pub, fetch, history(t, {}), no_fetch=skip)
            self.assertEqual(len(calls), 1)                                        # second cycle: nothing downloaded again


class EnteredState(unittest.TestCase):
    def test_entered_idea_never_says_waiting(self):
        i = {"entry_lo": 1371.7, "entry_hi": 1408.7, "stop": 1099.85, "entry_price": 1377.2, "filled": {"price": 1377.2}}
        s = review.entry_state(i, 1359.4)                                        # SHYAMMETL 2 Dec: entered at 9:30, then dipped below the range
        self.assertTrue(s.startswith("entered at 1,377.20"), s); self.assertIn("below", s)
        self.assertTrue(review.entry_state({**i, "filled": None}, 1359.4).startswith("waiting: below"))
        self.assertTrue(review.entry_state(i, 1000).startswith("invalidated"))


if __name__ == "__main__":
    unittest.main()
