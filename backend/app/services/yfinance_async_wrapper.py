import yfinance as yf
import asyncio


class YFinanceAsync:
    """
    This class is a wrapper for the yfinance library. It provides an asynchronous interface for the yfinance Ticker methods.
    """
    def __init__(self, ticker):
        self.stock = yf.Ticker(ticker)
    

    async def get_stock_history(self, period: str = "1y"):

        data = await asyncio.to_thread(self.stock.history, period=period)
        return data
    
    async def get_stock_info(self):
        info = await asyncio.to_thread(lambda: self.stock.info)
        return info
    
    async def get_stock_analyst_price_targets(self):
        targets = await asyncio.to_thread(lambda: self.stock.analyst_price_targets)
        return targets
    
    async def get_stock_news(self):
        news = await asyncio.to_thread(lambda: self.stock.news)
        return news
    
    async def get_stock_analyst_recommendations(self):
        recommendations = await asyncio.to_thread(lambda: self.stock.recommendations)
        return recommendations
    
    async def get_stock_earnings_dates(self):
        calendar = await asyncio.to_thread(lambda: self.stock.calendar)
        return calendar
    
    async def get_stock_dividends(self):
        dividends = await asyncio.to_thread(lambda: self.stock.dividends)
        return dividends
    
    async def get_stock_splits(self):
        splits = await asyncio.to_thread(lambda: self.stock.splits)
        return splits
    
    async def get_stock_holders(self):
        holders = await asyncio.to_thread(lambda: self.stock._holders)
        return holders
    
    async def get_stock_institutional_holders(self):
        institutional_holders = await asyncio.to_thread(lambda: self.stock.institutional_holders)
        return institutional_holders
    
    async def get_stock_major_holders(self):
        major_holders = await asyncio.to_thread(lambda: self.stock.major_holders)
        return major_holders
    
    async def get_stock_insider_holders(self):
        insider_holders = await asyncio.to_thread(lambda: self.stock.insider_holders)
        return insider_holders
    
    async def get_stock_insider_transactions(self):
        insider_transactions = await asyncio.to_thread(lambda: self.stock.insider_transactions)
        return insider_transactions
    
    async def get_stock_insider_trading(self):
        insider_trading = await asyncio.to_thread(lambda: self.stock.insider_purchases)
        return insider_trading
    
    async def get_stock_options(self):
        options = await asyncio.to_thread(lambda: self.stock.options)
        return options
    
    async def get_stock_option_chain(self, date: str = None):
        if date:
            option_chain = await asyncio.to_thread(self.stock.option_chain, date)
        else:
            options = await self.get_stock_options()
            if options and len(options) > 0:
                option_chain = await asyncio.to_thread(self.stock.option_chain, options[0])
            else:
                return None
        return option_chain



if __name__ == "__main__":
    async def main():
        yf = YFinanceAsync("AAPL")

        results = await asyncio.gather(
            yf.get_stock_history(),
            yf.get_stock_info(),
            yf.get_stock_news(),
            yf.get_stock_analyst_recommendations(),
            yf.get_stock_earnings_dates(),
            yf.get_stock_dividends(),
            yf.get_stock_splits(),
            yf.get_stock_holders(),
            yf.get_stock_institutional_holders(),
            yf.get_stock_major_holders(),
        )

        for result in results:
            print(result)
    
    # Run the async main function
    asyncio.run(main())