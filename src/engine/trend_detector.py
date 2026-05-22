"""Trend Detector - identifies significant TVL changes and patterns."""
import json
from datetime import datetime, timedelta
from ..database import get_db
from ..config import RISK_THRESHOLDS


def detect_trends():
    """Detect TVL trends for tracked protocols."""
    conn = get_db()
    now = datetime.utcnow()
    one_day_ago = (now - timedelta(hours=24)).isoformat()
    one_hour_ago = (now - timedelta(hours=1)).isoformat()

    trends = []
    protocols = conn.execute("SELECT slug, name, tvl, tvl_change_pct FROM protocols").fetchall()

    for p in protocols:
        p = dict(p)
        slug = p["slug"]
        current_tvl = p.get("tvl", 0) or 0

        # Get 24h ago TVL
        row_24h = conn.execute(
            "SELECT tvl FROM tvl_history WHERE slug=? AND timestamp<=? ORDER BY timestamp DESC LIMIT 1",
            (slug, one_day_ago),
        ).fetchone()
        tvl_24h = row_24h["tvl"] if row_24h else current_tvl

        # Get 1h ago TVL
        row_1h = conn.execute(
            "SELECT tvl FROM tvl_history WHERE slug=? AND timestamp<=? ORDER BY timestamp DESC LIMIT 1",
            (slug, one_hour_ago),
        ).fetchone()
        tvl_1h = row_1h["tvl"] if row_1h else current_tvl

        # Calculate changes
        change_24h = ((current_tvl - tvl_24h) / tvl_24h * 100) if tvl_24h > 0 else 0
        change_1h = ((current_tvl - tvl_1h) / tvl_1h * 100) if tvl_1h > 0 else 0

        trend = {
            "slug": slug,
            "name": p["name"],
            "tvl": current_tvl,
            "change_24h": round(change_24h, 2),
            "change_1h": round(change_1h, 2),
            "signal": "neutral",
        }

        # Classify signal
        if change_24h < RISK_THRESHOLDS["tvl_change_critical"] * 100:
            trend["signal"] = "critical_drop"
        elif change_24h < RISK_THRESHOLDS["tvl_change_warning"] * 100:
            trend["signal"] = "warning_drop"
        elif change_24h > 20:
            trend["signal"] = "surge"
        elif change_24h > 10:
            trend["signal"] = "growth"
        elif change_1h < -5:
            trend["signal"] = "rapid_decline"
        elif change_1h > 5:
            trend["signal"] = "rapid_growth"

        trends.append(trend)

    # Sort by absolute 24h change (biggest movers first)
    trends.sort(key=lambda x: abs(x["change_24h"]), reverse=True)

    # Save result
    conn.execute(
        "INSERT INTO analysis_results (analysis_type, result_json, created_at) VALUES (?,?,?)",
        ("trend_analysis", json.dumps(trends), now.isoformat()),
    )
    conn.commit()
    conn.close()

    return trends
