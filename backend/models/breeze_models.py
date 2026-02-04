"""
Pydantic models for Breeze API request/response validation.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List, Any
from pydantic import BaseModel, Field


# ============ ENUMS ============

class IntervalType(str, Enum):
    """Historical data interval types."""
    ONE_MINUTE = "1minute"
    FIVE_MINUTE = "5minute"
    THIRTY_MINUTE = "30minute"
    ONE_DAY = "1day"


class ExchangeCode(str, Enum):
    """Exchange codes."""
    NSE = "NSE"
    BSE = "BSE"
    NFO = "NFO"
    BFO = "BFO"


class ProductType(str, Enum):
    """Product types."""
    CASH = "cash"
    FUTURES = "futures"
    OPTIONS = "options"


class OrderSide(str, Enum):
    """Order side."""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    STOP_LOSS_MARKET = "stop_loss_market"


# ============ AUTHENTICATION ============

class BreezeSessionRequest(BaseModel):
    """Request to establish Breeze session."""
    api_key: str
    api_secret: str
    session_token: str


class BreezeSessionResponse(BaseModel):
    """Breeze session response."""
    success: bool
    message: str
    user_id: Optional[str] = None
    session_expiry: Optional[datetime] = None


# ============ HISTORICAL DATA ============

class HistoricalDataRequest(BaseModel):
    """Request for historical data."""
    stock_code: str
    exchange_code: ExchangeCode = ExchangeCode.NSE
    product_type: ProductType = ProductType.CASH
    interval: IntervalType = IntervalType.ONE_MINUTE
    from_date: datetime
    to_date: datetime
    
    # For F&O
    expiry_date: Optional[datetime] = None
    strike_price: Optional[str] = None
    right: Optional[str] = None  # call/put/others


class OHLCVData(BaseModel):
    """OHLCV candle data."""
    datetime: datetime
    stock_code: str
    exchange_code: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    open_interest: Optional[int] = None
    
    # For F&O
    product_type: Optional[str] = None
    expiry_date: Optional[str] = None
    strike_price: Optional[str] = None
    right: Optional[str] = None


class HistoricalDataResponse(BaseModel):
    """Response with historical data."""
    success: bool
    data: List[OHLCVData] = []
    error: Optional[str] = None
    count: int = 0


# ============ QUOTES ============

class QuoteRequest(BaseModel):
    """Request for live quote."""
    stock_code: str
    exchange_code: ExchangeCode = ExchangeCode.NSE
    product_type: ProductType = ProductType.CASH
    
    # For F&O
    expiry_date: Optional[datetime] = None
    strike_price: Optional[str] = None
    right: Optional[str] = None


class QuoteData(BaseModel):
    """Live quote data."""
    stock_code: str
    exchange_code: str
    ltp: Decimal  # Last traded price
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    bid_price: Optional[Decimal] = None
    ask_price: Optional[Decimal] = None
    bid_quantity: Optional[int] = None
    ask_quantity: Optional[int] = None
    timestamp: Optional[datetime] = None


class QuoteResponse(BaseModel):
    """Response with quote data."""
    success: bool
    data: Optional[QuoteData] = None
    error: Optional[str] = None


# ============ OPTION CHAIN ============

class OptionChainRequest(BaseModel):
    """Request for option chain."""
    stock_code: str
    exchange_code: ExchangeCode = ExchangeCode.NFO
    expiry_date: datetime


class OptionStrike(BaseModel):
    """Single option strike data."""
    strike_price: Decimal
    call_ltp: Optional[Decimal] = None
    call_oi: Optional[int] = None
    call_volume: Optional[int] = None
    call_iv: Optional[Decimal] = None
    put_ltp: Optional[Decimal] = None
    put_oi: Optional[int] = None
    put_volume: Optional[int] = None
    put_iv: Optional[Decimal] = None


class OptionChainResponse(BaseModel):
    """Response with option chain."""
    success: bool
    stock_code: str
    expiry_date: datetime
    spot_price: Optional[Decimal] = None
    strikes: List[OptionStrike] = []
    error: Optional[str] = None


# ============ ORDERS ============

class PlaceOrderRequest(BaseModel):
    """Request to place an order."""
    stock_code: str
    exchange_code: ExchangeCode = ExchangeCode.NSE
    product_type: ProductType = ProductType.CASH
    
    order_side: OrderSide
    order_type: OrderType = OrderType.MARKET
    quantity: int
    price: Optional[Decimal] = None  # For limit orders
    trigger_price: Optional[Decimal] = None  # For stop-loss
    
    # For F&O
    expiry_date: Optional[datetime] = None
    strike_price: Optional[Decimal] = None
    right: Optional[str] = None


class OrderResponse(BaseModel):
    """Order response."""
    success: bool
    order_id: Optional[str] = None
    message: str
    error: Optional[str] = None


# ============ PORTFOLIO ============

class HoldingData(BaseModel):
    """Portfolio holding data."""
    stock_code: str
    stock_isin: Optional[str] = None
    quantity: int
    average_price: Decimal
    current_price: Optional[Decimal] = None
    pnl: Optional[Decimal] = None
    pnl_percent: Optional[Decimal] = None


class PositionData(BaseModel):
    """Portfolio position data."""
    stock_code: str
    exchange_code: str
    product_type: str
    quantity: int
    buy_quantity: Optional[int] = None
    sell_quantity: Optional[int] = None
    buy_average: Optional[Decimal] = None
    sell_average: Optional[Decimal] = None
    ltp: Optional[Decimal] = None
    pnl: Optional[Decimal] = None
    
    # For F&O
    expiry_date: Optional[str] = None
    strike_price: Optional[str] = None
    right: Optional[str] = None


class FundsData(BaseModel):
    """Account funds data."""
    bank_account: Optional[str] = None
    total_balance: Decimal
    available_balance: Decimal
    used_margin: Decimal
    allocated_equity: Optional[Decimal] = None
    allocated_fno: Optional[Decimal] = None


# ============ WEBSOCKET ============

class WebSocketTick(BaseModel):
    """Real-time tick data from websocket."""
    stock_code: str
    exchange_code: str
    ltp: Decimal
    ltq: Optional[int] = None  # Last traded quantity
    ltt: Optional[datetime] = None  # Last traded time
    open: Optional[Decimal] = None
    high: Optional[Decimal] = None
    low: Optional[Decimal] = None
    close: Optional[Decimal] = None
    volume: Optional[int] = None
    best_bid_price: Optional[Decimal] = None
    best_ask_price: Optional[Decimal] = None
    best_bid_qty: Optional[int] = None
    best_ask_qty: Optional[int] = None

# ============ STOCK MASTER ============

class StockInfo(BaseModel):
    """Stock information."""
    stock_code: str
    name: str
    exchange: str
    sector: Optional[str] = None
    lot_size: int = 1
