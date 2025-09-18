#!/usr/bin/env python3
"""
Standalone backtest runner for the ICT Trading Bot
Run this script to perform backtests without starting the live trading bot
"""

import asyncio
import sys
from datetime import datetime
from loguru import logger

from config import settings
from backtester import backtester
from logger_config import setup_logging, log_backtest_results

def print_backtest_banner():
    """Print backtest banner"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                   ICT BACKTEST RUNNER                     ║
    ║                                                           ║
    ║  Historical Strategy Validation                           ║
    ║  Strategy: BOS/CHoCH + Fair Value Gap Retest             ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)

async def run_comprehensive_backtest():
    """Run comprehensive backtest for all symbols"""
    print_backtest_banner()
    
    logger.info("Starting comprehensive backtest analysis")
    logger.info(f"Symbols: {', '.join(settings.symbols)}")
    logger.info(f"Period: {settings.backtest_start_date} to {settings.backtest_end_date}")
    logger.info(f"Initial Capital: ${settings.initial_capital:,.2f}")
    
    results = {}
    total_trades = 0
    total_pnl = 0
    
    for symbol in settings.symbols:
        try:
            logger.info(f"Running backtest for {symbol}...")
            result = backtester.run_backtest(
                symbol=symbol,
                start_date=settings.backtest_start_date,
                end_date=settings.backtest_end_date,
                initial_capital=settings.initial_capital
            )
            
            results[symbol] = result
            total_trades += result['total_trades']
            total_pnl += result['total_pnl']
            
            # Log individual results
            log_backtest_results(symbol, result)
            
            # Print detailed report
            print(f"\n{backtester.generate_report(symbol)}")
            
            # Create equity curve chart (optional)
            try:
                chart = backtester.create_equity_curve_chart(symbol)
                if chart:
                    chart.write_html(f"{symbol}_equity_curve.html")
                    logger.info(f"Equity curve saved to {symbol}_equity_curve.html")
            except Exception as e:
                logger.warning(f"Could not create chart for {symbol}: {e}")
                
        except Exception as e:
            logger.error(f"Error running backtest for {symbol}: {e}")
            continue
    
    # Print summary
    print_summary(results, total_trades, total_pnl)
    
    return results

def print_summary(results, total_trades, total_pnl):
    """Print backtest summary across all symbols"""
    print("\n" + "="*70)
    print("COMPREHENSIVE BACKTEST SUMMARY")
    print("="*70)
    
    if not results:
        print("No successful backtests completed.")
        return
    
    # Calculate aggregate metrics
    total_symbols = len(results)
    avg_win_rate = sum(r['win_rate'] for r in results.values()) / total_symbols
    avg_return = sum(r['total_return'] for r in results.values()) / total_symbols
    avg_max_dd = sum(r['max_drawdown'] for r in results.values()) / total_symbols
    avg_sharpe = sum(r['sharpe_ratio'] for r in results.values()) / total_symbols
    avg_profit_factor = sum(r['profit_factor'] for r in results.values()) / total_symbols
    
    print(f"Symbols Tested: {total_symbols}")
    print(f"Total Trades: {total_trades}")
    print(f"Total P&L: ${total_pnl:,.2f}")
    print(f"Average Win Rate: {avg_win_rate:.1%}")
    print(f"Average Return: {avg_return:.2%}")
    print(f"Average Max Drawdown: {avg_max_dd:.2%}")
    print(f"Average Sharpe Ratio: {avg_sharpe:.2f}")
    print(f"Average Profit Factor: {avg_profit_factor:.2f}")
    
    print("\nPER-SYMBOL BREAKDOWN:")
    print("-" * 70)
    print(f"{'Symbol':<10} {'Trades':<8} {'Win Rate':<10} {'Return':<10} {'Max DD':<10} {'Sharpe':<8}")
    print("-" * 70)
    
    for symbol, result in results.items():
        print(f"{symbol:<10} {result['total_trades']:<8} {result['win_rate']:<9.1%} {result['total_return']:<9.2%} {result['max_drawdown']:<9.2%} {result['sharpe_ratio']:<7.2f}")
    
    # Best and worst performers
    if len(results) > 1:
        best_symbol = max(results.keys(), key=lambda s: results[s]['total_return'])
        worst_symbol = min(results.keys(), key=lambda s: results[s]['total_return'])
        
        print(f"\nBest Performer: {best_symbol} ({results[best_symbol]['total_return']:.2%})")
        print(f"Worst Performer: {worst_symbol} ({results[worst_symbol]['total_return']:.2%})")
    
    print("\n" + "="*70)

def run_single_symbol_backtest(symbol: str):
    """Run backtest for a single symbol"""
    print_backtest_banner()
    
    logger.info(f"Running backtest for {symbol}")
    
    try:
        result = backtester.run_backtest(
            symbol=symbol,
            start_date=settings.backtest_start_date,
            end_date=settings.backtest_end_date,
            initial_capital=settings.initial_capital
        )
        
        log_backtest_results(symbol, result)
        print(f"\n{backtester.generate_report(symbol)}")
        
        # Create equity curve
        try:
            chart = backtester.create_equity_curve_chart(symbol)
            if chart:
                chart.write_html(f"{symbol}_equity_curve.html")
                logger.info(f"Equity curve saved to {symbol}_equity_curve.html")
        except Exception as e:
            logger.warning(f"Could not create chart: {e}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error running backtest for {symbol}: {e}")
        return None

def main():
    """Main entry point"""
    if len(sys.argv) > 2:
        # Run backtest for specific symbol
        symbol = sys.argv[2].upper()
        if not symbol.endswith('1!'):
            symbol += '1!'
        
        logger.info(f"Running backtest for specific symbol: {symbol}")
        asyncio.run(run_single_symbol_backtest(symbol))
    else:
        # Run comprehensive backtest
        asyncio.run(run_comprehensive_backtest())

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Backtest interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error in backtest: {e}")
        sys.exit(1)
