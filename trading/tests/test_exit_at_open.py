"""Dec 2026: an idea that closed below its stop is closed at the next session's 09:15 open by the market loop, not at 16:15
(CHOLAFIN 3 Dec stayed "live" all morning at the previous close). Run: python -m unittest discover tests"""
from __future__ import annotations
import sys, tempfile, unittest, datetime as dt
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from arena import ideas, ceo
from arena.clock import IST
from arena.config import load_config
from test_ideas import paths

NOW = dt.datetime(2026, 12, 3, 9, 20, tzinfo=IST)


def idea(sym, sig):
    return {"id": f"{sym}-2026-11-25-s", "sym": sym, "term": "short", "stop_rule": "close", "entry_price": 1857.5, "stop": 1787.55,
            "target": 2069.1, "filled": {"price": 1857.5, "date": "2026-11-26"}, "price_now": 1778.0, "exit_signal": sig, "status": "live"}


class ExitAtOpen(unittest.TestCase):
    def test_close_below_stop_is_closed_at_todays_open(self):
        with tempfile.TemporaryDirectory() as t:
            pp, pu = paths(t)
            wait = {"reason": "Stop-loss hit", "price": 1778.0, "date": "2026-12-02", "awaiting": True, "note": "closed below the stop: exit at the next session's open"}
            circ = {"reason": "Stop-loss hit (locked at the lower circuit: exit at the next tradable price)", "price": 90, "date": "2026-12-02", "awaiting": True}
            today = {**wait, "date": "2026-12-03"}
            pub = ideas.public(pu); pub["live"] = [idea("CHOLAFIN", wait), idea("LOCKED", circ), idea("TODAYSIG", today), idea("NOOPEN", dict(wait))]
            ideas._publish(pub, NOW, pu)
            got = ideas.exit_at_open({"CHOLAFIN": 1771.2, "LOCKED": 80.0, "TODAYSIG": 1700.0}, NOW, pu)
            self.assertEqual([g["sym"] for g in got], ["CHOLAFIN"])               # circuit lock, today's own signal and no open price: untouched
            closed = ceo.decide_exits(load_config(), NOW, ideas, pu)
            self.assertEqual([c["sym"] for c in closed], ["CHOLAFIN"])
            c = next(x for x in ideas.public(pu)["closed"] if x["sym"] == "CHOLAFIN")
            self.assertEqual((c["exit_date"], c["exit_price"]), ("2026-12-03", 1771.2))
            self.assertAlmostEqual(c["ret_pct"], round((1771.2 / 1857.5 - 1) * 100, 2))
            self.assertEqual(sorted(i["sym"] for i in ideas.public(pu)["live"]), ["LOCKED", "NOOPEN", "TODAYSIG"])


if __name__ == "__main__":
    unittest.main()
