@mcp.tool()
def search_clients(
    query: str,               # required — no default
    limit: int = 10,          # optional — has default
    include_inactive: bool = False
) -> dict:
    """Search for clients by name, ID, or advisor.

    Use when the user mentions a client name without knowing the ID,
    or asks to find clients matching some criteria.

    Do NOT use when you already have the client_id — use
    get_client_portfolio directly instead.

    Returns a list of matching clients with basic info."""
    results = db.search_clients(query, limit=limit,
                                include_inactive=include_inactive)
    return {"count": len(results), "results": results}


# What the MCP client sees (auto-derived from above):
# {
#   "name": "search_clients",
#   "description": "Search for clients by name, ID, or advisor...",
#   "inputSchema": {
#     "type": "object",
#     "properties": {
#       "query": {"type": "string"},
#       "limit": {"type": "integer", "default": 10},
#       "include_inactive": {"type": "boolean", "default": false}
#     },
#     "required": ["query"]
#   }
# }
