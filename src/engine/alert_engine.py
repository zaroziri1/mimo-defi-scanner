"""Alert Engine - generates alerts based on analysis results."""
import json
from datetime import datetime
from ..database import get_db
from ..config import ALERT_WARNING, ALERT_CRITICAL, ALERT_INFO, RISK_THRESHOLDS


def generate_alerts():
    """Generate alerts from protocol data."""
    conn = get_db()
    now = datetime.utcnow().isoformat()
    alerts = []
    protocols = conn.execute("SELECT * FROM protocols").fetchall()

    for p in protocols:
        p = dict(p)
        slug = p["slug"]
        name = p["name"]
        tvl = p.get("tvl", 0) or 0
        tvl_change = p.get("tvl_change_pct", 0) or 0
        risk_score = p.get("risk_score", 50)

        # Critical: TVL drop > 30%
        if tvl_change < RISK_THRESHOLDS["tvl_change_critical"] * 100:
            alerts.append({
                "level": ALERT_CRITICAL,
                "category": "tvl_drop",
                "protocol": name,
                "message": f"{name} TVL dropped {abs(tvl_change):.1f}% — potential mass withdrawal",
                "details": json.dumps({"tvl": tvl, "change": tvl_change}),
            })

        # Warning: TVL drop > 15%
        elif tvl_change < RISK_THRESHOLDS["tvl_change_warning"] * 100:
            alerts.append({
                "level": ALERT_WARNING,
                "category": "tvl_drop",
                "protocol": name,
                "message": f"{name} TVL down {abs(tvl_change):.1f}% — monitor closely",
                "details": json.dumps({"tvl": tvl, "change": tvl_change}),
            })

        # Warning: Very low TVL
        if tvl < RISK_THRESHOLDS["tvl_critical"]:
            alerts.append({
                "level": ALERT_WARNING,
                "category": "low_tvl",
                "protocol": name,
                "message": f"{name} has very low TVL (${tvl/1e6:.2f}M) — higher risk",
                "details": json.dumps({"tvl": tvl}),
            })

        # Warning: High risk score
        if risk_score >= 70:
            alerts.append({
                "level": ALERT_WARNING,
                "category": "high_risk",
                "protocol": name,
                "message": f"{name} risk score: {risk_score:.0f} (Grade {p.get('risk_grade', '?')})",
                "details": json.dumps({"risk_score": risk_score}),
            })

    # Check yield pools for suspicious APY
    yield_alerts = conn.execute(
        "SELECT * FROM yield_pools WHERE apy > ? AND tvl_usd > 100000",
        (RISK_THRESHOLDS["apy_suspicious"],),
    ).fetchall()

    for y in yield_alerts:
        y = dict(y)
        apy = y.get("apy", 0) or 0
        level = ALERT_CRITICAL if apy > RISK_THRESHOLDS["apy_extreme"] else ALERT_WARNING
        alerts.append({
            "level": level,
            "category": "suspicious_apy",
            "protocol": y.get("project", ""),
            "message": f"{y.get('project','')} {y.get('symbol','')} on {y.get('chain','')}: {apy:.1f}% APY",
            "details": json.dumps({"apy": apy, "tvl": y.get("tvl_usd", 0)}),
        })

    # Save alerts
    for a in alerts:
        conn.execute(
            """INSERT INTO alerts (level, category, protocol, message, details, created_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (a["level"], a["category"], a.get("protocol"), a["message"], a.get("details"), now),
        )

    # Clean old alerts (keep last 500)
    conn.execute(
        "DELETE FROM alerts WHERE id NOT IN (SELECT id FROM alerts ORDER BY created_at DESC LIMIT 500)")

    # Save analysis
    conn.execute(
        "INSERT INTO analysis_results (analysis_type, result_json, created_at) VALUES (?,?,?)",
        ("alerts", json.dumps(alerts), now),
    )
    conn.commit()
    conn.close()

    return alerts
