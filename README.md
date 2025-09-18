# ICT Trading Bot for Interactive Brokers

A fully automated trading bot implementing ICT (Inner Circle Trader) methodology for futures trading on Interactive Brokers. The bot uses Break of Structure (BOS), Change of Character (CHoCH), and Fair Value Gap (FVG) concepts across multiple timeframes.

## 🚀 Features

- **Multi-timeframe Analysis**: 1H for bias, 5M for setups, 1M for entries
- **ICT Strategy Implementation**: BOS/CHoCH detection and FVG retest strategy
- **Automated Risk Management**: Position sizing based on account risk percentage
- **Real-time Data Processing**: Live market data integration with IBKR API
- **Comprehensive Backtesting**: Historical strategy validation with performance metrics
- **Paper & Live Trading**: Safe testing environment and live execution
- **Advanced Logging**: Structured logging with trade tracking and performance monitoring

## 📋 Requirements

- Python 3.8+
- Interactive Brokers account (paper or live)
- TWS (Trader Workstation) or IB Gateway
- Required Python packages (see `requirements.txt`)

## 🛠 Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd ibkr_bot
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp env_example.txt .env
   # Edit .env with your IBKR credentials and preferences
   ```

4. **Set up Interactive Brokers**:
   - Install TWS or IB Gateway
   - Enable API connections in TWS/Gateway settings
   - Configure the correct port (7497 for TWS, 4002 for Gateway paper, 4001 for Gateway live)

## ⚙️ Configuration

Edit the `.env` file with your settings:

```bash
# IBKR Connection
IB_HOST=127.0.0.1
IB_PORT=7497  # 7497 for TWS, 4002 for Gateway paper, 4001 for Gateway live
IB_CLIENT_ID=1
IB_ACCOUNT=DU123456  # Your IBKR account number

# Trading Settings
TRADE_LIVE=false  # Set to true for live trading (USE WITH CAUTION)
SYMBOLS=MYM1!,MNQ1!  # Futures symbols to trade
POSITION_SIZE=1  # Base position size
MAX_DAILY_TRADES=5  # Maximum trades per day per symbol
RISK_PERCENT=0.02  # Risk 2% of account per trade
```

## 🎯 Strategy Overview

### ICT Methodology Implementation

1. **Higher Timeframe Bias (1H)**:
   - Identifies overall market direction using swing highs/lows
   - Detects BOS (trend continuation) and CHoCH (trend reversal)
   - Provides directional bias for trade entries

2. **Setup Identification (5M)**:
   - Locates Fair Value Gaps (FVGs) for potential retest zones
   - Validates FVGs based on gap size and market structure
   - Filters setups aligned with higher timeframe bias

3. **Entry Execution (1M)**:
   - Confirms entry signals with lower timeframe structure
   - Executes trades at FVG retest levels
   - Implements strict risk management with 1:2+ risk/reward ratios

### Risk Management

- **Position Sizing**: Calculated based on account balance and risk percentage
- **Stop Losses**: Set below/above FVG zones with buffer
- **Take Profits**: Minimum 1:2 risk/reward ratio
- **Daily Limits**: Maximum number of trades per symbol per day
- **Time-based Exits**: Positions closed if held beyond maximum duration

## 🚀 Usage

### Running the Bot (Paper Trading)

```bash
python main.py
```

### Running Backtests

```bash
python main.py backtest
```

### Live Trading (USE WITH EXTREME CAUTION)

1. Set `TRADE_LIVE=true` in your `.env` file
2. Ensure you have sufficient funds and understand the risks
3. Start with small position sizes
4. Monitor the bot closely

```bash
python main.py
```

## 📊 Backtesting

The bot includes a comprehensive backtesting framework:

- **Historical Data**: Generates realistic OHLCV data for testing
- **Strategy Validation**: Tests ICT concepts on historical data
- **Performance Metrics**: Win rate, profit factor, Sharpe ratio, max drawdown
- **Trade Analysis**: Detailed trade-by-trade breakdown
- **Equity Curve**: Visual representation of strategy performance

### Sample Backtest Output

```
BACKTEST REPORT - MYM1!
==================================================

Period: 2024-01-01 to 2024-12-31
Initial Capital: $100,000.00
Final Capital: $115,230.00

PERFORMANCE METRICS:
Total Return: 15.23%
Total P&L: $15,230.00
Max Drawdown: 8.45%
Sharpe Ratio: 1.34

