# ICT Trading Bot Setup Guide

This guide will walk you through setting up the ICT Trading Bot for Interactive Brokers step by step.

## Prerequisites

- Windows 10/11, macOS, or Linux
- Python 3.8 or higher
- Interactive Brokers account (paper or live)
- Basic knowledge of command line/terminal

## Step 1: Interactive Brokers Setup

### 1.1 Download and Install TWS or IB Gateway

Choose one of the following:

**Option A: Trader Workstation (TWS)**
- Download from: https://www.interactivebrokers.com/en/index.php?f=14099
- Install the application
- Default API port: 7497

**Option B: IB Gateway (Recommended for automated trading)**
- Download from: https://www.interactivebrokers.com/en/index.php?f=16457
- Lighter weight, designed for API connections
- Paper trading port: 4002
- Live trading port: 4001

### 1.2 Enable API Access

1. **Open TWS/IB Gateway**
2. **Go to File → Global Configuration → API → Settings**
3. **Check the following boxes**:
   - ✅ Enable ActiveX and Socket Clients
   - ✅ Allow connections from localhost only (for security)
   - ✅ Read-Only API (uncheck for live trading)
4. **Set Socket port**: 
   - TWS: 7497
   - IB Gateway Paper: 4002
   - IB Gateway Live: 4001
5. **Click OK and restart TWS/Gateway**

### 1.3 Paper Trading Account Setup

1. **Log into Account Management**: https://www.interactivebrokers.com/portal
2. **Navigate to Settings → Paper Trading**
3. **Reset your paper account** if needed (gives you fresh virtual money)
4. **Note your paper account number** (starts with 'DU')

## Step 2: Python Environment Setup

### 2.1 Install Python

**Windows**:
```bash
# Download from python.org or use Microsoft Store
# Ensure Python is added to PATH
python --version  # Should show 3.8+
```

**macOS**:
```bash
# Using Homebrew (recommended)
brew install python@3.9
python3 --version
```

**Linux (Ubuntu/Debian)**:
```bash
sudo apt update
sudo apt install python3 python3-pip
python3 --version
```

### 2.2 Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv trading_bot_env

# Activate it
# Windows:
trading_bot_env\Scripts\activate
# macOS/Linux:
source trading_bot_env/bin/activate

# Your prompt should now show (trading_bot_env)
```

## Step 3: Bot Installation

### 3.1 Download the Bot Files

Extract all the Python files to a folder, e.g., `D:\trading_bot\` or `~/trading_bot/`

### 3.2 Install Dependencies

```bash
# Navigate to bot directory
cd D:\trading_bot  # Windows
# or
cd ~/trading_bot   # macOS/Linux

# Install required packages
pip install -r requirements.txt
```

### 3.3 Configure Environment Variables

1. **Copy the example file**:
   ```bash
   # Windows
   copy env_example.txt .env
   # macOS/Linux
   cp env_example.txt .env
   ```

2. **Edit the .env file** with your settings:
   ```bash
   # Use notepad, VS Code, or any text editor
   notepad .env  # Windows
   nano .env     # Linux
   open -e .env  # macOS
   ```

3. **Key settings to configure**:
   ```bash
   # IBKR Connection - MOST IMPORTANT
   IB_HOST=127.0.0.1
   IB_PORT=4002           # 4002 for Gateway paper, 7497 for TWS
   IB_CLIENT_ID=1         # Unique ID (1-32)
   IB_ACCOUNT=DU123456    # Your paper account number
   
   # Trading Settings
   TRADE_LIVE=false       # KEEP false for paper trading
   SYMBOLS=MYM1!,MNQ1!    # Dow Mini and Nasdaq Mini futures
   POSITION_SIZE=1        # Start with 1 contract
   RISK_PERCENT=0.02      # Risk 2% of account per trade
   ```

## Step 4: First Test Run

### 4.1 Start IB Gateway/TWS

1. **Launch IB Gateway or TWS**
2. **Login with your credentials**
3. **Ensure API is enabled** (you should see "API" in the status bar)

### 4.2 Test Connection

```bash
# Test the bot connection (dry run)
python -c "
import asyncio
from ibkr_connection import ibkr

async def test():
    connected = await ibkr.connect()
    print(f'Connection successful: {connected}')
    if connected:
        await ibkr.disconnect()

