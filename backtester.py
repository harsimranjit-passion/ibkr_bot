import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from loguru import logger
from ict_strategy import ICTStrategy
from config import settings

class Backtester:
    """Backtesting framework for ICT strategy"""
    
    def __init__(self):
        self.results: Dict[str, any] = {}
        self.trades: List[Dict] = []
        self.equity_curve: pd.DataFrame = pd.DataFrame()
        self.strategy = ICTStrategy()
        
    def load_historical_data(self, symbol: str, timeframes: List[str], start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """Load historical data for backtesting (mock implementation)"""
        logger.info(f"Loading historical data for {symbol} from {start_date} to {end_date}")
        
        # In a real implementation, you would load actual historical data
        # For this MVP, we'll generate sample data
        data = {}
        
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        
        for tf in timeframes:
            # Generate sample OHLCV data
            if tf == '1H':
                freq = '1H'
                periods = int((end - start).total_seconds() / 3600)
            elif tf == '5M':
                freq = '5T'
                periods = int((end - start).total_seconds() / 300)
            else:  # 1M
                freq = '1T'
                periods = min(int((end - start).total_seconds() / 60), 10000)  # Limit 1M data
            
            dates = pd.date_range(start=start, periods=periods, freq=freq)
            
            # Generate realistic price data
            np.random.seed(42)  # For reproducible results
            
            base_price = 4000 if symbol.startswith('MYM') else 15000  # MYM vs MNQ base prices
            returns = np.random.normal(0, 0.001, len(dates))  # Small random returns
            
            prices = [base_price]
            for ret in returns[1:]:
                prices.append(prices[-1] * (1 + ret))
            
            # Create OHLC data
            df_data = []
            for i, (date, price) in enumerate(zip(dates, prices)):
                volatility = np.random.uniform(0.0005, 0.002)
                high = price * (1 + volatility)
                low = price * (1 - volatility)
                open_price = prices[i-1] if i > 0 else price
                close_price = price
                volume = np.random.randint(100, 1000)
                
                df_data.append({
                    'open': open_price,
                    'high': high,
                    'low': low,
                    'close': close_price,
                    'volume': volume
                })
            
            df = pd.DataFrame(df_data, index=dates)
            data[tf] = df
            
            logger.info(f"Generated {len(df)} bars for {symbol} {tf}")
        
        return data
    
    def run_backtest(self, symbol: str, start_date: str, end_date: str, initial_capital: float = 100000) -> Dict[str, any]:
        """Run backtest for a symbol"""
        logger.info(f"Starting backtest for {symbol}: {start_date} to {end_date}")
        
        # Load historical data
        timeframes = ['1H', '5M', '1M']
        historical_data = self.load_historical_data(symbol, timeframes, start_date, end_date)
        
        # Initialize backtest state
        capital = initial_capital
        position = None
        trades = []
        equity_curve = []
        
        # Get 1M data for main loop (finest granularity)
        m1_data = historical_data['1M']
        
        # Simulate trading on each 1M bar
        for i in range(100, len(m1_data)):  # Start after 100 bars for indicators
            current_time = m1_data.index[i]
            current_price = m1_data.iloc[i]['close']
            
            # Create mock data handler with historical data up to current point
            mock_data = self._create_mock_data_slice(historical_data, i)
            
            # Check for exit conditions first
            if position:
                exit_signal = self._check_exit_conditions(position, current_price, current_time)
                if exit_signal:
                    # Close position
                    pnl = self._calculate_pnl(position, current_price)
                    capital += pnl
                    
                    trade_result = {
                        'symbol': symbol,
                        'entry_time': position['entry_time'],
                        'exit_time': current_time,
                        'entry_price': position['entry_price'],
                        'exit_price': current_price,
                        'quantity': position['quantity'],
                        'action': position['action'],
                        'pnl': pnl,
                        'exit_reason': exit_signal['reason'],
                        'capital_after': capital
                    }
                    
                    trades.append(trade_result)
                    position = None
                    
                    logger.debug(f"Closed position: {trade_result['pnl']:.2f} PnL")
            
            # Look for new entry signals if no position
            if not position:
                signal = self._generate_backtest_signal(mock_data, symbol, current_time, current_price)
                
                if signal and self._validate_backtest_signal(signal):
                    # Calculate position size
                    position_size = self._calculate_position_size(signal, capital)
                    
                    if position_size > 0:
                        position = {
                            'symbol': symbol,
                            'action': signal['action'],
                            'entry_time': current_time,
                            'entry_price': current_price,
                            'stop_loss': signal['stop_loss'],
                            'take_profit': signal['take_profit'],
                            'quantity': position_size,
                            'signal': signal
                        }
                        
                        logger.debug(f"Opened position: {signal['action']} at {current_price}")
            
            # Record equity curve
            equity_curve.append({
                'timestamp': current_time,
                'capital': capital,
                'drawdown': 0  # Will calculate later
            })
        
        # Close any remaining position
        if position:
            final_price = m1_data.iloc[-1]['close']
            pnl = self._calculate_pnl(position, final_price)
            capital += pnl
            
            trades.append({
                'symbol': symbol,
                'entry_time': position['entry_time'],
                'exit_time': m1_data.index[-1],
                'entry_price': position['entry_price'],
                'exit_price': final_price,
                'quantity': position['quantity'],
                'action': position['action'],
                'pnl': pnl,
                'exit_reason': 'backtest_end',
                'capital_after': capital
            })
        
        # Calculate performance metrics
        results = self._calculate_performance_metrics(trades, initial_capital, capital)
        results['symbol'] = symbol
        results['start_date'] = start_date
        results['end_date'] = end_date
        results['trades'] = trades
        results['equity_curve'] = pd.DataFrame(equity_curve)
        
        self.results[symbol] = results
        self.trades.extend(trades)
        
        logger.info(f"Backtest completed for {symbol}: {len(trades)} trades, {results['total_return']:.2%} return")
        
        return results
    
    def _create_mock_data_slice(self, historical_data: Dict[str, pd.DataFrame], current_index: int) -> Dict[str, pd.DataFrame]:
        """Create a slice of historical data up to current point"""
        mock_data = {}
        
        for tf, df in historical_data.items():
            if tf == '1M':
                mock_data[tf] = df.iloc[:current_index+1]
            elif tf == '5M':
                # Map 1M index to 5M index (approximate)
                m5_index = min(current_index // 5, len(df) - 1)
                mock_data[tf] = df.iloc[:m5_index+1]
            elif tf == '1H':
                # Map 1M index to 1H index (approximate)
                h1_index = min(current_index // 60, len(df) - 1)
                mock_data[tf] = df.iloc[:h1_index+1]
        
        return mock_data
    
    def _generate_backtest_signal(self, mock_data: Dict[str, pd.DataFrame], symbol: str, timestamp: datetime, price: float) -> Optional[Dict]:
        """Generate trading signal for backtesting"""
        # Simplified signal generation for backtesting
        # In practice, you'd integrate with your actual strategy
        
        h1_df = mock_data.get('1H', pd.DataFrame())
        m5_df = mock_data.get('5M', pd.DataFrame())
        m1_df = mock_data.get('1M', pd.DataFrame())
        
        if h1_df.empty or m5_df.empty or m1_df.empty:
            return None
        
        if len(h1_df) < 20 or len(m5_df) < 20 or len(m1_df) < 20:
            return None
        
        # Simple trend following signal based on moving averages
        h1_ma_fast = h1_df['close'].rolling(10).mean().iloc[-1]
        h1_ma_slow = h1_df['close'].rolling(20).mean().iloc[-1]
        
        m5_ma_fast = m5_df['close'].rolling(5).mean().iloc[-1]
        m5_ma_slow = m5_df['close'].rolling(10).mean().iloc[-1]
        
        # Mock FVG detection (simplified)
        fvg_signal = self._detect_simple_fvg(m5_df)
        
        # Generate signal
        if h1_ma_fast > h1_ma_slow and m5_ma_fast > m5_ma_slow and fvg_signal == 'bullish':
            # Bullish signal
            entry_price = price
            stop_loss = price * 0.995  # 0.5% stop loss
            take_profit = price * 1.01  # 1% take profit
            
            return {
                'symbol': symbol,
                'timestamp': timestamp,
                'action': 'BUY',
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'confidence': 0.7,
                'setup_type': 'trend_fvg'
            }
        
        elif h1_ma_fast < h1_ma_slow and m5_ma_fast < m5_ma_slow and fvg_signal == 'bearish':
            # Bearish signal
            entry_price = price
            stop_loss = price * 1.005  # 0.5% stop loss
            take_profit = price * 0.99  # 1% take profit
            
            return {
                'symbol': symbol,
                'timestamp': timestamp,
                'action': 'SELL',
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'confidence': 0.7,
                'setup_type': 'trend_fvg'
            }
        
        return None
    
    def _detect_simple_fvg(self, df: pd.DataFrame) -> Optional[str]:
        """Simple FVG detection for backtesting"""
        if len(df) < 3:
            return None
        
        # Look at last 3 bars
        bars = df.tail(3)
        
        # Bullish FVG: gap up
        if bars.iloc[0]['high'] < bars.iloc[2]['low']:
            return 'bullish'
        
        # Bearish FVG: gap down
        elif bars.iloc[0]['low'] > bars.iloc[2]['high']:
            return 'bearish'
        
        return None
    
    def _check_exit_conditions(self, position: Dict, current_price: float, current_time: datetime) -> Optional[Dict]:
        """Check if position should be exited"""
        entry_price = position['entry_price']
        stop_loss = position['stop_loss']
        take_profit = position['take_profit']
        action = position['action']
        
        # Stop loss hit
        if action == 'BUY' and current_price <= stop_loss:
            return {'reason': 'stop_loss'}
        elif action == 'SELL' and current_price >= stop_loss:
            return {'reason': 'stop_loss'}
        
        # Take profit hit
        if action == 'BUY' and current_price >= take_profit:
            return {'reason': 'take_profit'}
        elif action == 'SELL' and current_price <= take_profit:
            return {'reason': 'take_profit'}
        
        # Time-based exit (hold for max 4 hours)
        if current_time - position['entry_time'] > timedelta(hours=4):
            return {'reason': 'time_exit'}
        
        return None
    
    def _calculate_pnl(self, position: Dict, exit_price: float) -> float:
        """Calculate P&L for a position"""
        entry_price = position['entry_price']
        quantity = position['quantity']
        action = position['action']
        
        if action == 'BUY':
            return (exit_price - entry_price) * quantity
        else:  # SELL
            return (entry_price - exit_price) * quantity
    
    def _validate_backtest_signal(self, signal: Dict) -> bool:
        """Validate signal for backtesting"""
        if not signal:
            return False
        
        # Check minimum confidence
        if signal.get('confidence', 0) < 0.6:
            return False
        
        # Check risk-reward ratio
        entry = signal['entry_price']
        stop_loss = signal['stop_loss']
        take_profit = signal['take_profit']
        
        risk = abs(entry - stop_loss)
        reward = abs(take_profit - entry)
        
        if risk <= 0 or reward / risk < 1.5:
            return False
        
        return True
    
    def _calculate_position_size(self, signal: Dict, capital: float) -> int:
        """Calculate position size for backtesting"""
        risk_amount = capital * settings.risk_percent
        entry_price = signal['entry_price']
        stop_loss = signal['stop_loss']
        
        risk_per_contract = abs(entry_price - stop_loss)
        
        if risk_per_contract <= 0:
            return 0
        
        position_size = int(risk_amount / risk_per_contract)
        return max(1, min(position_size, 10))  # Min 1, max 10 contracts
    
    def _calculate_performance_metrics(self, trades: List[Dict], initial_capital: float, final_capital: float) -> Dict[str, any]:
        """Calculate comprehensive performance metrics"""
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_return': 0,
                'max_drawdown': 0,
                'sharpe_ratio': 0,
                'profit_factor': 0
            }
        
        trade_df = pd.DataFrame(trades)
        
        # Basic metrics
        total_trades = len(trades)
        winning_trades = len(trade_df[trade_df['pnl'] > 0])
        losing_trades = len(trade_df[trade_df['pnl'] < 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # Returns
        total_return = (final_capital - initial_capital) / initial_capital
        
        # P&L statistics
        total_pnl = trade_df['pnl'].sum()
        avg_win = trade_df[trade_df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = trade_df[trade_df['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
        
        # Profit factor
        gross_profit = trade_df[trade_df['pnl'] > 0]['pnl'].sum()
        gross_loss = abs(trade_df[trade_df['pnl'] < 0]['pnl'].sum())
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Drawdown calculation (simplified)
        equity_curve = trade_df['capital_after'].values
        running_max = np.maximum.accumulate(np.concatenate([[initial_capital], equity_curve]))
        drawdown = (running_max - np.concatenate([[initial_capital], equity_curve])) / running_max
        max_drawdown = np.max(drawdown)
        
        # Sharpe ratio (simplified, assuming daily returns)
        returns = trade_df['pnl'] / initial_capital
        sharpe_ratio = returns.mean() / returns.std() if returns.std() > 0 else 0
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_return': total_return,
            'total_pnl': total_pnl,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'initial_capital': initial_capital,
            'final_capital': final_capital
        }
    
    def generate_report(self, symbol: str) -> str:
        """Generate backtest report"""
        if symbol not in self.results:
            return f"No backtest results found for {symbol}"
        
        results = self.results[symbol]
        
        report = f"""
BACKTEST REPORT - {symbol}
{'='*50}

Period: {results['start_date']} to {results['end_date']}
Initial Capital: ${results['initial_capital']:,.2f}
Final Capital: ${results['final_capital']:,.2f}

PERFORMANCE METRICS:
Total Return: {results['total_return']:.2%}
Total P&L: ${results['total_pnl']:,.2f}
Max Drawdown: {results['max_drawdown']:.2%}
Sharpe Ratio: {results['sharpe_ratio']:.2f}

TRADE STATISTICS:
Total Trades: {results['total_trades']}
Winning Trades: {results['winning_trades']}
Losing Trades: {results['losing_trades']}
Win Rate: {results['win_rate']:.1%}
Profit Factor: {results['profit_factor']:.2f}

Average Win: ${results['avg_win']:,.2f}
Average Loss: ${results['avg_loss']:,.2f}

RECENT TRADES:
"""
        
        # Add last 5 trades
        recent_trades = results['trades'][-5:] if results['trades'] else []
        for trade in recent_trades:
            report += f"{trade['entry_time'].strftime('%Y-%m-%d %H:%M')} | "
            report += f"{trade['action']} | "
            report += f"Entry: ${trade['entry_price']:.2f} | "
            report += f"Exit: ${trade['exit_price']:.2f} | "
            report += f"P&L: ${trade['pnl']:,.2f} | "
            report += f"{trade['exit_reason']}\n"
        
        return report
    
    def create_equity_curve_chart(self, symbol: str) -> Optional[go.Figure]:
        """Create equity curve chart"""
        if symbol not in self.results:
            return None
        
        equity_df = self.results[symbol]['equity_curve']
        if equity_df.empty:
            return None
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=equity_df['timestamp'],
            y=equity_df['capital'],
            mode='lines',
            name='Equity Curve',
            line=dict(color='blue', width=2)
        ))
        
        fig.update_layout(
            title=f'Equity Curve - {symbol}',
            xaxis_title='Date',
            yaxis_title='Capital ($)',
            hovermode='x unified'
        )
        
        return fig

# Global instance
backtester = Backtester()