TRADE STATISTICS:
Total Trades: 127
Winning Trades: 78
Losing Trades: 49
Win Rate: 61.4%
Profit Factor: 1.67
```

## 📁 Project Structure

```
ibkr_bot/
├── main.py                 # Main bot orchestrator
├── config.py              # Configuration management
├── ibkr_connection.py     # IBKR API connection handler
├── data_handler.py        # Multi-timeframe data management
├── ict_strategy.py        # ICT strategy implementation
├── trading_engine.py      # Trade execution and management
├── backtester.py          # Backtesting framework
├── logger_config.py       # Logging configuration
├── requirements.txt       # Python dependencies
├── env_example.txt        # Environment variables template
└── README.md             # This file
```

## 🔍 Key Components

### ICT Strategy (`ict_strategy.py`)
- **BOS/CHoCH Detection**: Identifies market structure changes
- **FVG Identification**: Locates fair value gaps for retest opportunities
- **Multi-timeframe Analysis**: Synchronizes signals across timeframes
- **Signal Validation**: Ensures high-probability setups

### Trading Engine (`trading_engine.py`)
- **Order Management**: Handles entry, stop loss, and take profit orders
- **Position Monitoring**: Tracks active positions and P&L
- **Risk Management**: Enforces position sizing and daily limits
- **Performance Tracking**: Monitors trading statistics

### Data Handler (`data_handler.py`)
- **Real-time Data**: Processes live market data from IBKR
- **Historical Data**: Manages multi-timeframe historical data
- **Technical Analysis**: Calculates swing points and market structure
- **Data Synchronization**: Aligns data across different timeframes

## 📈 Performance Monitoring

The bot provides comprehensive logging and monitoring:

- **Trade Logs**: Detailed record of all trades and signals
- **Performance Stats**: Real-time account and strategy metrics
- **Error Tracking**: Comprehensive error logging and handling
- **Market Data Logs**: Data feed status and updates

### Log Files

- `trading_bot.log`: Main application log
- `trades.log`: Trade-specific events only
- `errors.log`: Error events only

## ⚠️ Important Warnings

1. **Live Trading Risk**: This bot can place real trades with real money. Always test thoroughly in paper trading mode first.

2. **Market Risk**: Futures trading involves substantial risk of loss. Only trade with money you can afford to lose.

3. **Strategy Risk**: Past performance does not guarantee future results. The ICT strategy may not work in all market conditions.

4. **Technical Risk**: API connections can fail, causing missed trades or positions. Always monitor the bot when running.

5. **Regulatory Risk**: Ensure compliance with your local trading regulations.

## 🛠 Customization

### Adding New Symbols

Edit the `SYMBOLS` setting in your `.env` file:
```bash
SYMBOLS=MYM1!,MNQ1!,MES1!  # Add MES1! (S&P 500 E-mini)
```

### Adjusting Strategy Parameters

Modify settings in `config.py`:
```python
# ICT Strategy Parameters
fvg_min_size: float = 0.0001  # Minimum FVG size
swing_lookback: int = 20      # Swing high/low lookback
trend_lookback: int = 100     # Trend determination period
```

### Risk Management Tuning

Adjust risk parameters in `.env`:
```bash
RISK_PERCENT=0.01      # Risk 1% instead of 2%
MAX_DAILY_TRADES=3     # Reduce daily trade limit
POSITION_SIZE=2        # Increase base position size
```

## 🐛 Troubleshooting

### Common Issues

1. **Connection Errors**:
   - Ensure TWS/IB Gateway is running
   - Check port configuration
   - Verify API is enabled in TWS settings

2. **No Data Received**:
   - Check market hours
   - Verify symbol contracts
   - Ensure market data subscriptions

3. **No Trades Executed**:
   - Check strategy parameters
   - Verify account permissions
   - Review log files for signals

### Debug Mode

Enable debug logging by setting `LOG_LEVEL=DEBUG` in your `.env` file.

## 📞 Support

For issues and questions:
1. Check the log files for error messages
2. Review the troubleshooting section
3. Ensure all requirements are properly installed
4. Verify IBKR account and API settings

## 📜 License

This project is for educational and research purposes. Use at your own risk. The authors are not responsible for any financial losses incurred through the use of this software.

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## 📚 Resources

- [Interactive Brokers API Documentation](https://interactivebrokers.github.io/tws-api/)
- [ICT Trading Concepts](https://www.investopedia.com/articles/trading/technical/inner-circle-trader-methodology.asp)
- [ib-insync Documentation](https://ib-insync.readthedocs.io/)

---

**Disclaimer**: Trading futures involves substantial risk of loss and is not suitable for all investors. Past performance is not indicative of future results. This software is provided for educational purposes only.
