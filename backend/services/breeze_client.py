"""
ICICI Breeze API Client wrapper.
Provides session management, historical data fetching, and real-time streaming.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Callable, Any
from decimal import Decimal
import asyncio

from breeze_connect import BreezeConnect

from models.breeze_models import (
    HistoricalDataRequest, HistoricalDataResponse, OHLCVData,
    QuoteRequest, QuoteResponse, QuoteData,
    OptionChainRequest, OptionChainResponse, OptionStrike,
    PlaceOrderRequest, OrderResponse,
    HoldingData, PositionData, FundsData,
    WebSocketTick
)

logger = logging.getLogger(__name__)


class BreezeClient:
    """
    Wrapper around the ICICI Breeze API client.
    Provides async-friendly methods for trading operations.
    """
    
    def __init__(self, api_key: str = "", api_secret: str = ""):
        self.api_key = api_key
        self.api_secret = api_secret
        self._breeze: Optional[BreezeConnect] = None
        self._session_token: Optional[str] = None
        self._session_expiry: Optional[datetime] = None
        self._is_connected = False
        self._ws_connected = False
        self._tick_callbacks: List[Callable] = []
    
    @property
    def is_connected(self) -> bool:
        """Check if client is connected to Breeze."""
        if not self._is_connected:
            return False
        if self._session_expiry and datetime.utcnow() > self._session_expiry:
            self._is_connected = False
            return False
        return True
    
    def initialize(self, api_key: str = None, api_secret: str = None):
        """Initialize the Breeze client with API credentials."""
        if api_key:
            self.api_key = api_key
        if api_secret:
            self.api_secret = api_secret
        
        if not self.api_key:
            raise ValueError("API key is required")
        
        self._breeze = BreezeConnect(api_key=self.api_key)
        logger.info("Breeze client initialized")
    
    def generate_session(self, api_secret: str, session_token: str) -> bool:
        """Generate trading session with Breeze."""
        if not self._breeze:
            self.initialize()
        
        try:
            self._breeze.generate_session(
                api_secret=api_secret or self.api_secret,
                session_token=session_token
            )
            self._session_token = session_token
            self._session_expiry = datetime.utcnow() + timedelta(hours=12)
            self._is_connected = True
            logger.info("Breeze session generated successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to generate Breeze session: {e}")
            self._is_connected = False
            return False
    
    # ============ HISTORICAL DATA ============
    
    def get_historical_data(self, request: HistoricalDataRequest) -> HistoricalDataResponse:
        """Fetch historical OHLCV data from Breeze."""
        if not self.is_connected:
            return HistoricalDataResponse(
                success=False,
                error="Not connected to Breeze API"
            )
        
        try:
            # Format dates for Breeze API
            from_date = request.from_date.isoformat()[:19] + '.000Z'
            to_date = request.to_date.isoformat()[:19] + '.000Z'
            
            params = {
                "interval": request.interval.value,
                "from_date": from_date,
                "to_date": to_date,
                "stock_code": request.stock_code,
                "exchange_code": request.exchange_code.value,
                "product_type": request.product_type.value,
            }
            
            # Add F&O specific params
            if request.expiry_date:
                params["expiry_date"] = request.expiry_date.isoformat()[:19] + '.000Z'
            if request.strike_price:
                params["strike_price"] = request.strike_price
            if request.right:
                params["right"] = request.right
            
            response = self._breeze.get_historical_data_v2(**params)
            
            if response.get("Status") == 200 and response.get("Success"):
                data = []
                for item in response["Success"]:
                    ohlcv = OHLCVData(
                        datetime=datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S"),
                        stock_code=item["stock_code"],
                        exchange_code=item["exchange_code"],
                        open=Decimal(str(item["open"])),
                        high=Decimal(str(item["high"])),
                        low=Decimal(str(item["low"])),
                        close=Decimal(str(item["close"])),
                        volume=int(item["volume"]),
                        open_interest=item.get("open_interest"),
                        product_type=item.get("product_type"),
                        expiry_date=item.get("expiry_date"),
                        strike_price=item.get("strike_price"),
                        right=item.get("right"),
                    )
                    data.append(ohlcv)
                
                return HistoricalDataResponse(
                    success=True,
                    data=data,
                    count=len(data)
                )
            else:
                return HistoricalDataResponse(
                    success=False,
                    error=str(response.get("Error", "Unknown error"))
                )
        
        except Exception as e:
            logger.error(f"Error fetching historical data: {e}")
            return HistoricalDataResponse(
                success=False,
                error=str(e)
            )
    
    # ============ QUOTES ============
    
    def get_quotes(self, request: QuoteRequest) -> QuoteResponse:
        """Get current quote for a stock."""
        if not self.is_connected:
            return QuoteResponse(
                success=False,
                error="Not connected to Breeze API"
            )
        
        try:
            params = {
                "stock_code": request.stock_code,
                "exchange_code": request.exchange_code.value,
                "product_type": request.product_type.value,
            }
            
            if request.expiry_date:
                params["expiry_date"] = request.expiry_date.strftime("%Y-%m-%dT07:00:00.000Z")
            if request.strike_price:
                params["strike_price"] = request.strike_price
            if request.right:
                params["right"] = request.right
            
            response = self._breeze.get_quotes(**params)
            
            if response.get("Status") == 200 and response.get("Success"):
                item = response["Success"][0] if response["Success"] else None
                if item:
                    quote = QuoteData(
                        stock_code=item.get("stock_code", request.stock_code),
                        exchange_code=item.get("exchange_code", request.exchange_code.value),
                        ltp=Decimal(str(item.get("ltp", 0))),
                        open=Decimal(str(item.get("open", 0))),
                        high=Decimal(str(item.get("high", 0))),
                        low=Decimal(str(item.get("low", 0))),
                        close=Decimal(str(item.get("close", 0))),
                        volume=int(item.get("volume", 0)),
                        bid_price=Decimal(str(item.get("best_bid_price", 0))) if item.get("best_bid_price") else None,
                        ask_price=Decimal(str(item.get("best_ask_price", 0))) if item.get("best_ask_price") else None,
                        bid_quantity=item.get("best_bid_quantity"),
                        ask_quantity=item.get("best_ask_quantity"),
                    )
                    return QuoteResponse(success=True, data=quote)
            
            return QuoteResponse(
                success=False,
                error=str(response.get("Error", "No data found"))
            )
        
        except Exception as e:
            logger.error(f"Error fetching quotes: {e}")
            return QuoteResponse(success=False, error=str(e))
    
    # ============ OPTION CHAIN ============
    
    def get_option_chain(self, request: OptionChainRequest) -> OptionChainResponse:
        """Get option chain for a stock."""
        if not self.is_connected:
            return OptionChainResponse(
                success=False,
                stock_code=request.stock_code,
                expiry_date=request.expiry_date,
                error="Not connected to Breeze API"
            )
        
        try:
            expiry_str = request.expiry_date.strftime("%Y-%m-%dT07:00:00.000Z")
            
            # Get calls
            calls_response = self._breeze.get_option_chain_quotes(
                stock_code=request.stock_code,
                exchange_code=request.exchange_code.value,
                expiry_date=expiry_str,
                product_type="options",
                right="call"
            )
            
            # Get puts
            puts_response = self._breeze.get_option_chain_quotes(
                stock_code=request.stock_code,
                exchange_code=request.exchange_code.value,
                expiry_date=expiry_str,
                product_type="options",
                right="put"
            )
            
            # Merge into strikes
            strikes_dict = {}
            
            if calls_response.get("Success"):
                for item in calls_response["Success"]:
                    strike = Decimal(str(item.get("strike_price", 0)))
                    if strike not in strikes_dict:
                        strikes_dict[strike] = OptionStrike(strike_price=strike)
                    strikes_dict[strike].call_ltp = Decimal(str(item.get("ltp", 0)))
                    strikes_dict[strike].call_oi = item.get("open_interest")
                    strikes_dict[strike].call_volume = item.get("volume")
            
            if puts_response.get("Success"):
                for item in puts_response["Success"]:
                    strike = Decimal(str(item.get("strike_price", 0)))
                    if strike not in strikes_dict:
                        strikes_dict[strike] = OptionStrike(strike_price=strike)
                    strikes_dict[strike].put_ltp = Decimal(str(item.get("ltp", 0)))
                    strikes_dict[strike].put_oi = item.get("open_interest")
                    strikes_dict[strike].put_volume = item.get("volume")
            
            strikes = sorted(strikes_dict.values(), key=lambda x: x.strike_price)
            
            return OptionChainResponse(
                success=True,
                stock_code=request.stock_code,
                expiry_date=request.expiry_date,
                strikes=strikes
            )
        
        except Exception as e:
            logger.error(f"Error fetching option chain: {e}")
            return OptionChainResponse(
                success=False,
                stock_code=request.stock_code,
                expiry_date=request.expiry_date,
                error=str(e)
            )
    
    # ============ PORTFOLIO ============
    
    def get_holdings(self) -> List[HoldingData]:
        """Get demat holdings."""
        if not self.is_connected:
            return []
        
        try:
            response = self._breeze.get_demat_holdings()
            if response.get("Status") == 200 and response.get("Success"):
                holdings = []
                for item in response["Success"]:
                    holding = HoldingData(
                        stock_code=item.get("stock_code", ""),
                        stock_isin=item.get("stock_ISIN"),
                        quantity=int(item.get("quantity", 0)),
                        average_price=Decimal("0"),  # Not provided by API
                    )
                    holdings.append(holding)
                return holdings
            return []
        except Exception as e:
            logger.error(f"Error fetching holdings: {e}")
            return []
    
    def get_positions(self) -> List[PositionData]:
        """Get current positions."""
        if not self.is_connected:
            return []
        
        try:
            response = self._breeze.get_portfolio_positions()
            if response.get("Status") == 200 and response.get("Success"):
                positions = []
                for item in response["Success"]:
                    position = PositionData(
                        stock_code=item.get("stock_code", ""),
                        exchange_code=item.get("exchange_code", "NSE"),
                        product_type=item.get("product_type", "cash"),
                        quantity=int(item.get("quantity", 0)),
                        buy_quantity=item.get("buy_quantity"),
                        sell_quantity=item.get("sell_quantity"),
                        buy_average=Decimal(str(item.get("buy_average", 0))) if item.get("buy_average") else None,
                        sell_average=Decimal(str(item.get("sell_average", 0))) if item.get("sell_average") else None,
                        ltp=Decimal(str(item.get("ltp", 0))) if item.get("ltp") else None,
                        expiry_date=item.get("expiry_date"),
                        strike_price=item.get("strike_price"),
                        right=item.get("right"),
                    )
                    positions.append(position)
                return positions
            return []
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return []
    
    def get_funds(self) -> Optional[FundsData]:
        """Get account funds."""
        if not self.is_connected:
            return None
        
        try:
            response = self._breeze.get_funds()
            if response.get("Status") == 200 and response.get("Success"):
                item = response["Success"]
                return FundsData(
                    bank_account=item.get("bank_account"),
                    total_balance=Decimal(str(item.get("total_bank_balance", 0))),
                    available_balance=Decimal(str(item.get("total_bank_balance", 0))) - 
                                     Decimal(str(item.get("block_by_trade_balance", 0))),
                    used_margin=Decimal(str(item.get("block_by_trade_balance", 0))),
                    allocated_equity=Decimal(str(item.get("allocated_equity", 0))) if item.get("allocated_equity") else None,
                    allocated_fno=Decimal(str(item.get("allocated_fno", 0))) if item.get("allocated_fno") else None,
                )
            return None
        except Exception as e:
            logger.error(f"Error fetching funds: {e}")
            return None
    
    # ============ WEBSOCKET ============
    
    def connect_websocket(self):
        """Connect to real-time data websocket."""
        if not self.is_connected or not self._breeze:
            logger.error("Cannot connect websocket: not authenticated")
            return False
        
        try:
            self._breeze.ws_connect()
            self._breeze.on_ticks = self._on_ticks
            self._ws_connected = True
            logger.info("WebSocket connected")
            return True
        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            return False
    
    def disconnect_websocket(self):
        """Disconnect from websocket."""
        if self._breeze and self._ws_connected:
            try:
                self._breeze.ws_disconnect()
                self._ws_connected = False
                logger.info("WebSocket disconnected")
            except Exception as e:
                logger.error(f"WebSocket disconnect error: {e}")
    
    def subscribe_stock(self, stock_code: str, exchange_code: str = "NSE"):
        """Subscribe to real-time ticks for a stock."""
        if not self._ws_connected or not self._breeze:
            logger.error("WebSocket not connected")
            return False
        
        try:
            self._breeze.subscribe_feeds(
                stock_code=stock_code,
                exchange_code=exchange_code
            )
            logger.info(f"Subscribed to {stock_code} on {exchange_code}")
            return True
        except Exception as e:
            logger.error(f"Subscription error: {e}")
            return False
    
    def unsubscribe_stock(self, stock_code: str, exchange_code: str = "NSE"):
        """Unsubscribe from stock ticks."""
        if self._breeze and self._ws_connected:
            try:
                self._breeze.unsubscribe_feeds(
                    stock_code=stock_code,
                    exchange_code=exchange_code
                )
                logger.info(f"Unsubscribed from {stock_code}")
                return True
            except Exception as e:
                logger.error(f"Unsubscribe error: {e}")
                return False
        return False
    
    def add_tick_callback(self, callback: Callable[[WebSocketTick], None]):
        """Add callback for tick events."""
        self._tick_callbacks.append(callback)
    
    def _on_ticks(self, ticks: dict):
        """Internal tick handler."""
        try:
            tick = WebSocketTick(
                stock_code=ticks.get("stock_code", ""),
                exchange_code=ticks.get("exchange_code", ""),
                ltp=Decimal(str(ticks.get("ltp", 0))),
                ltq=ticks.get("ltq"),
                open=Decimal(str(ticks.get("open", 0))) if ticks.get("open") else None,
                high=Decimal(str(ticks.get("high", 0))) if ticks.get("high") else None,
                low=Decimal(str(ticks.get("low", 0))) if ticks.get("low") else None,
                close=Decimal(str(ticks.get("close", 0))) if ticks.get("close") else None,
                volume=ticks.get("volume"),
                best_bid_price=Decimal(str(ticks.get("best_bid_price", 0))) if ticks.get("best_bid_price") else None,
                best_ask_price=Decimal(str(ticks.get("best_ask_price", 0))) if ticks.get("best_ask_price") else None,
                best_bid_qty=ticks.get("best_bid_qty"),
                best_ask_qty=ticks.get("best_ask_qty"),
            )
            
            for callback in self._tick_callbacks:
                callback(tick)
        except Exception as e:
            logger.error(f"Tick processing error: {e}")


# Global client instance
breeze_client = BreezeClient()


def get_breeze_client() -> BreezeClient:
    """Get the global Breeze client instance."""
    return breeze_client
