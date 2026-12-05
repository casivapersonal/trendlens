"""python pipeline/rule_lock.py -> web/rule_lock.json: freezes the momentum rule so the live record can be trusted (idea from MarketLab's
shadow contract, built in AlgoLens first). Stores the SHA-256 of the momentum_score source and the rule constants (entry/exit rank, liquidity floor,
medium stop from config). trading/tests/test_rule_lock.py fails if the rule changes without the lock being re-issued, which is a visible, dated commit.
Back-test numbers (STATS text and periods) are NOT part of the lock: they are expected to change when the back-test is re-run."""
import hashlib, inspect, json, sys, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core

LOCK = HERE.parent / "web" / "rule_lock.json"


def build() -> dict:
    cfg = tomllib.loads((HERE.parent / "trading" / "config.toml").read_text())
    stop = None
    def find(d):
        nonlocal stop
        for k, v in d.items():
            if k == "medium_stop_atr": stop = v
            elif isinstance(v, dict): find(v)
    find(cfg)
    return {"rule": {"entry_rank": core.ENTRY_RANK, "exit_rank": core.EXIT_RANK, "min_turnover_cr": core.MIN_TURNOVER_CR,
                     "min_price": core.MIN_PRICE, "medium_stop_atr": stop},
            "momentum_score_sha256": hashlib.sha256(inspect.getsource(core.momentum_score).encode()).hexdigest()}


if __name__ == "__main__":
    LOCK.write_text(json.dumps(build(), indent=1) + "\n"); print("wrote", LOCK)
