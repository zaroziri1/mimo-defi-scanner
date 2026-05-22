"""Governance Watcher - monitors DAO proposals via Snapshot API."""
import requests
from datetime import datetime, timezone
from ..database import get_db, update_collection_status

SNAPSHOT_API = "https://hub.snapshot.org/graphql"

SNAPSHOT_SPACES = {
    "aave": "aave.eth",
    "uniswap": "uniswapgovernance.eth",
    "makerdao": "makerdao.eth",
    "compound-finance": "comp-vote.eth",
    "curve-dex": "curve.eth",
    "balancer-v2": "balancer.eth",
    "sushiswap": "sushigov.eth",
    "yearn-finance": "ybaby.eth",
    "synthetix": "snxgov.eth",
    "lido": "lido-snapshot.eth",
    "rocket-pool": "rocketpool-dao.eth",
}


def collect_governance():
    """Fetch active proposals from Snapshot."""
    conn = get_db()
    count = 0
    now = datetime.utcnow().isoformat()

    for protocol, space in SNAPSHOT_SPACES.items():
        query = '{ proposals(first:5, skip:0, where:{space_in:["%s"]}, orderBy:"created", orderDirection:desc) { id title state choices scores start end link } }' % space

        try:
            resp = requests.post(SNAPSHOT_API, json={"query": query}, timeout=15)
            proposals = resp.json().get("data", {}).get("proposals", [])
        except Exception:
            continue

        for prop in proposals:
            scores = prop.get("scores", [])
            votes_for = scores[0] if len(scores) > 0 else 0
            votes_against = scores[1] if len(scores) > 1 else 0

            start_dt = datetime.fromtimestamp(prop.get("start", 0), tz=timezone.utc).isoformat() if prop.get("start") else None
            end_dt = datetime.fromtimestamp(prop.get("end", 0), tz=timezone.utc).isoformat() if prop.get("end") else None

            conn.execute(
                """INSERT INTO governance
                (protocol, title, status, votes_for, votes_against, start_date, end_date, link, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (protocol, prop.get("title", ""), prop.get("state", ""),
                 votes_for, votes_against, start_dt, end_dt,
                 prop.get("link", ""), now),
            )
            count += 1

    conn.commit()
    update_collection_status(conn, "governance_watcher", True, count)
    conn.close()
    return count
