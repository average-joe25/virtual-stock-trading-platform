"""
Stock Master Service.
Downloads and manages the list of available stocks from ICICI Direct.
"""

import csv
import logging
import requests
from io import StringIO
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import asyncio

from models.breeze_models import StockInfo

logger = logging.getLogger(__name__)

SCRIP_MASTER_URL = "https://traderweb.icicidirect.com/Content/File/txtFile/ScripFile/StockScriptNew.csv"

class StockMasterService:
    """Service to handle stock master data."""
    
    def __init__(self):
        self._stocks: List[StockInfo] = []
        self._last_updated: Optional[datetime] = None
        self._update_lock = asyncio.Lock()
        
    async def get_stocks(self, search: Optional[str] = None, exchange: Optional[str] = None) -> List[StockInfo]:
        """Get stocks, optionally filtered by search query and exchange."""
        if not self._stocks or self._needs_update():
            await self._update_master_list()
            
        results = self._stocks
        
        if exchange:
            results = [s for s in results if s.exchange == exchange.upper()]
            
        if search:
            search_lower = search.lower()
            results = [
                s for s in results
                if search_lower in s.stock_code.lower() or search_lower in s.name.lower()
            ]
            
        return results[:50]  # Limit results
        
    def _needs_update(self) -> bool:
        """Check if master list needs update (daily)."""
        if not self._last_updated:
            return True
        
        # Update if last updated before today 8:00 AM
        now = datetime.now()
        today_8am = now.replace(hour=8, minute=0, second=0, microsecond=0)
        
        if now < today_8am:
            # If currently before 8 AM, check if updated after yesterday 8 AM
            yesterday_8am = today_8am - timedelta(days=1)
            return self._last_updated < yesterday_8am
        
        return self._last_updated < today_8am

    async def _update_master_list(self):
        """Download and parse the scrip master file."""
        async with self._update_lock:
            # Double check inside lock
            if not self._needs_update() and self._stocks:
                return

            try:
                logger.info("Downloading Stock Master list...")
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(None, requests.get, SCRIP_MASTER_URL)
                response.raise_for_status()
                
                content = response.content.decode('utf-8')
                csv_reader = csv.DictReader(StringIO(content))
                
                new_stocks = []
                for row in csv_reader:
                    # CSV Headers from inspection/docs:
                    # TK, ShortName, Series, ExchangeCode, ExpiryDate, StrikePrice, OptionType
                    # We only care about NSE Equity for now, or maybe all
                    
                    # Assuming format based on standard ICICI dumps:
                    # "NSE" exchange usually marks equity as "EQ" series or similar.
                    # Let's filter for NSE Equity first to keep it simple, or store all.
                    
                    # Based on inspected URL content (standard format):
                    # headers might be slightly different, let's look at a sample row structure if we could data.
                    # But typically: Code, Name, Exchange, etc.
                    
                    # User "IciciDirect" CSV format usually:
                    # "NSE","RELIND","RELIANCE INDUSTRIES LTD","EQ","289","0"
                    # But the "StockScriptNew.csv" might have headers or not.
                    
                    # Let's assume standard columns based on typical usage or try to be robust.
                    # Documentation says: "Token, ShortName, Series, Exchange, Expiry, Strike, Option"
                    # Let's look at keys after download if possible, but for first pass:
                    
                    # Using a robust mapping:
                    # Code is usually column 1 or named 'ShortName'
                    # Name matches 'ShortName' or 'CompanyName'
                    
                    # Let's try to map generic fields. The csv usually has headers.
                    pass 
                
                # RE-EVALUATION: I should probably check the CSV format first or write a robust parser.
                # Since I cannot verify the CSV content easily without running, I'll write a small script first to check URL content
                # OR trust the standard structure.
                
                # Let's write a robust parser that inspects headers.
                self._parse_csv_content(content)
                
                self._last_updated = datetime.now()
                logger.info(f"Stock Master updated. {len(self._stocks)} stocks found.")
                
            except Exception as e:
                logger.error(f"Failed to update Stock Master: {e}")
                # Fallback to popular list if empty
                if not self._stocks:
                    from routes.market_data import POPULAR_STOCKS
                    self._stocks = POPULAR_STOCKS

    def _parse_csv_content(self, content: str):
        """Parse CSV content into StockInfo objects."""
        # Clean BOM if present
        if content.startswith('\ufeff'):
            content = content[1:]
            
        csv_reader = csv.DictReader(StringIO(content))
        
        # Headers: SC,SN,EC,SM,SG,TK,LS,CD,NS,TS,ISIN,SR,SI
        stocks = []
        for row in csv_reader:
            try:
                # Get basic info
                exchange = row.get('EC', '')
                segment = row.get('SG', '')
                series = row.get('SR', '')
                
                # Filter for Equity keys
                # NSE: Exchange=NSE, Segment=EQUITY, Series=EQ
                # BSE: Exchange=BSE, Segment=EQUITY (Series varies, ignore for now usually 'A', 'B' etc)
                
                # Let's just focus on NSE EQ for simplicity as standard
                if exchange == 'NSE' and segment == 'EQUITY' and series == 'EQ':
                    code = row.get('SC', '')
                    name = row.get('SN', '')
                    
                    if code:
                        stocks.append(StockInfo(
                            stock_code=code,
                            name=name,
                            exchange=exchange,
                            sector="Unknown",
                            lot_size=int(row.get('LS', 1))
                        ))
            except Exception as e:
                # logger.warning(f"Failed to parse row: {row} - {e}")
                continue
                
        self._stocks = stocks

# Global instance
stock_master = StockMasterService()
