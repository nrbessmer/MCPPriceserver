from mcp.types import GetPromptResult, PromptMessage, TextContent

@mcp.prompt()
def quarterly_review(client_id: str, quarter: str = "Q1 2026") -> GetPromptResult:
    """Standard template for quarterly client portfolio reviews."""
    return GetPromptResult(
        description="Quarterly portfolio review template",
        messages=[PromptMessage(
            role="user",
            content=TextContent(type="text", text=f"""
You are reviewing the portfolio for client {client_id} for {quarter}.

Please:
1. Retrieve current holdings and performance vs. benchmark
2. Identify the top 3 contributors and detractors
3. Note any positions exceeding 20% concentration
4. Flag any compliance issues
5. Write a 2-paragraph summary appropriate for the client

Be precise. Cite the data source for every figure.
"""))]
    )
