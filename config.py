import os
from typing import List
from pydantic import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # IBKR Configuration
    ib_host: str = os.getenv('IB_HOST', '127.0.0.1')
    ib_port: int = int(os.getenv('IB_PORT', '7497'))
    ib_client_id: int = int(os.getenv('IB_CLIENT_ID', '1'))
    ib_account: str = os.getenv('IB_ACCOUNT', 'DU123456')
    
    # Trading Configuration
    trade_live: bool = os.getenv('TRADE_LIVE', 'false').lower() == 'true'
    symbols: List[str] = os.getenv('SYMBOLS', 'MYM1!,MNQ1!').split(',')
    position_size: int = int(os.getenv('POSITION_SIZE', '1'))
    max_daily_trades: int = int(os.getenv('MAX_DAILY_TRADES', '5'))
    risk_percent: float = float(os.getenv('RISK_PERCENT', '0.02'))
    
    # Logging
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    log_file: str = os.getenv('LOG_FILE', 'trading_bot.log')
    
    # Backtesting
    backtest_start_date: str = os.getenv('BACKTEST_START_DATE', '2024-01-01')
    backtest_end_date: str = os.getenv('BACKTEST_END_DATE', '2024-12-31')
    initial_capital: float = float(os.getenv('INITIAL_CAPITAL', '100000'))
    
    # ICT Strategy Parameters
    fvg_min_size: float = 0.0001  # Minimum FVG size in points
    swing_lookback: int = 20  # Lookback period for swing highs/lows
    trend_lookback: int = 100  # Lookback period for trend determination
    
    class Config:
        case_sensitive = False

settings = Settings()