asyncio.run(test())
"
```

If successful, you should see: `Connection successful: True`

### 4.3 Run Backtest

```bash
# Run a backtest to verify everything works
python main.py backtest
```

This should generate sample data and show backtest results.

### 4.4 Run Paper Trading

```bash
# Start the bot in paper trading mode
python main.py
```

You should see the bot banner and connection messages.

## Step 5: Monitoring and Validation

### 5.1 Check Log Files

The bot creates several log files:
- `trading_bot.log` - Main application log
- `trades.log` - Trade-specific events
- `errors.log` - Error messages only

```bash
# Monitor logs in real-time (Linux/macOS)
tail -f trading_bot.log

# Windows (PowerShell)
Get-Content trading_bot.log -Wait
```

### 5.2 Verify Paper Trading

1. **Check TWS/Gateway** for any orders placed
2. **Monitor account balance** changes
3. **Review trade logs** for signals and executions

### 5.3 Performance Monitoring

The bot logs performance stats every minute:
```
2024-01-15 10:30:00 | INFO | PERFORMANCE | Balance: $100,000.00 | Active Positions: 0 | Daily Trades: {}
```

## Step 6: Going Live (Advanced Users Only)

⚠️ **WARNING**: Live trading involves real money. Only proceed if you:
- Have thoroughly tested in paper trading
- Understand the risks involved
- Have sufficient capital
- Are comfortable with potential losses

### 6.1 Live Trading Setup

1. **Fund your live account** with appropriate capital
2. **Change IB Gateway port** to 4001 (live)
3. **Update .env file**:
   ```bash
   IB_PORT=4001          # Live trading port
   TRADE_LIVE=true       # Enable live trading
   IB_ACCOUNT=U123456    # Your live account number (starts with U)
   ```
4. **Start with small position sizes**
5. **Monitor closely**

## Troubleshooting

### Common Issues and Solutions

#### 1. Connection Failed
**Error**: `Failed to connect to IBKR`

**Solutions**:
- Ensure TWS/Gateway is running
- Check port number in .env matches TWS/Gateway
- Verify API is enabled
- Try different CLIENT_ID (1-32)
- Restart TWS/Gateway

#### 2. No Market Data
**Error**: `No historical data received`

**Solutions**:
- Check market hours (futures trade nearly 24/5)
- Verify market data subscriptions in your IBKR account
- Ensure symbols are correct (MYM1!, MNQ1!)
- Check account permissions for futures

#### 3. Orders Rejected
**Error**: Orders not executing

**Solutions**:
- Verify account has trading permissions for futures
- Check position size vs account balance
- Ensure paper trading is enabled for paper accounts
- Review order types and parameters

#### 4. Python Import Errors
**Error**: `ModuleNotFoundError`

**Solutions**:
- Ensure virtual environment is activated
- Run `pip install -r requirements.txt` again
- Check Python version compatibility

#### 5. Permission Denied
**Error**: File permission issues

**Solutions**:
- Run terminal/command prompt as administrator (Windows)
- Check file permissions (Linux/macOS)
- Ensure antivirus isn't blocking files

### Debug Mode

Enable detailed logging:
```bash
# Edit .env file
LOG_LEVEL=DEBUG
```

This will show much more detailed information in the logs.

### Getting Help

1. **Check log files** first - they usually contain the error details
2. **Review this setup guide** for missed steps
3. **Verify all prerequisites** are met
4. **Test individual components** (connection, data, etc.)

## Security Best Practices

1. **Never share your .env file** - it contains sensitive credentials
2. **Use paper trading first** - always test before going live
3. **Limit API access** to localhost only
4. **Monitor your accounts** regularly
5. **Start with small position sizes**
6. **Have stop-loss mechanisms** in place

## Performance Optimization

1. **Run on a dedicated machine** or VPS for stability
2. **Ensure stable internet connection**
3. **Monitor system resources** (CPU, memory)
4. **Keep TWS/Gateway running** continuously
5. **Regular log file cleanup** to save disk space

## Next Steps

Once you have the bot running successfully:

1. **Monitor performance** for several days in paper trading
2. **Adjust strategy parameters** based on results
3. **Backtest different time periods** for validation
4. **Consider additional risk management** features
5. **Scale position sizes** gradually if profitable

Remember: This bot is a tool to assist with trading, but you remain responsible for all trading decisions and outcomes. Always trade responsibly and within your risk tolerance.
