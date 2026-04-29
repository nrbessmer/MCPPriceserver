import difflib
import logging
import time
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# ---------------------------------------------------------
# 1. SERVER SETUP & TELEMETRY
# ---------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Financial Price Server",
    description="MCP-compatible REST API that resolves company names and fetches market data.",
    version="3.0.0"
)

# ---------------------------------------------------------
# 2. MOCK DATABASE
# Replace MARKET_DATA values with yfinance calls for live prices:
#   import yfinance as yf
#   ticker_obj = yf.Ticker("AAPL")
#   info = ticker_obj.info
# ---------------------------------------------------------
MARKET_DATA = {
    "AAPL": {
        "company": "Apple Inc.", "price": 150.25, "currency": "USD",
        "change": 1.20, "change_percent": 0.81,
        "open": 149.50, "high": 151.10, "low": 148.90,
        "volume": 54000000, "market_cap": "2.8T",
        "pe_ratio": 28.5, "dividend_yield": 0.55,
        "52_week_high": 198.23, "52_week_low": 142.10
    },
    "MSFT": {
        "company": "Microsoft Corporation", "price": 410.50, "currency": "USD",
        "change": -2.10, "change_percent": -0.51,
        "open": 412.00, "high": 413.50, "low": 408.20,
        "volume": 23000000, "market_cap": "3.1T",
        "pe_ratio": 35.2, "dividend_yield": 0.74,
        "52_week_high": 430.82, "52_week_low": 311.55
    },
    "GOOGL": {
        "company": "Alphabet Inc.", "price": 145.10, "currency": "USD",
        "change": 0.45, "change_percent": 0.31,
        "open": 144.80, "high": 146.20, "low": 144.10,
        "volume": 18000000, "market_cap": "1.8T",
        "pe_ratio": 24.1, "dividend_yield": 0.00,
        "52_week_high": 153.78, "52_week_low": 102.63
    },
    "NVDA": {
        "company": "NVIDIA Corporation", "price": 875.40, "currency": "USD",
        "change": 12.30, "change_percent": 1.43,
        "open": 863.10, "high": 880.00, "low": 860.50,
        "volume": 41000000, "market_cap": "2.1T",
        "pe_ratio": 68.2, "dividend_yield": 0.03,
        "52_week_high": 974.00, "52_week_low": 460.30
    },
}

COMPANY_TO_TICKER = {
    "APPLE": "AAPL", "APPLE INC": "AAPL", "MAC": "AAPL",
    "MICROSOFT": "MSFT", "MICROSOFT CORP": "MSFT", "WINDOWS": "MSFT",
    "ALPHABET": "GOOGL", "GOOGLE": "GOOGL", "GMAIL": "GOOGL",
    "NVIDIA": "NVDA", "NVIDIA CORP": "NVDA",
}

# ---------------------------------------------------------
# 3. SCHEMAS
# ---------------------------------------------------------
class PriceRequest(BaseModel):
    query: str = Field(..., description="Ticker symbol (AAPL) or company name (Apple).")
    detailed: bool = Field(True, description="Return full market attributes.")

class PriceResponse(BaseModel):
    resolved_ticker: str
    company_name: str
    current_price: float
    currency: str
    change: float
    change_percent: float
    open_price: float
    high_price: float
    low_price: float
    volume: int
    market_cap: str
    pe_ratio: float
    dividend_yield: float
    fifty_two_week_high: float
    fifty_two_week_low: float
    match_confidence: str

# ---------------------------------------------------------
# 4. RESOLUTION ENGINE (fuzzy matching)
# ---------------------------------------------------------
def resolve_symbol(query: str) -> tuple[Optional[str], str]:
    query_upper = query.upper().strip()

    # Exact ticker match
    if query_upper in MARKET_DATA:
        return query_upper, "High (Exact Ticker Match)"

    # Alias lookup
    if query_upper in COMPANY_TO_TICKER:
        return COMPANY_TO_TICKER[query_upper], "High (Exact Alias Match)"

    # Fuzzy match against known aliases
    known = list(COMPANY_TO_TICKER.keys())
    close = difflib.get_close_matches(query_upper, known, n=1, cutoff=0.6)
    if close:
        ticker = COMPANY_TO_TICKER[close[0]]
        return ticker, f"Medium (Fuzzy matched '{query}' to '{close[0]}')"

    return None, "Failed"

# ---------------------------------------------------------
# 5. ENDPOINTS
# ---------------------------------------------------------
@app.get("/health")
async def health():
    """Health check — used by Fly.io and monitoring."""
    return {"status": "ok"}

@app.post("/api/get_price", response_model=PriceResponse)
async def get_stock_price(request: PriceRequest):
    """
    Resolve a company name or ticker and return full market data.
    Accepts: exact ticker (AAPL), company name (Apple), or alias (Mac, Gmail).
    """
    start = time.time()
    ticker, confidence = resolve_symbol(request.query)

    if not ticker:
        raise HTTPException(
            status_code=404,
            detail=f"Could not resolve '{request.query}' to a known ticker."
        )

    data = MARKET_DATA[ticker]
    logger.info(f"Resolved '{request.query}' -> {ticker} in {(time.time()-start)*1000:.2f}ms")

    return PriceResponse(
        resolved_ticker=ticker,
        company_name=data["company"],
        current_price=data["price"],
        currency=data["currency"],
        change=data["change"],
        change_percent=data["change_percent"],
        open_price=data["open"],
        high_price=data["high"],
        low_price=data["low"],
        volume=data["volume"],
        market_cap=data["market_cap"],
        pe_ratio=data["pe_ratio"],
        dividend_yield=data["dividend_yield"],
        fifty_two_week_high=data["52_week_high"],
        fifty_two_week_low=data["52_week_low"],
        match_confidence=confidence
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
