import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from loguru import logger
from ibkr_connection import ibkr

class MultiTimeframeDataHandler:
    """Handles multi-timeframe data synchronization and analysis"""
    
    def __init__(self):
        self.data: Dict[str, Dict[str, pd.DataFrame]] = {}
        self.timeframes = ['1H', '5M', '1M']
        self.sync_timestamps: Dict[str, datetime] = {}
        
    async def initialize_data(self, symbols: List[str], lookback_days: int = 30):
        """Initialize historical data for all symbols and timeframes"""
        logger.info(f"Initializing data for {len(symbols)} symbols, {lookback_days} days lookback")
        
        for symbol in symbols:
            self.data[symbol] = {}
            
            for timeframe in self.timeframes:
                # Calculate duration based on timeframe and lookback
                if timeframe == '1H':
                    duration = f"{lookback_days} D"
                elif timeframe == '5M':
                    duration = f"{min(lookback_days, 7)} D"  # Limit 5M data to 7 days
                else:  # 1M
                    duration = f"{min(lookback_days, 2)} D"  # Limit 1M data to 2 days
                
                df = await ibkr.get_historical_data(symbol, timeframe, duration)
                if not df.empty:
                    self.data[symbol][timeframe] = df
                    logger.info(f"Loaded {len(df)} bars for {symbol} {timeframe}")
                else:
                    logger.warning(f"No data loaded for {symbol} {timeframe}")
                    self.data[symbol][timeframe] = pd.DataFrame()
    
    def get_current_data(self, symbol: str, timeframe: str, lookback: int = 100) -> pd.DataFrame:
        """Get current data for analysis with specified lookback"""
        if symbol not in self.data or timeframe not in self.data[symbol]:
            logger.warning(f"No data available for {symbol} {timeframe}")
            return pd.DataFrame()
        
        df = self.data[symbol][timeframe]
        if df.empty:
            return df
        
        # Return last N bars
        return df.tail(lookback).copy()
    
    def update_realtime_data(self, symbol: str, bar_data: Dict):
        """Update data with new real-time bar"""
        timestamp = pd.to_datetime(bar_data['timestamp'])
        
        # Create new bar DataFrame
        new_bar = pd.DataFrame([{
            'open': bar_data['open'],
            'high': bar_data['high'],
            'low': bar_data['low'],
            'close': bar_data['close'],
            'volume': bar_data['volume']
        }], index=[timestamp])
        
        # Update 1M data (real-time bars are typically 5-second, aggregate to 1M)
        if symbol in self.data and '1M' in self.data[symbol]:
            # Simple aggregation - in production, you'd want more sophisticated aggregation
            self.data[symbol]['1M'] = pd.concat([self.data[symbol]['1M'], new_bar]).tail(1000)
        
        # Update sync timestamp
        self.sync_timestamps[symbol] = timestamp
        
        logger.debug(f"Updated real-time data for {symbol} at {timestamp}")
    
    def calculate_swing_points(self, df: pd.DataFrame, lookback: int = 20) -> Tuple[pd.Series, pd.Series]:
        """Calculate swing highs and lows"""
        if df.empty or len(df) < lookback * 2 + 1:
            return pd.Series(dtype=float), pd.Series(dtype=float)
        
        highs = df['high'].rolling(window=lookback*2+1, center=True).max()
        lows = df['low'].rolling(window=lookback*2+1, center=True).min()
        
        # Swing high: center bar is highest in window
        swing_highs = df['high'].where(df['high'] == highs)
        
        # Swing low: center bar is lowest in window
        swing_lows = df['low'].where(df['low'] == lows)
        
        return swing_highs, swing_lows
    
    def detect_bos_choch(self, symbol: str, timeframe: str = '1H') -> Dict[str, any]:
        """Detect Break of Structure (BOS) and Change of Character (CHoCH)"""
        df = self.get_current_data(symbol, timeframe, 200)
        if df.empty or len(df) < 50:
            return {'bos': None, 'choch': None, 'trend': 'neutral'}
        
        # Calculate swing points
        swing_highs, swing_lows = self.calculate_swing_points(df, 10)
        
        # Get recent valid swing points
        recent_highs = swing_highs.dropna().tail(5)
        recent_lows = swing_lows.dropna().tail(5)
        
        if len(recent_highs) < 2 or len(recent_lows) < 2:
            return {'bos': None, 'choch': None, 'trend': 'neutral'}
        
        # Determine current trend based on higher highs/lower lows
        current_trend = self._determine_trend(recent_highs, recent_lows)
        
        # Check for BOS (continuation) or CHoCH (reversal)
        latest_high = recent_highs.iloc[-1]
        latest_low = recent_lows.iloc[-1]
        prev_high = recent_highs.iloc[-2] if len(recent_highs) >= 2 else None
        prev_low = recent_lows.iloc[-2] if len(recent_lows) >= 2 else None
        
        current_price = df['close'].iloc[-1]
        
        bos_signal = None
        choch_signal = None
        
        if current_trend == 'bullish' and prev_high is not None:
            if current_price > latest_high:
                bos_signal = {'type': 'bullish_bos', 'price': latest_high, 'timestamp': recent_highs.index[-1]}
        elif current_trend == 'bearish' and prev_low is not None:
            if current_price < latest_low:
                bos_signal = {'type': 'bearish_bos', 'price': latest_low, 'timestamp': recent_lows.index[-1]}
        
        # CHoCH detection (trend reversal)
        if current_trend == 'bullish' and prev_low is not None:
            if current_price < prev_low:
                choch_signal = {'type': 'bearish_choch', 'price': prev_low, 'timestamp': recent_lows.index[-2]}
        elif current_trend == 'bearish' and prev_high is not None:
            if current_price > prev_high:
                choch_signal = {'type': 'bullish_choch', 'price': prev_high, 'timestamp': recent_highs.index[-2]}
        
        return {
            'bos': bos_signal,
            'choch': choch_signal,
            'trend': current_trend,
            'swing_highs': recent_highs.to_dict(),
            'swing_lows': recent_lows.to_dict()
        }
    
    def detect_fvg(self, symbol: str, timeframe: str = '5M') -> List[Dict]:
        """Detect Fair Value Gaps (FVGs)"""
        df = self.get_current_data(symbol, timeframe, 100)
        if df.empty or len(df) < 3:
            return []
        
        fvgs = []
        
        for i in range(1, len(df) - 1):
            prev_bar = df.iloc[i-1]
            current_bar = df.iloc[i]
            next_bar = df.iloc[i+1]
            
            # Bullish FVG: gap between prev_bar.high and next_bar.low
            # Current bar should not fill this gap
            if (prev_bar['high'] < next_bar['low'] and 
                current_bar['low'] > prev_bar['high'] and 
                current_bar['high'] < next_bar['low']):
                
                gap_size = next_bar['low'] - prev_bar['high']
                if gap_size >= 0.0001:  # Minimum gap size
                    fvgs.append({
                        'type': 'bullish_fvg',
                        'timestamp': df.index[i],
                        'high': next_bar['low'],
                        'low': prev_bar['high'],
                        'size': gap_size,
                        'filled': False
                    })
            
            # Bearish FVG: gap between prev_bar.low and next_bar.high
            elif (prev_bar['low'] > next_bar['high'] and 
                  current_bar['high'] < prev_bar['low'] and 
                  current_bar['low'] > next_bar['high']):
                
                gap_size = prev_bar['low'] - next_bar['high']
                if gap_size >= 0.0001:  # Minimum gap size
                    fvgs.append({
                        'type': 'bearish_fvg',
                        'timestamp': df.index[i],
                        'high': prev_bar['low'],
                        'low': next_bar['high'],
                        'size': gap_size,
                        'filled': False
                    })
        
        # Check if recent price action has filled any FVGs
        current_price = df['close'].iloc[-1]
        for fvg in fvgs:
            if fvg['low'] <= current_price <= fvg['high']:
                fvg['filled'] = True
        
        # Return only unfilled FVGs from last 50 bars
        recent_fvgs = [fvg for fvg in fvgs if not fvg['filled']]
        return recent_fvgs[-10:]  # Last 10 unfilled FVGs
    
    def _determine_trend(self, highs: pd.Series, lows: pd.Series) -> str:
        """Determine trend based on swing highs and lows"""
        if len(highs) < 2 or len(lows) < 2:
            return 'neutral'
        
        # Check for higher highs and higher lows (bullish)
        higher_highs = highs.iloc[-1] > highs.iloc[-2]
        higher_lows = lows.iloc[-1] > lows.iloc[-2]
        
        # Check for lower highs and lower lows (bearish)
        lower_highs = highs.iloc[-1] < highs.iloc[-2]
        lower_lows = lows.iloc[-1] < lows.iloc[-2]
        
        if higher_highs and higher_lows:
            return 'bullish'
        elif lower_highs and lower_lows:
            return 'bearish'
        else:
            return 'neutral'
    
    def get_multi_timeframe_analysis(self, symbol: str) -> Dict[str, any]:
        """Get comprehensive multi-timeframe analysis"""
        analysis = {
            'symbol': symbol,
            'timestamp': datetime.now(),
            'timeframes': {}
        }
        
        for tf in self.timeframes:
            tf_analysis = {
                'bos_choch': self.detect_bos_choch(symbol, tf),
                'fvgs': self.detect_fvg(symbol, tf) if tf in ['5M', '1M'] else [],
                'current_price': None
            }
            
            # Get current price
            df = self.get_current_data(symbol, tf, 1)
            if not df.empty:
                tf_analysis['current_price'] = df['close'].iloc[-1]
            
            analysis['timeframes'][tf] = tf_analysis
        
        return analysis

# Global instance
data_handler = MultiTimeframeDataHandler()
