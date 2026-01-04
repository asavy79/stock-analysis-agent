"""Mapping of tool names to user-friendly English descriptions."""
TOOL_DESCRIPTIONS = {
    "get_stock_price": "Fetching current stock price...",
    "get_analyst_price_targets": "Retrieving analyst price targets...",
    "get_company_info": "Gathering company information...",
    "get_financial_metrics": "Analyzing financial metrics...",
    "get_dividend_info": "Checking dividend information...",
    "get_historical_performance": "Retrieving historical performance data...",
    "get_analyst_recommendations": "Fetching analyst recommendations...",
    "get_earnings_dates": "Checking earnings dates and estimates...",
    "compare_stocks": "Comparing multiple stocks...",
    "get_institutional_holders": "Retrieving institutional holder data...",
    "get_stock_news": "Gathering recent news and sentiment analysis...",
    "get_industry_insights": "Retrieving industry insights and top companies...",
}


def get_tool_description(tool_name: str) -> str:
    """Get user-friendly description for a tool."""
    return TOOL_DESCRIPTIONS.get(tool_name, f"Executing {tool_name}...")


def get_tool_completion_message(tool_name: str) -> str:
    """Get completion message for a tool."""
    descriptions = {
        "get_stock_price": "Stock price retrieved",
        "get_analyst_price_targets": "Analyst targets retrieved",
        "get_company_info": "Company information gathered",
        "get_financial_metrics": "Financial metrics analyzed",
        "get_dividend_info": "Dividend information retrieved",
        "get_historical_performance": "Historical data retrieved",
        "get_analyst_recommendations": "Analyst recommendations fetched",
        "get_earnings_dates": "Earnings dates retrieved",
        "compare_stocks": "Stock comparison completed",
        "get_institutional_holders": "Institutional data retrieved",
        "get_stock_news": "News and sentiment analysis completed",
        "get_industry_insights": "Industry insights retrieved",
    }
    return descriptions.get(tool_name, f"{tool_name} completed")

