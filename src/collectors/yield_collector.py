"""Yield Collector - fetches yield/APY data from DeFiLlama."""
import requests
from datetime import datetime
from ..database import get_db, update_collection_status
from ..config import DEFILLAMA_YIELDS, TRACKED_PROTOCOLS


def collect_yields():
    """Fetch yield pools from DeFiLlama."""
    try:
        resp = requests.get(DEFILLAMA_YIELDS, timeout=60)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        conn = get_db()
        update_collection_status(conn, "yield_collector", False, error=str(e))
        conn.close()
        return 0

    pools = data.get("data", [])
    now = datetime.utcnow().isoformat()
    conn = get_db()
    count = 0

    for pool in pools:
        project = pool.get("project", "")
        if project not in TRACKED_PROTOCOLS:
            continue

        pool_id = pool.get("pool", "")
        if not pool_id:
            continue

        conn.execute(
            """INSERT INTO yield_pools
            (pool, chain, project, symbol, tvl_usd, apy, apy_base, apy_reward,
             il_risk, stable_coin, exposure, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(pool) DO UPDATE SET
            chain=?, symbol=?, tvl_usd=?, apy=?, apy_base=?, apy_reward=?,
            il_risk=?, stable_coin=?, exposure=?, updated_at=?""",
            (
                pool_id, pool.get("chain", ""), project, pool.get("symbol", ""),
                pool.get("tvlUsd", 0) or 0, pool.get("apy", 0) or 0,
                pool.get("apyBase", 0) or 0, pool.get("apyReward", 0) or 0,
                pool.get("ilRisk", "no"), 1 if pool.get("stablecoin") else 0,
                pool.get("exposure", "single"), now,
                pool.get("chain", ""), pool.get("symbol", ""),
                pool.get("tvlUsd", 0) or 0, pool.get("apy", 0) or 0,
                pool.get("apyBase", 0) or 0, pool.get("apyReward", 0) or 0,
                pool.get("ilRisk", "no"), 1 if pool.get("stablecoin") else 0,
                pool.get("exposure", "single"), now,
            ),
        )
        count += 1

    conn.commit()
    update_collection_status(conn, "yield_collector", True, count)
    conn.close()
    return count
