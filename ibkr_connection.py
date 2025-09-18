import asyncio
from typing import Dict, List, Optional, Callable
from datetime import datetime, timedelta
import pandas as pd
from ib_insync import IB, Contract, Future, MarketOrder, LimitOrder, StopOrder, util
from loguru import logger
from config import settings

class IBKRConnection:
    """Handles connection to Interactive Brokers API and data management"""
    
    def __init__(self):
        self.ib = IB()
        self.connected = False
        self.contracts: Dict[str, Contract] = {}
        self.data_callbacks: Dict[str, List[Callable]] = {}
        self.bars_data: Dict[str, Dict[str, pd.DataFrame]] = {}
        
    async def connect(self) -> bool:
        """Connect to IBKR API"""
        try:
            await self.ib.connectAsync(
                host=settings.ib_host,
                port=settings.ib_port,
                clientId=settings.ib_client_id
            )
            self.connected = True
            logger.info(f"Connected to IBKR at {settings.ib_host}:{settings.ib_port}")
            
            # Initialize contracts
            await self._initialize_contracts()
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to IBKR: {e}")
            self.connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from IBKR API"""
        if self.connected:
            self.ib.disconnect()
            self.connected = False
            logger.info("Disconnected from IBKR")
    
    async def _initialize_contracts(self):
        """Initialize futures contracts for trading symbols"""
        for symbol in settings.symbols:
            try:
                # Create futures contract
                contract = Future(
                    symbol=symbol.replace('1!', ''),  # Remove continuous contract suffix
                    exchange='CME' if symbol.startswith('MYM') else 'NASDAQ',
                    currency='USD'
                )
                
                # Qualify the contract
                qualified_contracts = await self.ib.qualifyContractsAsync(contract)
                if qualified_contracts:
                    self.contracts[symbol] = qualified_contracts[0]
                    logger.info(f"Qualified contract for {symbol}: {qualified_contracts[0]}")
                else:
                    logger.error(f"Could not qualify contract for {symbol}")
                    
            except Exception as e:
                logger.error(f"Error initializing contract for {symbol}: {e}")
    
    async def get_historical_data(
        self, 
        symbol: str, 
        timeframe: str, 
        duration: str = '1 D',
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """Get historical bar data for a symbol and timeframe"""
        if symbol not in self.contracts:
            logger.error(f"Contract not found for symbol: {symbol}")
            return pd.DataFrame()
        
        try:
            # Map timeframe to IBKR format
            bar_size_map = {
                '1H': '1 hour',
                '5M': '5 mins',
                '1M': '1 min'
            }
            
            bar_size = bar_size_map.get(timeframe, '1 min')
            end_datetime = end_date or datetime.now()
            
            bars = await self.ib.reqHistoricalDataAsync(
                contract=self.contracts[symbol],
                endDateTime=end_datetime,
                durationStr=duration,
                barSizeSetting=bar_size,
                whatToShow='TRADES',
                useRTH=False,  # Include extended hours
                formatDate=1
            )
            
            if bars:
                df = util.df(bars)
                df['timestamp'] = pd.to_datetime(df['date'])
                df.set_index('timestamp', inplace=True)
                
                # Store data for multi-timeframe analysis
                if symbol not in self.bars_data:
                    self.bars_data[symbol] = {}
                self.bars_data[symbol][timeframe] = df
                
                logger.info(f"Retrieved {len(df)} bars for {symbol} {timeframe}")
                return df
            else:
                logger.warning(f"No historical data received for {symbol} {timeframe}")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"Error getting historical data for {symbol} {timeframe}: {e}")
            return pd.DataFrame()
    
    async def subscribe_realtime_data(self, symbol: str, callback: Callable):
        """Subscribe to real-time bar updates"""
        if symbol not in self.contracts:
            logger.error(f"Contract not found for symbol: {symbol}")
            return
        
        try:
            # Subscribe to real-time bars (5-second bars)
            bars = self.ib.reqRealTimeBars(
                contract=self.contracts[symbol],
                barSize=5,
                whatToShow='TRADES',
                useRTH=False
            )
            
            # Store callback
            if symbol not in self.data_callbacks:
                self.data_callbacks[symbol] = []
            self.data_callbacks[symbol].append(callback)
            
            # Set up event handler
            bars.updateEvent += lambda bars, hasNewBar: self._on_realtime_bar(symbol, bars, hasNewBar)
            
            logger.info(f"Subscribed to real-time data for {symbol}")
            
        except Exception as e:
            logger.error(f"Error subscribing to real-time data for {symbol}: {e}")
    
    def _on_realtime_bar(self, symbol: str, bars, has_new_bar: bool):
        """Handle real-time bar updates"""
        if has_new_bar and symbol in self.data_callbacks:
            latest_bar = bars[-1]
            
            # Convert to standard format
            bar_data = {
                'timestamp': latest_bar.time,
                'open': latest_bar.open,
                'high': latest_bar.high,
                'low': latest_bar.low,
                'close': latest_bar.close,
                'volume': latest_bar.volume
            }
            
            # Notify all callbacks
            for callback in self.data_callbacks[symbol]:
                try:
                    callback(symbol, bar_data)
                except Exception as e:
                    logger.error(f"Error in data callback for {symbol}: {e}")
    
    async def place_order(
        self, 
        symbol: str, 
        action: str, 
        quantity: int, 
        order_type: str = 'MKT',
        limit_price: Optional[float] = None,
        stop_price: Optional[float] = None
    ) -> Optional[str]:
        """Place a trading order"""
        if not settings.trade_live:
            logger.info(f"PAPER TRADE: {action} {quantity} {symbol} at {order_type}")
            return "PAPER_ORDER_ID"
        
        if symbol not in self.contracts:
            logger.error(f"Contract not found for symbol: {symbol}")
            return None
        
        try:
            # Create order based on type
            if order_type == 'MKT':
                order = MarketOrder(action, quantity)
            elif order_type == 'LMT' and limit_price:
                order = LimitOrder(action, quantity, limit_price)
            elif order_type == 'STP' and stop_price:
                order = StopOrder(action, quantity, stop_price)
            else:
                logger.error(f"Invalid order type or missing price: {order_type}")
                return None
            
            # Place the order
            trade = self.ib.placeOrder(self.contracts[symbol], order)
            
            logger.info(f"Placed {action} order for {quantity} {symbol}: {trade.order.orderId}")
            return str(trade.order.orderId)
            
        except Exception as e:
            logger.error(f"Error placing order for {symbol}: {e}")
            return None
    
    async def get_positions(self) -> Dict[str, Dict]:
        """Get current positions"""
        try:
            positions = self.ib.positions()
            position_dict = {}
            
            for pos in positions:
                symbol = pos.contract.symbol
                position_dict[symbol] = {
                    'quantity': pos.position,
                    'avg_cost': pos.avgCost,
                    'market_price': pos.marketPrice,
                    'market_value': pos.marketValue,
                    'pnl': pos.unrealizedPNL
                }
            
            return position_dict
            
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return {}
    
    async def get_account_info(self) -> Dict[str, float]:
        """Get account information"""
        try:
            account_values = self.ib.accountValues()
            account_dict = {}
            
            for value in account_values:
                if value.tag in ['NetLiquidation', 'TotalCashValue', 'BuyingPower']:
                    account_dict[value.tag] = float(value.value)
            
            return account_dict
            
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return {}

# Global instance
ibkr = IBKRConnection()
