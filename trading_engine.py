import asyncio
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from loguru import logger
from ibkr_connection import ibkr
from ict_strategy import ict_strategy
from config import settings

class TradingEngine:
    """Main trading engine that executes trades based on ICT strategy"""
    
    def __init__(self):
        self.active_positions: Dict[str, Dict] = {}
        self.pending_orders: Dict[str, Dict] = {}
        self.daily_trades: Dict[str, int] = {}
        self.account_info: Dict[str, float] = {}
        self.last_signal_time: Dict[str, datetime] = {}
        self.running = False
        
    async def start(self):
        """Start the trading engine"""
        logger.info("Starting trading engine...")
        
        # Connect to IBKR
        if not await ibkr.connect():
            logger.error("Failed to connect to IBKR. Exiting.")
            return False
        
        # Initialize account info
        await self.update_account_info()
        
        # Initialize daily trade counters
        self.reset_daily_counters()
        
        self.running = True
        logger.info("Trading engine started successfully")
        return True
    
    async def stop(self):
        """Stop the trading engine"""
        logger.info("Stopping trading engine...")
        self.running = False
        
        # Disconnect from IBKR
        await ibkr.disconnect()
        logger.info("Trading engine stopped")
    
    async def run_trading_cycle(self, symbols: List[str]):
        """Run one complete trading cycle for all symbols"""
        if not self.running:
            return
        
        logger.info(f"Running trading cycle for {len(symbols)} symbols")
        
        # Update account info
        await self.update_account_info()
        
        # Update positions
        await self.update_positions()
        
        # Check each symbol for trading opportunities
        for symbol in symbols:
            try:
                await self.process_symbol(symbol)
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
        
        # Manage existing positions
        await self.manage_positions()
    
    async def process_symbol(self, symbol: str):
        """Process a single symbol for trading opportunities"""
        logger.debug(f"Processing {symbol}")
        
        # Check daily trade limit
        if self.daily_trades.get(symbol, 0) >= settings.max_daily_trades:
            logger.debug(f"Daily trade limit reached for {symbol}")
            return
        
        # Skip if we already have a position
        if symbol in self.active_positions:
            logger.debug(f"Already have position in {symbol}")
            return
        
        # Check minimum time between signals (prevent overtrading)
        last_signal = self.last_signal_time.get(symbol)
        if last_signal and datetime.now() - last_signal < timedelta(minutes=15):
            logger.debug(f"Too soon since last signal for {symbol}")
            return
        
        # Generate trade signal
        signal = ict_strategy.generate_trade_signal(symbol)
        if not signal:
            return
        
        # Validate signal
        if not ict_strategy.validate_signal(signal):
            logger.warning(f"Signal validation failed for {symbol}")
            return
        
        # Calculate position size
        account_balance = self.account_info.get('NetLiquidation', 0)
        position_size = ict_strategy.get_position_size(signal, account_balance)
        
        if position_size <= 0:
            logger.warning(f"Invalid position size calculated for {symbol}")
            return
        
        # Execute trade
        await self.execute_trade(signal, position_size)
    
    async def execute_trade(self, signal: Dict, position_size: int):
        """Execute a trade based on signal"""
        symbol = signal['symbol']
        action = signal['action']
        entry_price = signal['entry_price']
        stop_loss = signal['stop_loss']
        take_profit = signal['take_profit']
        
        logger.info(f"Executing trade: {action} {position_size} {symbol} @ {entry_price}")
        
        try:
            # Place market order for entry
            order_id = await ibkr.place_order(
                symbol=symbol,
                action=action,
                quantity=position_size,
                order_type='MKT'
            )
            
            if order_id:
                # Store trade information
                trade_info = {
                    'symbol': symbol,
                    'action': action,
                    'quantity': position_size,
                    'entry_price': entry_price,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'order_id': order_id,
                    'timestamp': datetime.now(),
                    'signal': signal,
                    'status': 'pending'
                }
                
                self.pending_orders[order_id] = trade_info
                
                # Update counters
                self.daily_trades[symbol] = self.daily_trades.get(symbol, 0) + 1
                self.last_signal_time[symbol] = datetime.now()
                
                logger.info(f"Trade executed successfully: Order ID {order_id}")
                
                # Place stop loss and take profit orders (bracket order simulation)
                await self.place_exit_orders(trade_info)
            else:
                logger.error(f"Failed to place order for {symbol}")
        
        except Exception as e:
            logger.error(f"Error executing trade for {symbol}: {e}")
    
    async def place_exit_orders(self, trade_info: Dict):
        """Place stop loss and take profit orders"""
        symbol = trade_info['symbol']
        quantity = trade_info['quantity']
        stop_loss = trade_info['stop_loss']
        take_profit = trade_info['take_profit']
        
        # Determine exit action (opposite of entry)
        exit_action = 'SELL' if trade_info['action'] == 'BUY' else 'BUY'
        
        try:
            # Place stop loss order
            sl_order_id = await ibkr.place_order(
                symbol=symbol,
                action=exit_action,
                quantity=quantity,
                order_type='STP',
                stop_price=stop_loss
            )
            
            # Place take profit order
            tp_order_id = await ibkr.place_order(
                symbol=symbol,
                action=exit_action,
                quantity=quantity,
                order_type='LMT',
                limit_price=take_profit
            )
            
            # Update trade info with exit order IDs
            trade_info['stop_loss_order_id'] = sl_order_id
            trade_info['take_profit_order_id'] = tp_order_id
            
            logger.info(f"Exit orders placed for {symbol}: SL={sl_order_id}, TP={tp_order_id}")
        
        except Exception as e:
            logger.error(f"Error placing exit orders for {symbol}: {e}")
    
    async def update_positions(self):
        """Update current positions from IBKR"""
        try:
            positions = await ibkr.get_positions()
            self.active_positions = positions
            logger.debug(f"Updated positions: {len(positions)} active")
        except Exception as e:
            logger.error(f"Error updating positions: {e}")
    
    async def update_account_info(self):
        """Update account information from IBKR"""
        try:
            account_info = await ibkr.get_account_info()
            self.account_info = account_info
            
            if account_info:
                balance = account_info.get('NetLiquidation', 0)
                logger.debug(f"Account balance: ${balance:,.2f}")
        except Exception as e:
            logger.error(f"Error updating account info: {e}")
    
    async def manage_positions(self):
        """Manage existing positions and orders"""
        # Check for filled orders and update positions
        filled_orders = []
        
        for order_id, trade_info in self.pending_orders.items():
            # In a real implementation, you would check order status from IBKR
            # For now, we'll simulate order fills after a short delay
            if datetime.now() - trade_info['timestamp'] > timedelta(seconds=30):
                filled_orders.append(order_id)
                
                # Move to active positions
                symbol = trade_info['symbol']
                self.active_positions[symbol] = trade_info
                trade_info['status'] = 'filled'
                
                logger.info(f"Order {order_id} filled for {symbol}")
        
        # Remove filled orders from pending
        for order_id in filled_orders:
            del self.pending_orders[order_id]
        
        # Monitor active positions for exit conditions
        await self.check_exit_conditions()
    
    async def check_exit_conditions(self):
        """Check exit conditions for active positions"""
        for symbol, position in self.active_positions.items():
            try:
                # Get current price
                df = data_handler.get_current_data(symbol, '1M', 1)
                if df.empty:
                    continue
                
                current_price = df['close'].iloc[-1]
                entry_price = position['entry_price']
                stop_loss = position['stop_loss']
                take_profit = position['take_profit']
                action = position['action']
                
                # Check stop loss
                if action == 'BUY' and current_price <= stop_loss:
                    await self.close_position(symbol, 'stop_loss', current_price)
                elif action == 'SELL' and current_price >= stop_loss:
                    await self.close_position(symbol, 'stop_loss', current_price)
                
                # Check take profit
                elif action == 'BUY' and current_price >= take_profit:
                    await self.close_position(symbol, 'take_profit', current_price)
                elif action == 'SELL' and current_price <= take_profit:
                    await self.close_position(symbol, 'take_profit', current_price)
                
                # Check time-based exit (end of day)
                elif self.should_close_eod(position):
                    await self.close_position(symbol, 'eod_close', current_price)
            
            except Exception as e:
                logger.error(f"Error checking exit conditions for {symbol}: {e}")
    
    async def close_position(self, symbol: str, reason: str, exit_price: float):
        """Close a position"""
        if symbol not in self.active_positions:
            return
        
        position = self.active_positions[symbol]
        quantity = position['quantity']
        exit_action = 'SELL' if position['action'] == 'BUY' else 'BUY'
        
        logger.info(f"Closing position in {symbol} due to {reason} at {exit_price}")
        
        try:
            # Place market order to close position
            close_order_id = await ibkr.place_order(
                symbol=symbol,
                action=exit_action,
                quantity=quantity,
                order_type='MKT'
            )
            
            if close_order_id:
                # Calculate P&L
                entry_price = position['entry_price']
                if position['action'] == 'BUY':
                    pnl = (exit_price - entry_price) * quantity
                else:
                    pnl = (entry_price - exit_price) * quantity
                
                # Log trade result
                logger.info(f"Position closed: {symbol} P&L: ${pnl:.2f}")
                
                # Remove from active positions
                del self.active_positions[symbol]
                
                # Store trade history (you might want to save this to a database)
                trade_result = {
                    'symbol': symbol,
                    'entry_time': position['timestamp'],
                    'exit_time': datetime.now(),
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'quantity': quantity,
                    'action': position['action'],
                    'pnl': pnl,
                    'exit_reason': reason,
                    'signal': position['signal']
                }
                
                # You could save trade_result to a database here
        
        except Exception as e:
            logger.error(f"Error closing position for {symbol}: {e}")
    
    def should_close_eod(self, position: Dict) -> bool:
        """Check if position should be closed at end of day"""
        # Close positions near market close (example: after 3:45 PM ET for US futures)
        now = datetime.now()
        
        # Simple time-based exit (you might want more sophisticated logic)
        if now.hour >= 15 and now.minute >= 45:  # 3:45 PM
            return True
        
        # Close positions held for more than 4 hours
        if datetime.now() - position['timestamp'] > timedelta(hours=4):
            return True
        
        return False
    
    def reset_daily_counters(self):
        """Reset daily trade counters"""
        self.daily_trades = {}
        logger.info("Daily trade counters reset")
    
    def get_performance_stats(self) -> Dict[str, any]:
        """Get current performance statistics"""
        return {
            'active_positions': len(self.active_positions),
            'pending_orders': len(self.pending_orders),
            'daily_trades': dict(self.daily_trades),
            'account_balance': self.account_info.get('NetLiquidation', 0),
            'buying_power': self.account_info.get('BuyingPower', 0),
            'running': self.running
        }

# Global instance
trading_engine = TradingEngine()
