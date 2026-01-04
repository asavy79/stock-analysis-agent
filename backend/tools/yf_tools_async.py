from langchain.tools import tool
from datetime import datetime, timedelta, timezone
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import logging
import asyncio
import yfinance as yf
from app.services.yfinance_async_wrapper import YFinanceAsync

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Cache for YFinanceAsync instances
async_stock_cache = {}
sentiment_analyzer = SentimentIntensityAnalyzer()

# Valid industries list for industry insights
VALID_INDUSTRIES = [
    "agricultural-inputs", "aluminum", "building-materials", "chemicals",
    "coking-coal", "copper", "gold", "lumber-wood-production",
    "other-industrial-metals-mining", "other-precious-metals-mining",
    "paper-paper-products", "silver", "specialty-chemicals", "steel",
    "advertising-agencies", "broadcasting", "electronic-gaming-multimedia",
    "entertainment", "internet-content-information", "publishing",
    "telecom-services", "apparel-manufacturing", "apparel-retail",
    "auto-manufacturers", "auto-parts", "auto-truck-dealerships",
    "department-stores", "footwear-accessories", "furnishings-fixtures-appliances",
    "gambling", "home-improvement-retail", "internet-retail", "leisure",
    "lodging", "luxury-goods", "packaging-containers", "personal-services",
    "recreational-vehicles", "residential-construction", "resorts-casinos",
    "restaurants", "specialty-retail", "textile-manufacturing", "travel-services",
    "beverages—brewers", "beverages—non-alcoholic", "beverages—wineries-distilleries",
    "confectioners", "discount-stores", "education-training-services",
    "farm-products", "food-distribution", "grocery-stores",
    "household-personal-products", "packaged-foods", "tobacco",
    "oil-gas-drilling", "oil-gas-e&p", "oil-gas-equipment-services",
    "oil-gas-integrated", "oil-gas-midstream", "oil-gas-refining-marketing",
    "thermal-coal", "uranium", "asset-management", "banks—diversified",
    "banks—regional", "capital-markets", "credit-services",
    "financial-conglomerates", "financial-data-stock-exchanges",
    "insurance-brokers", "insurance—diversified", "insurance—life",
    "insurance—property-casualty", "insurance—reinsurance", "insurance—specialty",
    "mortgage-finance", "shell-companies", "biotechnology", "diagnostics-research",
    "drug-manufacturers—general", "drug-manufacturers—specialty-generic",
    "health-information-services", "healthcare-plans", "medical-care-facilities",
    "medical-devices", "medical-distribution", "medical-instruments-supplies",
    "pharmaceutical-retailers", "aerospace-defense", "airlines",
    "airports-air-services", "building-products-equipment",
    "business-equipment-supplies", "conglomerates", "consulting-services",
    "electrical-equipment-parts", "engineering-construction",
    "farm-heavy-construction-machinery", "industrial-distribution",
    "infrastructure-operations", "integrated-freight-logistics",
    "marine-shipping", "metal-fabrication", "pollution-treatment-controls",
    "railroads", "rental-leasing-services", "security-protection-services",
    "specialty-business-services", "specialty-industrial-machinery",
    "staffing-employment-services", "tools-accessories", "trucking",
    "waste-management", "real-estate-services", "real-estate—development",
    "real-estate—diversified", "reit—diversified", "reit—healthcare-facilities",
    "reit—hotel-motel", "reit—industrial", "reit—mortgage", "reit—office",
    "reit—residential", "reit—retail", "reit—specialty", "communication-equipment",
    "computer-hardware", "consumer-electronics", "electronic-components",
    "electronics-computer-distribution", "information-technology-services",
    "scientific-technical-instruments", "semiconductor-equipment-materials",
    "semiconductors", "software—application", "software—infrastructure",
    "solar", "utilities—diversified", "utilities—independent-power-producers",
    "utilities—regulated-electric", "utilities—regulated-gas",
    "utilities—regulated-water", "utilities—renewable"
]


def get_async_ticker(ticker: str) -> YFinanceAsync:
    """
    Gets a cached YFinanceAsync instance or creates a new one if not in cache.
    This avoids redundant object creation when multiple tools are called for the same ticker.
    """
    ticker_upper = ticker.upper()
    if ticker_upper not in async_stock_cache:
        async_stock_cache[ticker_upper] = YFinanceAsync(ticker_upper)
    return async_stock_cache[ticker_upper]


