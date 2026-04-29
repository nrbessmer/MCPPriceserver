"""
mcp_server.py
-------------
MCP wrapper for priceserver.py.
Exposes get_price and list_tickers as MCP tools so any
MCP-compatible agent (Claude Desktop, Cursor, etc.) can
call your price server directly.
"""

import sys
import httpx
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------
# MCP SERVER SETUP (FIXED)
# ---------------------------------------------------------
mcp = FastMCP("FinancialPriceServer")

# Point this at your running priceserver
PRICE_SERVER_URL = "http://localhost:8000"

# ---------------------------------------------------------
# TOOLS
# ---------------------------------------------------------

@mcp.tool()
def get_price(query: str) -> dict:
    """
    Get full market data for a stock by ticker or company name.

    Call this when the user asks about a stock price, market cap,
    P/E ratio, day range, 52-week range, volume, or dividend yield.

    Accepts exact tickers (AAPL), company names (Apple),
    or informal aliases (Mac, Gmail, Windows).
    """
    try:
        r = httpx.post(
            f"{PRICE_SERVER_URL}/api/get_price",
            json={"query": query, "detailed": True},
            timeout=10.0
        )
        r.raise_for_status()
        return r.json()
    except httpx.HTTPStatusError as e:
        return {"error": f"Could not resolve '{query}': {e.response.json().get('detail', str(e))}"}
    except Exception as e:
        return {"error": f"Price server unavailable: {str(e)}"}


@mcp.tool()
def list_tickers() -> dict:
    """
    List all available stock tickers and company names.
    Call this when the user asks what stocks are available,
    or before calling get_price if you are unsure of the ticker.
    """
    return {
        "tickers": {
            "AAPL":  "Apple Inc.",
            "MSFT":  "Microsoft Corporation",
            "GOOGL": "Alphabet Inc.",
            "NVDA":  "NVIDIA Corporation",
        },
        "aliases": [
            "Apple / Mac → AAPL",
            "Microsoft / Windows → MSFT",
            "Google / Gmail / Alphabet → GOOGL",
            "Nvidia → NVDA",
        ],
        "note": "Also accepts fuzzy matches — 'Microsft' still resolves to MSFT."
    }

# ---------------------------------------------------------
# RUN
# ---------------------------------------------------------
if __name__ == "__main__":
    if "--remote" in sys.argv:
        print("Starting MCP server (HTTP/SSE) on port 8080...")
        mcp.run(transport="sse", host="0.0.0.0", port=8080)
    else:
        print("Starting MCP server (stdio) for Claude Desktop...")
        mcp.run()
