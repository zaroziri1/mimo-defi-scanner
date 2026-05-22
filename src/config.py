"""Configuration for DeFi Protocol Scanner Engine."""

# ── API Endpoints ──────────────────────────────────────────────
DEFILLAMA_PROTOCOLS = "https://api.llama.fi/protocols"
DEFILLAMA_TVL_CHART = "https://api.llama.fi/protocol/{slug}"
DEFILLAMA_YIELDS = "https://yields.llama.fi/pools"
DEFILLAMA_STABLECOINS = "https://stablecoins.llama.fi/stablecoins"

# ── Collection Intervals (seconds) ─────────────────────────────
TVL_INTERVAL = 300        # 5 minutes
YIELD_INTERVAL = 600      # 10 minutes
LIQUIDATION_INTERVAL = 300 # 5 minutes
GOVERNANCE_INTERVAL = 900  # 15 minutes
ENGINE_INTERVAL = 120      # 2 minutes (analysis engine)

# ── Protocol Tracking ─────────────────────────────────────────
# Top protocols to track (DeFiLlama slugs)
TRACKED_PROTOCOLS = [
    "aave", "lido", "makerdao", "uniswap", "compound-finance",
    "curve-dex", "convex-finance", "eigenlayer", "pendle",
    "morpho", "spark", "sky", "ethena", "jito-liquid-staking",
    "raydium", "jupiter-exchange-prime", "marinade-finance",
    "benqi-lending", "trader-joe", "gmx", "radiant-v2",
    "aerodrome", "velodrome", "pancakeswap", "sushiswap",
    "yearn-finance", "synthetix", "balancer-v2", "1inch",
    "rocket-pool", "frax", "liquity", "venus", "alpaca-finance",
    "stargate", "hop-protocol", "across-protocol", "synapse",
    "wormhole", "layerzero",
]

# Top 20 protocols by TVL for dashboard focus
TOP_PROTOCOLS = [
    "aave", "lido", "makerdao", "uniswap", "compound-finance",
    "curve-dex", "eigenlayer", "pendle", "morpho", "spark",
    "sky", "ethena", "raydium", "jupiter-exchange-prime",
    "rocket-pool", "convex-finance", "pancakeswap", "balancer-v2",
    "gmx", "sushiswap",
]

# ── Risk Thresholds ────────────────────────────────────────────
RISK_THRESHOLDS = {
    "tvl_critical": 1_000_000,        # < $1M = high risk
    "tvl_low": 10_000_000,            # < $10M = medium risk
    "tvl_medium": 100_000_000,        # < $100M = moderate
    "tvl_change_warning": -0.15,      # -15% TVL drop = warning
    "tvl_change_critical": -0.30,     # -30% TVL drop = critical
    "apy_suspicious": 100,            # > 100% APY = suspicious
    "apy_extreme": 500,               # > 500% APY = extreme risk
}

# ── Alert Levels ───────────────────────────────────────────────
ALERT_INFO = "info"
ALERT_WARNING = "warning"
ALERT_CRITICAL = "critical"

# ── Database ───────────────────────────────────────────────────
DB_PATH = "/root/mimo-defi-scanner/data/scanner.db"

# ── Server ─────────────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = 80
