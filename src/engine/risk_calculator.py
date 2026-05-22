"""Risk Calculator - scores protocol risk based on multiple factors."""
from datetime import datetime
from ..database import get_db
from ..config import RISK_THRESHOLDS


def calculate_risk():
    """Calculate risk scores for all tracked protocols."""
    conn = get_db()
    protocols = conn.execute("SELECT * FROM protocols").fetchall()
    results = []

    for p in protocols:
        p = dict(p)
        score = 50  # Base score
        factors = []

        # Factor 1: TVL size (lower TVL = higher risk)
        tvl = p.get("tvl", 0) or 0
        if tvl < RISK_THRESHOLDS["tvl_critical"]:
            score += 30
            factors.append("Very low TVL (<$1M)")
        elif tvl < RISK_THRESHOLDS["tvl_low"]:
            score += 20
            factors.append("Low TVL (<$10M)")
        elif tvl < RISK_THRESHOLDS["tvl_medium"]:
            score += 10
            factors.append("Medium TVL (<$100M)")
        elif tvl > 1_000_000_000:
            score -= 15
            factors.append("Very high TVL (>$1B)")

        # Factor 2: TVL change (drop = risk)
        tvl_change = p.get("tvl_change_pct", 0) or 0
        if tvl_change < RISK_THRESHOLDS["tvl_change_critical"]:
            score += 25
            factors.append(f"Critical TVL drop ({tvl_change:.1f}%)")
        elif tvl_change < RISK_THRESHOLDS["tvl_change_warning"]:
            score += 15
            factors.append(f"TVL dropping ({tvl_change:.1f}%)")
        elif tvl_change > 10:
            score -= 5
            factors.append(f"TVL growing ({tvl_change:.1f}%)")

        # Factor 3: Category risk
        category = (p.get("category", "") or "").lower()
        high_risk_cats = ["yield", "leveraged farming", "options", "derivatives", "algorithmic"]
        medium_risk_cats = ["dex", "lending", "bridge", "cdp"]
        low_risk_cats = ["liquid staking", "restaking", "rwa"]

        if any(c in category for c in high_risk_cats):
            score += 15
            factors.append(f"High-risk category ({category})")
        elif any(c in category for c in medium_risk_cats):
            score += 5
        elif any(c in category for c in low_risk_cats):
            score -= 10
            factors.append(f"Low-risk category ({category})")

        # Factor 4: Multi-chain presence (more chains = more risk surface)
        chains_str = p.get("chains", "") or ""
        num_chains = len(chains_str.split(",")) if chains_str else 0
        if num_chains > 10:
            score += 5
        elif num_chains == 1:
            score -= 5

        # Clamp score
        score = max(0, min(100, score))

        # Grade
        if score <= 25:
            grade = "A"
        elif score <= 40:
            grade = "B"
        elif score <= 55:
            grade = "C"
        elif score <= 70:
            grade = "D"
        else:
            grade = "F"

        conn.execute(
            "UPDATE protocols SET risk_score=?, risk_grade=? WHERE slug=?",
            (score, grade, p["slug"]),
        )

        results.append({
            "slug": p["slug"],
            "name": p["name"],
            "risk_score": score,
            "risk_grade": grade,
            "factors": factors,
            "tvl": tvl,
        })

    conn.commit()

    # Save analysis result
    now = datetime.utcnow().isoformat()
    import json
    conn.execute(
        "INSERT INTO analysis_results (analysis_type, result_json, created_at) VALUES (?,?,?)",
        ("risk_analysis", json.dumps(results), now),
    )
    conn.commit()
    conn.close()

    return results
