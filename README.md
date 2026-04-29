# Financial Price Server — MCP Project

A FastAPI price server with an MCP wrapper, deployable to Fly.io.

---

## Files

| File | Purpose |
|---|---|
| `priceserver.py` | FastAPI REST server — the core price API |
| `mcp_server.py` | MCP wrapper — exposes priceserver as MCP tools for Claude |
| `requirements.txt` | Python dependencies |
| `Dockerfile` | For Fly.io deployment |
| `claude_desktop_config.json` | Config snippet for Claude Desktop |
| `.gitignore` | Keeps venv and secrets out of git |

---

## Quick Start — Local

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the price server
python priceserver.py
# Running at http://localhost:8000
# Docs at  http://localhost:8000/docs

# 4. Test with curl
curl -X POST "http://localhost:8000/api/get_price" \
  -H "Content-Type: application/json" \
  -d '{"query": "Apple", "detailed": true}'

# 5. (Optional) Start the MCP server alongside it
# Open a second terminal, activate venv, then:
python mcp_server.py
```

---

## Connect to Claude Desktop

1. Open (or create) this file:
   `~/Library/Application Support/Claude/claude_desktop_config.json`

2. Paste the contents of `claude_desktop_config.json` — but replace the path:
   ```json
   {
     "mcpServers": {
       "financial-price-server": {
         "command": "python",
         "args": ["/Users/nicholasadmin/MCP Development/mcp_server.py"]
       }
     }
   }
   ```

3. Make sure `priceserver.py` is running on port 8000 in a separate terminal.

4. Restart Claude Desktop. The 🔨 hammer icon will appear — your tools are live.

5. Ask Claude: *"What is Apple's current price?"* — it calls your server.

---

## Expose Locally with ngrok

```bash
# One-time: add your authtoken (get it from dashboard.ngrok.com)
ngrok config add-authtoken YOUR_TOKEN_HERE

# Start your server first
python priceserver.py

# Then in a second terminal, open the tunnel
ngrok http 8000
# Copy the https://xxxx.ngrok-free.app URL — that is your public endpoint
```

---

## Deploy to Fly.io

```bash
# Install flyctl
brew install flyctl

# Sign up / log in
fly auth signup     # new account
fly auth login      # existing account

# From your project folder — one-time setup
fly launch
# App name: price-server-nicholas (or your choice)
# Region:   pick closest to you
# No PostgreSQL, no Redis

# Deploy
fly deploy

# Your server is live at https://your-app-name.fly.dev
# Test it:
curl -X POST "https://your-app-name.fly.dev/api/get_price" \
  -H "Content-Type: application/json" \
  -d '{"query": "Google", "detailed": true}'

# Useful commands
fly status       # check it is running
fly logs         # live log stream
fly deploy       # redeploy after changes
fly open         # open in browser
```

---

## Add a New Ticker

In `priceserver.py`, add to both `MARKET_DATA` and `COMPANY_TO_TICKER`:

```python
MARKET_DATA["TSLA"] = {
    "company": "Tesla Inc.", "price": 177.90, "currency": "USD",
    "change": -3.20, "change_percent": -1.77,
    "open": 181.10, "high": 182.00, "low": 176.50,
    "volume": 98000000, "market_cap": "566B",
    "pe_ratio": 50.1, "dividend_yield": 0.00,
    "52_week_high": 299.29, "52_week_low": 138.80
}

COMPANY_TO_TICKER["TESLA"] = "TSLA"
COMPANY_TO_TICKER["ELON"] = "TSLA"   # informal aliases work too
```

---

## Switch to Live Prices

Replace the mock data lookup in `priceserver.py` with yfinance:

```bash
pip install yfinance
```

```python
import yfinance as yf

def get_live_data(ticker: str) -> dict:
    t = yf.Ticker(ticker)
    info = t.info
    return {
        "company": info.get("longName"),
        "price": info.get("currentPrice"),
        "currency": info.get("currency"),
        # ... map remaining fields
    }
```

---

## LinkedIn Post Template

```
I just deployed my first MCP-compatible financial data server.

It takes a natural language query — "Apple", "Microsft" (yes, a typo) — 
resolves it to a ticker using fuzzy matching, and returns a full quote: 
price, day range, P/E, market cap, 52-week range.

Built with FastAPI + Pydantic. Deployed on Fly.io.

Next: wrapping it in an MCP server so any AI agent can call it
without any custom integration code.

Live: https://your-app.fly.dev/docs
GitHub: https://github.com/nrbessmer/your-repo

#MCP #AIAgents #FastAPI #Python #FinancialData
```
