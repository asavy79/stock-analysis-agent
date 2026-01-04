from langchain.tools import tool
import yfinance as yf
from datetime import datetime, timedelta, timezone
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

stock_cache = {}
sentiment_analyzer = SentimentIntensityAnalyzer()


def get_ticker(ticker: str):
    """
    Gets a cached yf.Ticker object or creates a new one if not in cache.
    This avoids redundant object creation when multiple tools are called for the same ticker.
    """
    ticker_upper = ticker.upper()
    if ticker_upper not in stock_cache:
        stock_cache[ticker_upper] = yf.Ticker(ticker_upper)
    return stock_cache[ticker_upper]


@tool
def get_stock_price(ticker: str) -> str:
    """
    Gets the current stock price for a ticker.
    Returns current price with change information.
    """
    logger.info(f"Tool called: get_stock_price(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        data = stock.history(period="2d")
        current = data["Close"].iloc[-1]
        previous = data["Close"].iloc[-2]
        change = current - previous
        change_pct = (change / previous) * 100
        return f"Price: ${current:.2f}, Change: ${change:.2f} ({change_pct:.2f}%)"
    except Exception as e:
        return f"Error retrieving price for {ticker}: {str(e)}"


@tool
def get_analyst_price_targets(ticker: str) -> str:
    """
    Retrieves analyst price targets including current, high, low, mean, and median predictions.
    """
    logger.info(f"Tool called: get_analyst_price_targets(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        targets = stock.analyst_price_targets
        if targets:
            return ", ".join([f"{key}: ${val:.2f}" if isinstance(val, (int, float)) else f"{key}: {val}"
                              for key, val in targets.items()])
        return f"No analyst price targets available for {ticker}"
    except Exception as e:
        return f"Error getting analyst targets: {str(e)}"


@tool
def get_company_info(ticker: str) -> str:
    """
    Gets key company information including sector, industry, market cap, and business summary.
    """
    logger.info(f"Tool called: get_company_info(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        info = stock.info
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
def get_financial_metrics(ticker: str) -> str:
    """
    Gets key financial metrics: P/E ratio, EPS, revenue, profit margins, ROE, debt-to-equity.
    """
    logger.info(f"Tool called: get_financial_metrics(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        info = stock.info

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
def get_dividend_info(ticker: str) -> str:
    """
    Gets dividend information including yield, payout ratio, and dividend history.
    """
    logger.info(f"Tool called: get_dividend_info(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        info = stock.info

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
def get_historical_performance(ticker: str, period: str = "1y") -> str:
    """
    Gets historical price performance over specified period.
    Period options: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
    """
    logger.info(f"Tool called: get_historical_performance(ticker='{ticker}', period='{period}')")
    try:
        stock = get_ticker(ticker)
        data = stock.history(period=period)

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
def get_analyst_recommendations(ticker: str) -> str:
    """
    Gets analyst recommendations (buy, hold, sell ratings).
    """
    logger.info(f"Tool called: get_analyst_recommendations(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        recs = stock.recommendations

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
def get_earnings_dates(ticker: str) -> str:
    """
    Gets upcoming and recent earnings dates.
    """
    logger.info(f"Tool called: get_earnings_dates(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        calendar = stock.calendar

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
def compare_stocks(tickers: str) -> str:
    """
    Compares multiple stocks on key metrics. 
    Input: comma-separated ticker symbols (e.g., "AAPL,MSFT,GOOGL")
    """
    logger.info(f"Tool called: compare_stocks(tickers='{tickers}')")
    try:
        ticker_list = [t.strip().upper() for t in tickers.split(',')]

        comparison = []
        for ticker in ticker_list:
            stock = get_ticker(ticker)
            info = stock.info

            comparison.append({
                'Ticker': ticker,
                'Price': stock.history(period="1d")["Close"].iloc[-1],
                'Market Cap': info.get('marketCap', 0),
                'P/E': info.get('trailingPE'),
                'Div Yield': info.get('dividendYield'),
                'ROE': info.get('returnOnEquity')
            })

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
def get_institutional_holders(ticker: str) -> str:
    """
    Gets top institutional holders and their holdings.
    """
    logger.info(f"Tool called: get_institutional_holders(ticker='{ticker}')")
    try:
        stock = get_ticker(ticker)
        holders = stock.institutional_holders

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
def get_stock_news(ticker: str, days: int = 7) -> str:
    """
    Gets recent news articles for a stock ticker with sentiment analysis.
    Returns top 5-7 most recent articles with headlines, dates, sources, and sentiment scores.
    
    Args:
        ticker: Stock ticker symbol (e.g., "AAPL")
        days: Number of days to look back for news (default: 7)
    """
    logger.info(f"Tool called: get_stock_news(ticker='{ticker}', days={days})")
    try:
        stock = get_ticker(ticker)
        news = stock.news
        
        if not news:
            return f"No recent news articles found for {ticker}"
        
        # Filter news by date and extract content
        # Use UTC for timezone-aware comparison
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        filtered_news = []
        
        for article in news:
            # yfinance news structure: {'id': ..., 'content': {...}}
            content = article.get('content', {})
            if not content:
                continue
            
            # Parse publication date from ISO format (e.g., '2026-01-03T09:47:00Z')
            pub_date_str = content.get('pubDate') or content.get('displayTime')
            article_date = None
            
            if pub_date_str:
                try:
                    # Parse ISO format date string - handle timezone-aware dates
                    if pub_date_str.endswith('Z'):
                        # Replace Z with UTC timezone
                        pub_date_str = pub_date_str[:-1] + '+00:00'
                    article_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00'))
                    
                    # If date is timezone-naive, make it UTC-aware
                    if article_date.tzinfo is None:
                        article_date = article_date.replace(tzinfo=timezone.utc)
                except (ValueError, AttributeError):
                    try:
                        # Try parsing without timezone, then add UTC
                        article_date = datetime.strptime(pub_date_str.split('T')[0], '%Y-%m-%d')
                        article_date = article_date.replace(tzinfo=timezone.utc)
                    except:
                        pass
            
            # Filter by date if we have a date
            if article_date:
                if article_date >= cutoff_date:
                    filtered_news.append((article_date, content))
            else:
                # If no date, include it (assume recent) - use UTC
                filtered_news.append((datetime.now(timezone.utc), content))
        
        # If no filtered news, use all news (might be older than requested)
        if not filtered_news:
            for article in news:
                content = article.get('content', {})
                if content:
                    filtered_news.append((datetime.now(timezone.utc), content))
        
        # Sort by publish time (most recent first) and take top 5-7
        filtered_news.sort(key=lambda x: x[0], reverse=True)
        top_news = filtered_news[:7]
        
        if not top_news:
            return f"No news articles found for {ticker} in the last {days} days"
        
        result = [f"Recent News for {ticker.upper()} (Top {len(top_news)} articles):"]
        
        for i, (article_date, content) in enumerate(top_news, 1):
            title = content.get('title', 'No title')
            summary = content.get('summary', '')
            
            # Get publisher from provider dict
            provider = content.get('provider', {})
            publisher = provider.get('displayName', 'Unknown source') if isinstance(provider, dict) else 'Unknown source'
            
            # Get URL from canonicalUrl or clickThroughUrl
            canonical_url = content.get('canonicalUrl', {})
            click_through_url = content.get('clickThroughUrl', {})
            link = ''
            if isinstance(canonical_url, dict):
                link = canonical_url.get('url', '')
            if not link and isinstance(click_through_url, dict):
                link = click_through_url.get('url', '')
            
            # Format date
            date_str = article_date.strftime('%Y-%m-%d %H:%M') if article_date else "Date unknown"
            
            # Analyze sentiment on title and summary combined
            text_for_sentiment = title
            if summary:
                text_for_sentiment = f"{title}. {summary}"
            
            sentiment_scores = sentiment_analyzer.polarity_scores(text_for_sentiment)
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
                # Truncate summary if too long
                summary_short = summary[:150] + "..." if len(summary) > 150 else summary
                result.append(f"   Summary: {summary_short}")
            result.append(f"   Sentiment: {sentiment_label} (Score: {compound_score:.2f})")
            if link:
                result.append(f"   Link: {link}")
        
        # Add overall sentiment summary
        all_scores = []
        for _, content in top_news:
            title = content.get('title', '')
            summary = content.get('summary', '')
            text = f"{title}. {summary}" if summary else title
            score = sentiment_analyzer.polarity_scores(text)['compound']
            all_scores.append(score)
        
        avg_sentiment = sum(all_scores) / len(all_scores) if all_scores else 0
        
        if avg_sentiment >= 0.05:
            overall = "Generally Positive"
        elif avg_sentiment <= -0.05:
            overall = "Generally Negative"
        else:
            overall = "Neutral"
        
        result.append(f"\nOverall News Sentiment: {overall} (Average: {avg_sentiment:.2f})")
        
        return "\n".join(result)
    except Exception as e:
        return f"Error retrieving news for {ticker}: {str(e)}"
