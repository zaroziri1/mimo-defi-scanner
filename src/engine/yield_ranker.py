"""Yield Ranker - ranks yield pools by risk-adjusted APY."""
import json
from datetime import datetime
from ..database import get_db
from ..config import RISK_THRESHOLDS


def rank_yields():
    """Rank yield pools by risk-adjusted APY."""
    conn = get_db()

    # Get all pools with TVL > $100K
    pools = conn.execute(
        "SELECT * FROM yield_pools WHERE tvl_usd > 100000 ORDER BY apy DESC"
    ).fetchall()

    ranked = []
    for p in pools:
        p = dict(p)
        apy = p.get("apy", 0) or 0
        tvl = p.get("tvl_usd", 0) or 0
        il_risk = p.get("il_risk", "no")
        stable = p.get("stable_coin", 0)

        # Risk-adjusted score
        risk_factor = 1.0
        if il_risk == "yes":
            risk_factor *= 0.7
        if not stable and "USD" in (p.get("symbol", "") or ""):
            risk_factor *= 0.9
        if apy > RISK_THRESHOLDS["apy_extreme"]:
            risk_factor *= 0.3
        elif apy > RISK_THRESHOLDS["apy_suspicious"]:
            risk_factor *= 0.6
        if tvl < 1_000_000:
            risk_factor *= 0.7

        risk_adjusted_apy = apy * risk_factor

        ranked.append({
            "pool": p["pool"],
            "chain": p.get("chain", ""),
            "project": p.get("project", ""),
            "symbol": p.get("symbol", ""),
            "tvl_usd": tvl,
            "apy": round(apy, 2),
            "apy_base": round(p.get("apy_base", 0) or 0, 2),
            "apy_reward": round(p.get("apy_reward", 0) or 0, 2),
            "risk_adjusted_apy": round(risk_adjusted_apy, 2),
            "il_risk": il_risk,
            "stable_coin": bool(stable),
        })

    # Sort by risk-adjusted APY
    ranked.sort(key=lambda x: x["risk_adjusted_apy"], reverse=True)

    # Save result
    now = datetime.utcnow().isoformat()
    conn.execute(
        "INSERT INTO analysis_results (analysis_type, result_json, created_at) VALUES (?,?,?)",
        ("yield_ranking", json.dumps(ranked[:50]), now),
    )
    conn.commit()
    conn.close()

    return ranked[:50]
