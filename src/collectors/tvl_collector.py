"""TVL Collector - fetches protocol TVL data from DeFiLlama."""
import requests
from datetime import datetime
from ..database import get_db, update_collection_status
from ..config import DEFILLAMA_PROTOCOLS, TRACKED_PROTOCOLS


def collect_tvl():
    """Fetch TVL for tracked protocols from DeFiLlama."""
    try:
        resp = requests.get(DEFILLAMA_PROTOCOLS, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        conn = get_db()
        update_collection_status(conn, "tvl_collector", False, error=str(e))
        conn.close()
        return 0

    now = datetime.utcnow().isoformat()
    conn = get_db()
    count = 0

    for p in data:
        slug = p.get("slug", "")
        if slug not in TRACKED_PROTOCOLS:
            continue

        tvl = p.get("tvl", 0) or 0
        chains_list = p.get("chains", [])
        chains_str = ",".join(chains_list) if chains_list else ""

        # Get previous TVL for change calculation
        row = conn.execute("SELECT tvl FROM protocols WHERE slug=?", (slug,)).fetchone()
        tvl_prev = row["tvl"] if row else tvl
        tvl_change = ((tvl - tvl_prev) / tvl_prev * 100) if tvl_prev > 0 else 0

        conn.execute(
            """INSERT INTO protocols (slug, name, category, chain, tvl, tvl_prev,
            tvl_change_pct, chains, url, description, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
            name=?, category=?, chain=?, tvl=?, tvl_prev=?, tvl_change_pct=?,
            chains=?, url=?, description=?, updated_at=?""",
            (
                slug, p.get("name", ""), p.get("category", ""), p.get("chain", ""),
                tvl, tvl_prev, tvl_change, chains_str, p.get("url", ""),
                (p.get("description", "") or "")[:200], now,
                p.get("name", ""), p.get("category", ""), p.get("chain", ""),
                tvl, tvl_prev, tvl_change, chains_str, p.get("url", ""),
                (p.get("description", "") or "")[:200], now,
            ),
        )

        # Store TVL history
        conn.execute("INSERT INTO tvl_history (slug, tvl, timestamp) VALUES (?,?,?)",
                     (slug, tvl, now))
        count += 1

    # Clean old history (keep ~2016 entries = 7 days at 5min)
    conn.execute(
        "DELETE FROM tvl_history WHERE id NOT IN "
        "(SELECT id FROM tvl_history ORDER BY timestamp DESC LIMIT 2016)")

    conn.commit()
    update_collection_status(conn, "tvl_collector", True, count)
    conn.close()
    return count