@tool
async def get_stock_price(ticker: str) -> str:
    """
    Gets the current stock price for a ticker.
    Returns current price with change information.
    """
    logger.info(f"Tool called: get_stock_price(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        data = await yf_async.get_stock_history(period="2d")
        current = data["Close"].iloc[-1]
        previous = data["Close"].iloc[-2]
        change = current - previous
        change_pct = (change / previous) * 100
        return f"Price: ${current:.2f}, Change: ${change:.2f} ({change_pct:.2f}%)"
    except Exception as e:
        return f"Error retrieving price for {ticker}: {str(e)}"


@tool
async def get_analyst_price_targets(ticker: str) -> str:
    """
    Retrieves analyst price targets including current, high, low, mean, and median predictions.
    """
    logger.info(f"Tool called: get_analyst_price_targets(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        targets = await yf_async.get_stock_analyst_price_targets()
        if targets:
            return ", ".join([f"{key}: ${val:.2f}" if isinstance(val, (int, float)) else f"{key}: {val}"
                              for key, val in targets.items()])
        return f"No analyst price targets available for {ticker}"
    except Exception as e:
        return f"Error getting analyst targets: {str(e)}"


@tool
async def get_company_info(ticker: str) -> str:
    """
    Gets key company information including sector, industry, market cap, and business summary.
    """
    logger.info(f"Tool called: get_company_info(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        info = await yf_async.get_stock_info()
        result = []

        fields = ['longName', 'sector', 'industry', 'marketCap', 'country',
                  'fullTimeEmployees', 'website', 'longBusinessSummary']

        for field in fields:
            if field in info:
                value = info[field]
                if field == 'marketCap':
                    value = f"${value:,.0f}"
                elif field == 'longBusinessSummary':
                    value = value[:300] + "..." if len(value) > 300 else value
                result.append(f"{field}: {value}")

        return "\n".join(result)
    except Exception as e:
        return f"Error retrieving company info: {str(e)}"


@tool
async def get_financial_metrics(ticker: str) -> str:
    """
    Gets key financial metrics: P/E ratio, EPS, revenue, profit margins, ROE, debt-to-equity.
    """
    logger.info(f"Tool called: get_financial_metrics(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        info = await yf_async.get_stock_info()

        metrics = {
            'P/E Ratio': info.get('trailingPE'),
            'Forward P/E': info.get('forwardPE'),
            'EPS (TTM)': info.get('trailingEps'),
            'Revenue (TTM)': info.get('totalRevenue'),
            'Profit Margin': info.get('profitMargins'),
            'Operating Margin': info.get('operatingMargins'),
            'ROE': info.get('returnOnEquity'),
            'Debt to Equity': info.get('debtToEquity'),
            'Current Ratio': info.get('currentRatio'),
            'Beta': info.get('beta')
        }

        result = []
        for key, val in metrics.items():
            if val is not None:
                if key in ['Profit Margin', 'Operating Margin', 'ROE']:
                    result.append(f"{key}: {val*100:.2f}%")
                elif key == 'Revenue (TTM)':
                    result.append(f"{key}: ${val:,.0f}")
                else:
                    result.append(f"{key}: {val:.2f}")

        return "\n".join(result) if result else "No financial metrics available"
    except Exception as e:
        return f"Error retrieving financial metrics: {str(e)}"


@tool
async def get_dividend_info(ticker: str) -> str:
    """
    Gets dividend information including yield, payout ratio, and dividend history.
    """
    logger.info(f"Tool called: get_dividend_info(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        info = await yf_async.get_stock_info()

        div_yield = info.get('dividendYield')
        div_rate = info.get('dividendRate')
        payout_ratio = info.get('payoutRatio')
        ex_div_date = info.get('exDividendDate')

        result = []
        if div_yield:
            result.append(f"Dividend Yield: {div_yield*100:.2f}%")
        if div_rate:
            result.append(f"Annual Dividend: ${div_rate:.2f}")
        if payout_ratio:
            result.append(f"Payout Ratio: {payout_ratio*100:.2f}%")
        if ex_div_date:
            date = datetime.fromtimestamp(ex_div_date).strftime('%Y-%m-%d')
            result.append(f"Ex-Dividend Date: {date}")

        return "\n".join(result) if result else f"{ticker} does not pay dividends"
    except Exception as e:
        return f"Error retrieving dividend info: {str(e)}"


@tool
async def get_historical_performance(ticker: str, period: str = "1y") -> str:
    """
    Gets historical price performance over specified period.
    Period options: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
    """
    logger.info(
        f"Tool called: get_historical_performance(ticker='{ticker}', period='{period}')")
    try:
        yf_async = get_async_ticker(ticker)
        data = await yf_async.get_stock_history(period=period)

        if data.empty:
            return f"No historical data available for {ticker}"

        start_price = data["Close"].iloc[0]
        end_price = data["Close"].iloc[-1]
        change = end_price - start_price
        change_pct = (change / start_price) * 100

        high = data["High"].max()
        low = data["Low"].min()
        avg_volume = data["Volume"].mean()

        return (f"Period: {period}\n"
                f"Start: ${start_price:.2f}\n"
                f"End: ${end_price:.2f}\n"
                f"Change: ${change:.2f} ({change_pct:.2f}%)\n"
                f"High: ${high:.2f}\n"
                f"Low: ${low:.2f}\n"
                f"Avg Volume: {avg_volume:,.0f}")
    except Exception as e:
        return f"Error retrieving historical performance: {str(e)}"


@tool
async def get_analyst_recommendations(ticker: str) -> str:
    """
    Gets analyst recommendations (buy, hold, sell ratings).
    """
    logger.info(f"Tool called: get_analyst_recommendations(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        recs = await yf_async.get_stock_analyst_recommendations()

        if recs is None or recs.empty:
            return f"No analyst recommendations available for {ticker}"

        latest = recs.tail(5)
        result = []
        for idx, row in latest.iterrows():
            date = idx.strftime('%Y-%m-%d') if hasattr(idx,
                                                       'strftime') else str(idx)
            firm = row.get('Firm', 'Unknown')
            rating = row.get('To Grade', row.get('Action', 'N/A'))
            result.append(f"{date} - {firm}: {rating}")

        return "\n".join(result)
    except Exception as e:
        return f"Error retrieving recommendations: {str(e)}"


@tool
async def get_earnings_dates(ticker: str) -> str:
    """
    Gets upcoming and recent earnings dates.
    """
    logger.info(f"Tool called: get_earnings_dates(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        calendar = await yf_async.get_stock_earnings_dates()

        if calendar is None or calendar.empty:
            return f"No earnings calendar available for {ticker}"

        result = []
        if 'Earnings Date' in calendar:
            dates = calendar['Earnings Date']
            if isinstance(dates, (list, pd.Series)):
                for date in dates:
                    if pd.notna(date):
                        result.append(f"Earnings Date: {date}")

        for key in ['Earnings Average', 'Earnings Low', 'Earnings High', 'Revenue Average']:
            if key in calendar:
                val = calendar[key]
                if pd.notna(val):
                    result.append(f"{key}: {val}")

        return "\n".join(result) if result else "No earnings data available"
    except Exception as e:
        return f"Error retrieving earnings dates: {str(e)}"


@tool
async def compare_stocks(tickers: str) -> str:
    """
    Compares multiple stocks on key metrics. 
    Input: comma-separated ticker symbols (e.g., "AAPL,MSFT,GOOGL")
    """
    logger.info(f"Tool called: compare_stocks(tickers='{tickers}')")
    try:
        ticker_list = [t.strip().upper() for t in tickers.split(',')]

        # Create async tasks for concurrent execution
        async def get_stock_data(ticker: str):
            yf_async = get_async_ticker(ticker)
            # Fetch data concurrently
            info_task = yf_async.get_stock_info()
            history_task = yf_async.get_stock_history(period="1d")
            info, history = await asyncio.gather(info_task, history_task)

            return {
                'Ticker': ticker,
                'Price': history["Close"].iloc[-1] if not history.empty else 0,
                'Market Cap': info.get('marketCap', 0),
                'P/E': info.get('trailingPE'),
                'Div Yield': info.get('dividendYield'),
                'ROE': info.get('returnOnEquity')
            }

        # Execute all stock data fetches concurrently
        comparison = await asyncio.gather(*[get_stock_data(ticker) for ticker in ticker_list])

        result = []
        for comp in comparison:
            result.append(f"\n{comp['Ticker']}:")
            result.append(f"  Price: ${comp['Price']:.2f}")
            result.append(f"  Market Cap: ${comp['Market Cap']:,.0f}")
            if comp['P/E']:
                result.append(f"  P/E Ratio: {comp['P/E']:.2f}")
            if comp['Div Yield']:
                result.append(f"  Div Yield: {comp['Div Yield']*100:.2f}%")
            if comp['ROE']:
                result.append(f"  ROE: {comp['ROE']*100:.2f}%")

        return "\n".join(result)
    except Exception as e:
        return f"Error comparing stocks: {str(e)}"


@tool
async def get_institutional_holders(ticker: str) -> str:
    """
    Gets top institutional holders and their holdings.
    """
    logger.info(f"Tool called: get_institutional_holders(ticker='{ticker}')")
    try:
        yf_async = get_async_ticker(ticker)
        holders = await yf_async.get_stock_institutional_holders()

        if holders is None or holders.empty:
            return f"No institutional holder data available for {ticker}"

        result = ["Top Institutional Holders:"]
        for idx, row in holders.head(10).iterrows():
            holder = row.get('Holder', 'Unknown')
            shares = row.get('Shares', 0)
            value = row.get('Value', 0)
            pct = row.get('% Out', 0)
            result.append(f"{holder}: {shares:,.0f} shares ({pct:.2%})")

        return "\n".join(result)
    except Exception as e:
        return f"Error retrieving institutional holders: {str(e)}"


@tool
async def get_stock_news(ticker: str, days: int = 7) -> str:
    """
    Gets recent news articles for a stock ticker with sentiment analysis.
    Returns top 5-7 most recent articles with headlines, dates, sources, and sentiment scores.

    Args:
        ticker: Stock ticker symbol (e.g., "AAPL")
        days: Number of days to look back for news (default: 7)
    """
    logger.info(f"Tool called: get_stock_news(ticker='{ticker}', days={days})")
    try:
        yf_async = get_async_ticker(ticker)
        news = await yf_async.get_stock_news()

        if not news:
            return f"No recent news articles found for {ticker}"

        # Filter news by date and extract content
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        filtered_news = []

        for article in news:
            content = article.get('content', {})
            if not content:
                continue

            # Parse publication date
            pub_date_str = content.get('pubDate') or content.get('displayTime')
            article_date = None

            if pub_date_str:
                try:
                    if pub_date_str.endswith('Z'):
                        pub_date_str = pub_date_str[:-1] + '+00:00'
                    article_date = datetime.fromisoformat(
                        pub_date_str.replace('Z', '+00:00'))

                    if article_date.tzinfo is None:
                        article_date = article_date.replace(
                            tzinfo=timezone.utc)
                except (ValueError, AttributeError):
                    try:
                        article_date = datetime.strptime(
                            pub_date_str.split('T')[0], '%Y-%m-%d')
                        article_date = article_date.replace(
                            tzinfo=timezone.utc)
                    except:
                        pass

            # Filter by date if we have a date
            if article_date:
                if article_date >= cutoff_date:
                    filtered_news.append((article_date, content))
            else:
                filtered_news.append((datetime.now(timezone.utc), content))

        # If no filtered news, use all news
        if not filtered_news:
            for article in news:
                content = article.get('content', {})
                if content:
                    filtered_news.append((datetime.now(timezone.utc), content))

        # Sort by publish time and take top 5-7
        filtered_news.sort(key=lambda x: x[0], reverse=True)
        top_news = filtered_news[:7]

        if not top_news:
            return f"No news articles found for {ticker} in the last {days} days"

        result = [
            f"Recent News for {ticker.upper()} (Top {len(top_news)} articles):"]

        # Process sentiment analysis in thread pool (non-blocking)
        async def analyze_sentiment(text: str):
            return await asyncio.to_thread(sentiment_analyzer.polarity_scores, text)

        for i, (article_date, content) in enumerate(top_news, 1):
            title = content.get('title', 'No title')
            summary = content.get('summary', '')

            # Get publisher
            provider = content.get('provider', {})
            publisher = provider.get('displayName', 'Unknown source') if isinstance(
                provider, dict) else 'Unknown source'

            # Get URL
            canonical_url = content.get('canonicalUrl', {})
            click_through_url = content.get('clickThroughUrl', {})
            link = ''
            if isinstance(canonical_url, dict):
                link = canonical_url.get('url', '')
            if not link and isinstance(click_through_url, dict):
                link = click_through_url.get('url', '')

            # Format date
            date_str = article_date.strftime(
                '%Y-%m-%d %H:%M') if article_date else "Date unknown"

            # Analyze sentiment (async)
            text_for_sentiment = title
            if summary:
                text_for_sentiment = f"{title}. {summary}"

            sentiment_scores = await analyze_sentiment(text_for_sentiment)
            compound_score = sentiment_scores['compound']

            # Determine sentiment label
            if compound_score >= 0.05:
                sentiment_label = "Positive"
            elif compound_score <= -0.05:
                sentiment_label = "Negative"
            else:
                sentiment_label = "Neutral"

            # Format article info
            result.append(f"\n{i}. {title}")
            result.append(f"   Source: {publisher} | Date: {date_str}")
            if summary:
                summary_short = summary[:150] + \
                    "..." if len(summary) > 150 else summary
                result.append(f"   Summary: {summary_short}")
            result.append(
                f"   Sentiment: {sentiment_label} (Score: {compound_score:.2f})")
            if link:
                result.append(f"   Link: {link}")

        # Calculate overall sentiment
        all_scores = []
        for _, content in top_news:
            title = content.get('title', '')
            summary = content.get('summary', '')
            text = f"{title}. {summary}" if summary else title
            scores = await analyze_sentiment(text)
            all_scores.append(scores['compound'])

        avg_sentiment = sum(all_scores) / len(all_scores) if all_scores else 0

        if avg_sentiment >= 0.05:
            overall = "Generally Positive"
        elif avg_sentiment <= -0.05:
            overall = "Generally Negative"
        else:
            overall = "Neutral"

        result.append(
            f"\nOverall News Sentiment: {overall} (Average: {avg_sentiment:.2f})")

        return "\n".join(result)
    except Exception as e:
        return f"Error retrieving news for {ticker}: {str(e)}"


@tool
async def get_industry_insights(industry: str) -> str:
    """
    Retrieves the top companies for a specific industry with their ratings and scores.

    Args:
        industry: Industry name (must be a valid industry identifier)

    Valid industries include (examples):
    - "agricultural-inputs", "aluminum", "building-materials", "chemicals"
    - "auto-manufacturers", "auto-parts", "banks—diversified", "banks—regional"
    - "biotechnology", "computer-hardware", "semiconductors", "software—application", "software—infrastructure"
    - "oil-gas-drilling", "pharmaceutical-retailers", "real-estate-services", "real-estate-development"
    - "restaurants", "specialty-retail", "telecom-services", "utilities—regulated-electric", "utilities—renewable"

    For a complete list of valid industries, there are over 150 industry categories available.
    Common patterns: use hyphens to separate words, use "—" (em dash) for categories like "banks—diversified".
    """
    logger.info(f"Tool called: get_industry_insights(industry='{industry}')")

    if industry not in VALID_INDUSTRIES:
        return f"Invalid industry: '{industry}'. Please use a valid industry identifier from the supported list."

    try:
        # Create Industry object and get top companies in thread pool
        def get_industry_companies(ind):
            industry_obj = yf.Industry(ind)
            return industry_obj.top_companies

        top_companies_df = await asyncio.to_thread(get_industry_companies, industry)

        if top_companies_df is None or top_companies_df.empty:
            return f"No company data available for industry: {industry}"

        result = [
            f"Top Companies in {industry.replace('-', ' ').replace('—', ' - ').title()}:", ""]

        for idx, row in top_companies_df.itertuples(index=False):
            company_name = row.name if hasattr(row, 'name') else str(row[0])
            rating = row.rating if hasattr(
                row, 'rating') else row[1] if len(row) > 1 else "N/A"
            score = row._2 if hasattr(
                row, '_2') else row[2] if len(row) > 2 else "N/A"

            result.append(f"{company_name}: Rating {rating}, Score {score}")

        return "\n".join(result)
    except Exception as e:
        logger.error(f"Error retrieving industry insights: {str(e)}")
        return f"Error retrieving industry insights for '{industry}': {str(e)}"
