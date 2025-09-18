#!/usr/bin/env python3
"""
ICT Trading Bot for Interactive Brokers
Main orchestrator for the automated trading system
"""

import asyncio
import signal
import sys
from datetime import datetime, timedelta
from typing import List
from loguru import logger

# Import all components
from config import settings
from logger_config import (
    log_connection_status, log_performance_update, 
    log_error_with_context, setup_logging
)
from ibkr_connection import ibkr
from data_handler import data_handler
from ict_strategy import ict_strategy
from trading_engine import trading_engine
from backtester import backtester

class TradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self):
        self.running = False
        self.symbols = settings.symbols
        self.cycle_interval = 60  # Run cycle every 60 seconds
        self.last_daily_reset = datetime.now().date()
        
    async def start(self):
        """Start the trading bot"""
        logger.info("=" * 60)
        logger.info("ICT TRADING BOT STARTING")
        logger.info("=" * 60)
        logger.info(f"Mode: {'LIVE' if settings.trade_live else 'PAPER'}")
        logger.info(f"Symbols: {', '.join(self.symbols)}")
        logger.info(f"Risk per trade: {settings.risk_percent:.1%}")
        logger.info(f"Max daily trades: {settings.max_daily_trades}")
        
        try:
            # Initialize trading engine
            if not await trading_engine.start():
                logger.error("Failed to start trading engine")
                return False
            
            log_connection_status("Connected", f"IBKR connection established on {settings.ib_host}:{settings.ib_port}")
            
            # Initialize market data
            await self.initialize_data()
            
            # Set up signal handlers for graceful shutdown
            self.setup_signal_handlers()
            
            self.running = True
            logger.info("Trading bot started successfully")
            
            # Start main trading loop
            await self.run_main_loop()
            
        except Exception as e:
            log_error_with_context(e, "Bot startup")
            return False
    
    async def initialize_data(self):
        """Initialize historical data for all symbols"""
        logger.info("Initializing market data...")
        
        try:
            await data_handler.initialize_data(self.symbols, lookback_days=30)
            
            # Subscribe to real-time data
            for symbol in self.symbols:
                await ibkr.subscribe_realtime_data(symbol, self.on_realtime_data)
            
            logger.info("Market data initialized successfully")
            
        except Exception as e:
            log_error_with_context(e, "Data initialization")
            raise
    
    def on_realtime_data(self, symbol: str, bar_data: dict):
        """Handle real-time data updates"""
        try:
            data_handler.update_realtime_data(symbol, bar_data)
            logger.debug(f"Real-time data updated for {symbol}")
        except Exception as e:
            log_error_with_context(e, "Real-time data processing", symbol)
    
    async def run_main_loop(self):
        """Main trading loop"""
        logger.info("Starting main trading loop...")
        
        while self.running:
            try:
                cycle_start = datetime.now()
                
                # Check if we need to reset daily counters
                await self.check_daily_reset()
                
                # Run trading cycle
                await trading_engine.run_trading_cycle(self.symbols)
                
                # Log performance stats
                stats = trading_engine.get_performance_stats()
                log_performance_update(stats)
                
                # Calculate sleep time to maintain interval
                cycle_duration = (datetime.now() - cycle_start).total_seconds()
                sleep_time = max(0, self.cycle_interval - cycle_duration)
                
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                else:
                    logger.warning(f"Trading cycle took {cycle_duration:.1f}s, longer than {self.cycle_interval}s interval")
                
            except KeyboardInterrupt:
                logger.info("Received keyboard interrupt")
                break
            except Exception as e:
                log_error_with_context(e, "Main trading loop")
                await asyncio.sleep(10)  # Brief pause before retry
        
        logger.info("Main trading loop stopped")
    
    async def check_daily_reset(self):
        """Check if we need to reset daily counters"""
        current_date = datetime.now().date()
        
        if current_date > self.last_daily_reset:
            logger.info("New trading day - resetting daily counters")
            trading_engine.reset_daily_counters()
            self.last_daily_reset = current_date
    
    async def stop(self):
        """Stop the trading bot gracefully"""
        logger.info("Stopping trading bot...")
        self.running = False
        
        try:
            # Stop trading engine
            await trading_engine.stop()
            log_connection_status("Disconnected", "IBKR connection closed")
            
            logger.info("Trading bot stopped successfully")
            
        except Exception as e:
            log_error_with_context(e, "Bot shutdown")
    
    def setup_signal_handlers(self):
        """Set up signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}")
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

async def run_backtest(symbols: List[str]):
    """Run backtest for specified symbols"""
    logger.info("=" * 60)
    logger.info("RUNNING BACKTEST")
    logger.info("=" * 60)
    
    start_date = settings.backtest_start_date
    end_date = settings.backtest_end_date
    initial_capital = settings.initial_capital
    
    logger.info(f"Period: {start_date} to {end_date}")
    logger.info(f"Initial Capital: ${initial_capital:,.2f}")
    logger.info(f"Symbols: {', '.join(symbols)}")
    
    results = {}
    
    for symbol in symbols:
        try:
            logger.info(f"Running backtest for {symbol}...")
            result = backtester.run_backtest(symbol, start_date, end_date, initial_capital)
            results[symbol] = result
            
            # Print summary
            print(f"\n{backtester.generate_report(symbol)}")
            
        except Exception as e:
            log_error_with_context(e, "Backtesting", symbol)
    
    return results

def print_banner():
    """Print startup banner"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                   ICT TRADING BOT                         ║
    ║                                                           ║
    ║  Interactive Brokers Automated Trading System            ║
    ║  Strategy: BOS/CHoCH + Fair Value Gap Retest             ║
    ║  Timeframes: 1H (bias) + 5M (setup) + 1M (entry)        ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)

async def main():
    """Main entry point"""
    print_banner()
    
    if len(sys.argv) > 1 and sys.argv[1] == 'backtest':
        # Run backtest mode
        await run_backtest(settings.symbols)
    else:
        # Run live/paper trading mode
        bot = TradingBot()
        await bot.start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Program interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
