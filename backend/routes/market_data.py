"""
Market data endpoints for historical data and quotes.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from models.breeze_models import (
    HistoricalDataRequest, HistoricalDataResponse, OHLCVData,
    QuoteRequest, QuoteResponse,
    OptionChainRequest, OptionChainResponse,
    IntervalType, ExchangeCode, ProductType,
    StockInfo,
)
from services.breeze_client import get_breeze_client, BreezeClient

router = APIRouter()


# ============ SCHEMAS ============

class HistoricalDataQuery(BaseModel):
    """Query parameters for historical data."""
    stock_code: str
    exchange_code: str = "NSE"
    product_type: str = "cash"
    interval: str = "1minute"
    from_date: datetime
    to_date: datetime
    expiry_date: Optional[datetime] = None
    strike_price: Optional[str] = None
    right: Optional[str] = None





# ============ POPULAR STOCKS ============

POPULAR_STOCKS = [
    StockInfo(stock_code="RELIND", name="Reliance Industries", exchange="NSE", sector="Energy", lot_size=250),
    StockInfo(stock_code="TCS", name="TCS", exchange="NSE", sector="IT", lot_size=150),
    StockInfo(stock_code="HDFBAN", name="HDFC Bank", exchange="NSE", sector="Banking", lot_size=550),
    StockInfo(stock_code="INFY", name="Infosys", exchange="NSE", sector="IT", lot_size=300),
    StockInfo(stock_code="ICIBAN", name="ICICI Bank", exchange="NSE", sector="Banking", lot_size=700),
    StockInfo(stock_code="SBIN", name="State Bank of India", exchange="NSE", sector="Banking", lot_size=750),
    StockInfo(stock_code="BHAPET", name="Bharti Airtel", exchange="NSE", sector="Telecom", lot_size=475),
    StockInfo(stock_code="WIPRO", name="Wipro", exchange="NSE", sector="IT", lot_size=1500),
    StockInfo(stock_code="NIFTY", name="Nifty 50 Index", exchange="NSE", sector="Index", lot_size=25),
    StockInfo(stock_code="BANKNIFTY", name="Bank Nifty Index", exchange="NSE", sector="Index", lot_size=15),
]


# ============ ENDPOINTS ============

@router.get("/historical", response_model=HistoricalDataResponse)
async def get_historical_data(
    stock_code: str,
    from_date: datetime,
    to_date: datetime,
    exchange_code: str = Query(default="NSE"),
    product_type: str = Query(default="cash"),
    interval: str = Query(default="1minute"),
    expiry_date: Optional[datetime] = None,
    strike_price: Optional[str] = None,
    right: Optional[str] = None,
    breeze: BreezeClient = Depends(get_breeze_client)
):
    """
    Get historical OHLCV data for a stock.
    
    Intervals: 1minute, 5minute, 30minute, 1day
    Product types: cash, futures, options
    """
    request = HistoricalDataRequest(
        stock_code=stock_code.upper(),
        exchange_code=ExchangeCode(exchange_code.upper()),
        product_type=ProductType(product_type.lower()),
        interval=IntervalType(interval.lower()),
        from_date=from_date,
        to_date=to_date,
        expiry_date=expiry_date,
        strike_price=strike_price,
        right=right,
    )
    
    response = breeze.get_historical_data(request)
    
    # If not connected, return mock data for demo
    if not response.success and not breeze.is_connected:
        # Generate mock data for testing
        mock_data = generate_mock_ohlcv(
            stock_code.upper(),
            exchange_code.upper(),
            from_date,
            to_date,
            interval
        )
        return HistoricalDataResponse(
            success=True,
            data=mock_data,
            count=len(mock_data),
        )
    
    return response


@router.get("/quotes")
async def get_quote(
    stock_code: str,
    exchange_code: str = Query(default="NSE"),
    product_type: str = Query(default="cash"),
    expiry_date: Optional[datetime] = None,
    strike_price: Optional[str] = None,
    right: Optional[str] = None,
    breeze: BreezeClient = Depends(get_breeze_client)
):
    """
    Get current quote for a stock.
    """
    request = QuoteRequest(
        stock_code=stock_code.upper(),
        exchange_code=ExchangeCode(exchange_code.upper()),
        product_type=ProductType(product_type.lower()),
        expiry_date=expiry_date,
        strike_price=strike_price,
        right=right,
    )
    
    response = breeze.get_quotes(request)
    
    # Mock data if not connected
    if not response.success and not breeze.is_connected:
        import random
        base_price = random.uniform(100, 2000)
        return {
            "success": True,
            "data": {
                "stock_code": stock_code.upper(),
                "exchange_code": exchange_code.upper(),
                "ltp": round(base_price, 2),
                "open": round(base_price * 0.99, 2),
                "high": round(base_price * 1.02, 2),
                "low": round(base_price * 0.98, 2),
                "close": round(base_price * 1.01, 2),
                "volume": random.randint(10000, 1000000),
            }
        }
    
    return response


@router.get("/option-chain", response_model=OptionChainResponse)
async def get_option_chain(
    stock_code: str,
    expiry_date: datetime,
    exchange_code: str = Query(default="NFO"),
    breeze: BreezeClient = Depends(get_breeze_client)
):
    """
    Get option chain for a stock.
    """
    request = OptionChainRequest(
        stock_code=stock_code.upper(),
        exchange_code=ExchangeCode(exchange_code.upper()),
        expiry_date=expiry_date,
    )
    
    return breeze.get_option_chain(request)


@router.get("/stocks", response_model=List[StockInfo])
async def get_stock_list(
    search: Optional[str] = None,
    exchange: Optional[str] = None
):
    """
    Get list of available stocks.
    """
    from services.stock_master import stock_master
    return await stock_master.get_stocks(search, exchange)


@router.get("/expiry-dates")
async def get_expiry_dates(
    stock_code: str,
    exchange_code: str = Query(default="NFO")
):
    """
    Get available expiry dates for F&O contracts.
    """
    # In production, would fetch from Breeze API
    from datetime import timedelta
    
    today = datetime.now()
    
    # Generate weekly expiry (every Thursday)
    weekly_expiries = []
    current = today
    for _ in range(4):
        days_until_thursday = (3 - current.weekday()) % 7
        if days_until_thursday == 0 and current.date() == today.date():
            days_until_thursday = 7
        next_thursday = current + timedelta(days=days_until_thursday)
        weekly_expiries.append(next_thursday.strftime("%Y-%m-%d"))
        current = next_thursday + timedelta(days=1)
    
    # Monthly expiry (last Thursday of month)
    monthly_expiries = []
    for month_offset in range(3):
        month = today.month + month_offset
        year = today.year
        if month > 12:
            month -= 12
            year += 1
        
        # Find last Thursday of month
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        last_day = next_month - timedelta(days=1)
        days_back = (last_day.weekday() - 3) % 7
        last_thursday = last_day - timedelta(days=days_back)
        monthly_expiries.append(last_thursday.strftime("%Y-%m-%d"))
    
    return {
        "stock_code": stock_code,
        "weekly_expiries": weekly_expiries,
        "monthly_expiries": monthly_expiries,
    }


# ============ MOCK DATA GENERATOR ============

def generate_mock_ohlcv(
    stock_code: str,
    exchange_code: str,
    from_date: datetime,
    to_date: datetime,
    interval: str
) -> List[OHLCVData]:
    """Generate mock OHLCV data for testing."""
    import random
    from datetime import timedelta
    
    data = []
    base_price = random.uniform(100, 2000)
    
    # Determine interval in minutes
    interval_minutes = {
        "1minute": 1,
        "5minute": 5,
        "30minute": 30,
        "1day": 1440,
    }.get(interval, 1)
    
    current = from_date
    while current <= to_date:
        # Skip non-market hours for intraday
        if interval_minutes < 1440:
            if current.hour < 9 or current.hour >= 16:
                current += timedelta(minutes=interval_minutes)
                continue
            if current.hour == 9 and current.minute < 15:
                current += timedelta(minutes=interval_minutes)
                continue
            if current.hour == 15 and current.minute > 30:
                current += timedelta(minutes=interval_minutes)
                continue
        
        # Generate random OHLCV
        change = random.uniform(-0.02, 0.02)
        open_price = base_price
        close_price = base_price * (1 + change)
        high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.01))
        low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.01))
        
        data.append(OHLCVData(
            datetime=current,
            stock_code=stock_code,
            exchange_code=exchange_code,
            open=Decimal(str(round(open_price, 2))),
            high=Decimal(str(round(high_price, 2))),
            low=Decimal(str(round(low_price, 2))),
            close=Decimal(str(round(close_price, 2))),
            volume=random.randint(1000, 100000),
        ))
        
        base_price = close_price
        current += timedelta(minutes=interval_minutes)
    
    return data[:200]  # Limit to 200 candles
