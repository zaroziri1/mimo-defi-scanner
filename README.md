# MiMo DeFi Protocol Scanner Engine

Real-time DeFi protocol monitoring & risk analysis engine powered by **MiMo v2.5 Pro**.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Background Workers                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │   TVL    │ │  Yield   │ │Governance│ │  Engine  │  │
│  │Collector │ │Collector │ │ Watcher  │ │ Analysis │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘  │
│       │             │            │             │         │
│       └─────────────┴────────────┴─────────────┘         │
│                          │                                │
│                    ┌─────▼─────┐                          │
│                    │  SQLite   │                          │
│                    │ Database  │                          │
│                    └─────┬─────┘                          │
│                          │                                │
│                    ┌─────▼─────┐                          │
│                    │ WebSocket │──→ Real-time Dashboard   │
│                    │  Server   │                          │
│                    └───────────┘                          │
└─────────────────────────────────────────────────────────┘
```

## Modules

### Collectors (Background Workers)
- **TVL Collector** — Fetches protocol TVL from DeFiLlama every 5 min
- **Yield Collector** — Fetches yield/APY data every 10 min
- **Governance Watcher** — Monitors DAO proposals via Snapshot every 15 min

### Analysis Engine
- **Risk Calculator** — Multi-factor risk scoring (TVL, volatility, category, chain exposure)
- **Yield Ranker** — Risk-adjusted APY ranking with IL and stability factors
- **Trend Detector** — TVL trend analysis (24h/1h changes, signal classification)
- **Alert Engine** — Generates alerts for TVL drops, suspicious APY, high risk

### Dashboard
- Real-time WebSocket updates (no polling)
- 7 tabs: Overview, Protocols, Yield Pools, Trends, Alerts, Governance, Event Log
- Protocol risk grades (A-F) with factor breakdown
- Chain distribution visualization

## Data Sources
- **DeFiLlama** — Protocol TVL, yield pools (free, no API key)
- **Snapshot** — Governance proposals (free, no API key)

## Deployment

```bash
pip install -r requirements.txt
python -m src.main
```

## Tech Stack
- Python FastAPI + asyncio background workers
- SQLite (WAL mode)
- WebSocket (real-time push)
- Vanilla HTML/CSS/JS frontend

## Powered By
- [MiMo](https://github.com/XiaomiMiMo/MiMo) — Xiaomi's AI Reasoning Model
- [DeFiLlama](https://defillama.com) — DeFi Data
