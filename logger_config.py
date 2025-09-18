import sys
from loguru import logger
from config import settings
from datetime import datetime
import os

def setup_logging():
    """Configure logging for the trading bot"""
    
    # Remove default logger
    logger.remove()
    
    # Console logging with colors
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level,
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # File logging with rotation
    logger.add(
        settings.log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=settings.log_level,
        rotation="100 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True
    )
    
    # Separate file for trades only
    logger.add(
        "trades.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
        level="INFO",
        rotation="10 MB",
        retention="90 days",
        filter=lambda record: "TRADE" in record["message"]
    )
    
    # Error-only log file
    logger.add(
        "errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="50 MB",
        retention="60 days"
    )
    
    logger.info("Logging system initialized")

def log_trade_signal(signal: dict):
    """Log trade signal with structured format"""
    logger.info(f"TRADE SIGNAL | {signal['symbol']} | {signal['action']} | Entry: {signal['entry_price']:.2f} | SL: {signal['stop_loss']:.2f} | TP: {signal['take_profit']:.2f} | Setup: {signal.get('setup_type', 'unknown')} | Confidence: {signal.get('confidence', 0):.2f}")

def log_trade_execution(symbol: str, action: str, quantity: int, price: float, order_id: str):
    """Log trade execution"""
    logger.info(f"TRADE EXECUTED | {symbol} | {action} {quantity} @ {price:.2f} | Order ID: {order_id}")

def log_trade_exit(symbol: str, entry_price: float, exit_price: float, pnl: float, reason: str):
    """Log trade exit"""
    logger.info(f"TRADE CLOSED | {symbol} | Entry: {entry_price:.2f} | Exit: {exit_price:.2f} | P&L: {pnl:.2f} | Reason: {reason}")

def log_performance_update(stats: dict):
    """Log performance statistics"""
    logger.info(f"PERFORMANCE | Balance: ${stats.get('account_balance', 0):,.2f} | Active Positions: {stats.get('active_positions', 0)} | Daily Trades: {stats.get('daily_trades', {})}")

def log_error_with_context(error: Exception, context: str, symbol: str = None):
    """Log error with additional context"""
    error_msg = f"ERROR | Context: {context}"
    if symbol:
        error_msg += f" | Symbol: {symbol}"
    error_msg += f" | Error: {str(error)}"
    logger.error(error_msg)

def log_market_data_update(symbol: str, timeframe: str, bars_count: int):
    """Log market data updates"""
    logger.debug(f"DATA UPDATE | {symbol} | {timeframe} | {bars_count} bars")

def log_strategy_analysis(symbol: str, analysis: dict):
    """Log strategy analysis results"""
    bias = analysis.get('overall_bias', 'neutral')
    fvgs = len(analysis.get('m5_fvgs', []))
    setup = analysis.get('trade_setup', {}).get('type', 'none')
    
    logger.debug(f"STRATEGY ANALYSIS | {symbol} | Bias: {bias} | FVGs: {fvgs} | Setup: {setup}")

def log_connection_status(status: str, details: str = ""):
    """Log connection status changes"""
    logger.info(f"CONNECTION | Status: {status} | {details}")

def log_backtest_results(symbol: str, results: dict):
    """Log backtest results summary"""
    logger.info(f"BACKTEST | {symbol} | Trades: {results.get('total_trades', 0)} | Win Rate: {results.get('win_rate', 0):.1%} | Return: {results.get('total_return', 0):.2%} | Max DD: {results.get('max_drawdown', 0):.2%}")

# Initialize logging when module is imported
setup_logging()
