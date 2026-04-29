FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source files
COPY priceserver.py .
COPY mcp_server.py .

# Fly.io uses port 8080 by default
EXPOSE 8080

# Start priceserver on 8080 for Fly.io
# To run the MCP server instead, change the CMD below
CMD ["uvicorn", "priceserver:app", "--host", "0.0.0.0", "--port", "8080"]
