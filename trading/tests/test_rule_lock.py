import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "pipeline"))
import rule_lock

def test_rule_matches_lock():
    saved = json.loads(rule_lock.LOCK.read_text())
    assert saved == rule_lock.build(), "momentum rule changed after the lock: re-issue with python pipeline/rule_lock.py (a visible commit)"
    assert saved["rule"]["medium_stop_atr"] is not None
