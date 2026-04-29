# Static resource — returns the same content every time
@mcp.resource("schema://portfolio")
def portfolio_schema() -> str:
    """Database schema for the portfolio holdings table."""
    return """
    client_id    VARCHAR(20)    -- unique client identifier
    symbol       VARCHAR(10)    -- security ticker
    shares       DECIMAL(18,4)  -- quantity held
    cost_basis   DECIMAL(18,2)  -- original purchase cost
    market_value DECIMAL(18,2)  -- current value
    as_of_date   DATE           -- valuation date
    """

# Dynamic resource — generates content on demand
@mcp.resource("data://risk-summary/{client_id}")
def risk_summary(client_id: str) -> str:
    """Current risk metrics for a specific client."""
    metrics = compute_risk_metrics(client_id)
    return f"Sharpe: {metrics['sharpe']}, Beta: {metrics['beta']}, VaR: {metrics['var']}"

# Document resource — returns file content
@mcp.resource("docs://compliance-rules")
def compliance_rules() -> str:
    """Compliance rules the agent must follow when making recommendations."""
    return open("docs/compliance.md").read()
