"""MiMo DeFi Protocol Scanner Engine - Main Application
Background workers + real-time WebSocket + dashboard.
"""
import asyncio
import json
import os
import time
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db, get_db, get_collection_status
from .collectors.tvl_collector import collect_tvl
from .collectors.yield_collector import collect_yields
from .collectors.governance_watcher import collect_governance
from .engine.risk_calculator import calculate_risk
from .engine.yield_ranker import rank_yields
from .engine.trend_detector import detect_trends
from .engine.alert_engine import generate_alerts
from .config import (
    TVL_INTERVAL, YIELD_INTERVAL, GOVERNANCE_INTERVAL,
    ENGINE_INTERVAL, TOP_PROTOCOLS, HOST, PORT,
)


# ── WebSocket Manager ──────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, message: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


# ── Background Workers ─────────────────────────────────────────
async def tvl_worker():
    """Collect TVL data every TVL_INTERVAL seconds."""
    while True:
        try:
            count = await asyncio.to_thread(collect_tvl)
            await manager.broadcast({"type": "tvl_update", "count": count, "time": datetime.utcnow().isoformat()})
        except Exception as e:
            await manager.broadcast({"type": "error", "module": "tvl_collector", "error": str(e)})
        await asyncio.sleep(TVL_INTERVAL)


async def yield_worker():
    """Collect yield data every YIELD_INTERVAL seconds."""
    while True:
        try:
            count = await asyncio.to_thread(collect_yields)
            await manager.broadcast({"type": "yield_update", "count": count, "time": datetime.utcnow().isoformat()})
        except Exception as e:
            await manager.broadcast({"type": "error", "module": "yield_collector", "error": str(e)})
        await asyncio.sleep(YIELD_INTERVAL)


async def governance_worker():
    """Collect governance proposals every GOVERNANCE_INTERVAL seconds."""
    while True:
        try:
            count = await asyncio.to_thread(collect_governance)
            await manager.broadcast({"type": "governance_update", "count": count, "time": datetime.utcnow().isoformat()})
        except Exception as e:
            await manager.broadcast({"type": "error", "module": "governance_watcher", "error": str(e)})
        await asyncio.sleep(GOVERNANCE_INTERVAL)


async def engine_worker():
    """Run analysis engine every ENGINE_INTERVAL seconds."""
    while True:
        try:
            risks = await asyncio.to_thread(calculate_risk)
            yields_ranked = await asyncio.to_thread(rank_yields)
            trends = await asyncio.to_thread(detect_trends)
            alerts = await asyncio.to_thread(generate_alerts)
            await manager.broadcast({
                "type": "analysis_update",
                "risk_count": len(risks),
                "yield_count": len(yields_ranked),
                "trend_count": len(trends),
                "alert_count": len(alerts),
                "time": datetime.utcnow().isoformat(),
            })
        except Exception as e:
            await manager.broadcast({"type": "error", "module": "engine", "error": str(e)})
        await asyncio.sleep(ENGINE_INTERVAL)


# ── Lifecycle ──────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Run initial data collection
    await asyncio.to_thread(collect_tvl)
    await asyncio.to_thread(collect_yields)
    await asyncio.to_thread(collect_governance)
    # Run initial analysis
    await asyncio.to_thread(calculate_risk)
    await asyncio.to_thread(rank_yields)
    await asyncio.to_thread(detect_trends)
    await asyncio.to_thread(generate_alerts)
    # Start background workers
    tasks = [
        asyncio.create_task(tvl_worker()),
        asyncio.create_task(yield_worker()),
        asyncio.create_task(governance_worker()),
        asyncio.create_task(engine_worker()),
    ]
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title="MiMo DeFi Protocol Scanner Engine", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── WebSocket ──────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(ws)


# ── API Endpoints ──────────────────────────────────────────────
@app.get("/")
async def index():
    return FileResponse("/root/mimo-defi-scanner/src/index.html")


@app.get("/api/dashboard")
async def get_dashboard():
    """Get full dashboard data."""
    conn = get_db()
    protocols = conn.execute(
        "SELECT * FROM protocols ORDER BY tvl DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return {"protocols": [dict(p) for p in protocols]}


@app.get("/api/protocols")
async def get_protocols():
    """Get all tracked protocols."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM protocols ORDER BY tvl DESC").fetchall()
    conn.close()
    return {"protocols": [dict(r) for r in rows]}


@app.get("/api/protocol/{slug}")
async def get_protocol(slug: str):
    """Get single protocol detail + history."""
    conn = get_db()
    p = conn.execute("SELECT * FROM protocols WHERE slug=?", (slug,)).fetchone()
    if not p:
        conn.close()
        return JSONResponse({"error": "Protocol not found"}, status_code=404)

    history = conn.execute(
        "SELECT tvl, timestamp FROM tvl_history WHERE slug=? ORDER BY timestamp",
        (slug,),
    ).fetchall()

    # Get yield pools for this protocol
    yields = conn.execute(
        "SELECT * FROM yield_pools WHERE project=? ORDER BY apy DESC LIMIT 20",
        (slug,),
    ).fetchall()

    conn.close()
    return {
        "protocol": dict(p),
        "history": [dict(h) for h in history],
        "yield_pools": [dict(y) for y in yields],
    }


@app.get("/api/yields")
async def get_yields():
    """Get top yield pools."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM yield_pools WHERE tvl_usd > 100000 ORDER BY apy DESC LIMIT 100"
    ).fetchall()
    conn.close()
    return {"pools": [dict(r) for r in rows]}


@app.get("/api/trends")
async def get_trends():
    """Get latest trend analysis."""
    conn = get_db()
    row = conn.execute(
        "SELECT result_json FROM analysis_results WHERE analysis_type='trend_analysis' ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    conn.close()
    if row:
        return {"trends": json.loads(row["result_json"])}
    return {"trends": []}


@app.get("/api/alerts")
async def get_alerts():
    """Get recent alerts."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM alerts ORDER BY created_at DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return {"alerts": [dict(r) for r in rows]}


@app.get("/api/governance")
async def get_governance():
    """Get governance proposals."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM governance ORDER BY updated_at DESC LIMIT 30"
    ).fetchall()
    conn.close()
    return {"proposals": [dict(r) for r in rows]}


@app.get("/api/status")
async def get_status():
    """Get collection status."""
    conn = get_db()
    status = get_collection_status(conn)
    conn.close()
    return {"collectors": status}


@app.get("/api/risk")
async def get_risk():
    """Get risk analysis results."""
    conn = get_db()
    row = conn.execute(
        "SELECT result_json FROM analysis_results WHERE analysis_type='risk_analysis' ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    conn.close()
    if row:
        return {"risk": json.loads(row["result_json"])}
    return {"risk": []}


# ── Run ────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
