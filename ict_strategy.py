import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from loguru import logger
from data_handler import data_handler
from config import settings

class ICTStrategy:
    """ICT-based trading strategy implementation"""
    
    def __init__(self):
        self.active_fvgs: Dict[str, List[Dict]] = {}
        self.trend_bias: Dict[str, str] = {}
        self.swing_levels: Dict[str, Dict] = {}
        self.trade_signals: List[Dict] = []
        
    def analyze_market_structure(self, symbol: str) -> Dict[str, any]:
        """Comprehensive market structure analysis"""
        logger.info(f"Analyzing market structure for {symbol}")
        
        # Get multi-timeframe analysis
        mtf_analysis = data_handler.get_multi_timeframe_analysis(symbol)
        
        # Extract key information
        h1_analysis = mtf_analysis['timeframes'].get('1H', {})
        m5_analysis = mtf_analysis['timeframes'].get('5M', {})
        m1_analysis = mtf_analysis['timeframes'].get('1M', {})
        
        # Determine overall bias from 1H timeframe
        h1_bos_choch = h1_analysis.get('bos_choch', {})
        overall_bias = h1_bos_choch.get('trend', 'neutral')
        
        # Update internal state
        self.trend_bias[symbol] = overall_bias
        self.active_fvgs[symbol] = m5_analysis.get('fvgs', [])
        
        structure_analysis = {
            'symbol': symbol,
            'timestamp': datetime.now(),
            'overall_bias': overall_bias,
            'h1_structure': h1_bos_choch,
            'm5_fvgs': m5_analysis.get('fvgs', []),
            'm1_structure': m1_analysis.get('bos_choch', {}),
            'current_price': m1_analysis.get('current_price'),
            'trade_setup': self._identify_trade_setup(symbol, mtf_analysis)
        }
        
        return structure_analysis
    
    def _identify_trade_setup(self, symbol: str, mtf_analysis: Dict) -> Optional[Dict]:
        """Identify potential trade setup based on ICT methodology"""
        h1_data = mtf_analysis['timeframes'].get('1H', {})
        m5_data = mtf_analysis['timeframes'].get('5M', {})
        m1_data = mtf_analysis['timeframes'].get('1M', {})
        
        overall_bias = h1_data.get('bos_choch', {}).get('trend', 'neutral')
        current_price = m1_data.get('current_price')
        
        if not current_price or overall_bias == 'neutral':
            return None
        
        # Look for FVG retest opportunities
        fvgs = m5_data.get('fvgs', [])
        if not fvgs:
            return None
        
        # Find relevant FVGs based on trend bias
        relevant_fvgs = []
        for fvg in fvgs:
            if overall_bias == 'bullish' and fvg['type'] == 'bullish_fvg':
                if fvg['low'] <= current_price <= fvg['high']:
                    relevant_fvgs.append(fvg)
            elif overall_bias == 'bearish' and fvg['type'] == 'bearish_fvg':
                if fvg['low'] <= current_price <= fvg['high']:
                    relevant_fvgs.append(fvg)
        
        if not relevant_fvgs:
            return None
        
        # Check for M1 confirmation
        m1_structure = m1_data.get('bos_choch', {})
        m1_trend = m1_structure.get('trend', 'neutral')
        
        # Look for alignment between higher timeframe bias and M1 structure
        if (overall_bias == 'bullish' and m1_trend == 'bullish') or \
           (overall_bias == 'bearish' and m1_trend == 'bearish'):
            
            best_fvg = relevant_fvgs[0]  # Take the most recent FVG
            
            return {
                'type': 'fvg_retest',
                'direction': overall_bias,
                'entry_zone': {
                    'high': best_fvg['high'],
                    'low': best_fvg['low']
                },
                'fvg': best_fvg,
                'confirmation': {
                    'h1_bias': overall_bias,
                    'm1_structure': m1_trend,
                    'm1_bos_choch': m1_structure.get('bos') or m1_structure.get('choch')
                }
            }
        
        return None
    
    def generate_trade_signal(self, symbol: str) -> Optional[Dict]:
        """Generate trade signal based on ICT methodology"""
        structure_analysis = self.analyze_market_structure(symbol)
        trade_setup = structure_analysis.get('trade_setup')
        
        if not trade_setup:
            return None
        
        current_price = structure_analysis['current_price']
        if not current_price:
            return None
        
        # Generate signal based on setup
        if trade_setup['type'] == 'fvg_retest':
            direction = trade_setup['direction']
            entry_zone = trade_setup['entry_zone']
            
            # Check if price is in entry zone
            if entry_zone['low'] <= current_price <= entry_zone['high']:
                
                # Calculate entry, stop loss, and take profit
                if direction == 'bullish':
                    entry_price = current_price
                    stop_loss = entry_zone['low'] - (entry_zone['high'] - entry_zone['low']) * 0.1
                    take_profit = entry_price + (entry_price - stop_loss) * 2  # 1:2 RR
                    action = 'BUY'
                else:  # bearish
                    entry_price = current_price
                    stop_loss = entry_zone['high'] + (entry_zone['high'] - entry_zone['low']) * 0.1
                    take_profit = entry_price - (stop_loss - entry_price) * 2  # 1:2 RR
                    action = 'SELL'
                
                signal = {
                    'symbol': symbol,
                    'timestamp': datetime.now(),
                    'action': action,
                    'entry_price': entry_price,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_reward': 2.0,
                    'setup_type': 'fvg_retest',
                    'direction': direction,
                    'confidence': self._calculate_confidence(structure_analysis),
                    'analysis': structure_analysis
                }
                
                self.trade_signals.append(signal)
                logger.info(f"Generated trade signal for {symbol}: {action} at {entry_price}")
                return signal
        
        return None
    
    def _calculate_confidence(self, analysis: Dict) -> float:
        """Calculate confidence score for trade signal"""
        confidence = 0.5  # Base confidence
        
        # Higher timeframe trend alignment
        if analysis['overall_bias'] != 'neutral':
            confidence += 0.2
        
        # FVG presence
        if analysis['m5_fvgs']:
            confidence += 0.1
        
        # M1 structure confirmation
        m1_structure = analysis.get('m1_structure', {})
        if m1_structure.get('bos') or m1_structure.get('choch'):
            confidence += 0.1
        
        # BOS/CHoCH alignment
        h1_structure = analysis.get('h1_structure', {})
        if h1_structure.get('bos'):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def validate_signal(self, signal: Dict) -> bool:
        """Validate trade signal against risk management rules"""
        if not signal:
            return False
        
        # Check risk-reward ratio
        entry = signal['entry_price']
        stop_loss = signal['stop_loss']
        take_profit = signal['take_profit']
        
        risk = abs(entry - stop_loss)
        reward = abs(take_profit - entry)
        
        if risk <= 0:
            logger.warning("Invalid risk calculation")
            return False
        
        risk_reward = reward / risk
        if risk_reward < 1.5:  # Minimum 1.5:1 RR
            logger.warning(f"Risk-reward ratio too low: {risk_reward}")
            return False
        
        # Check confidence threshold
        if signal.get('confidence', 0) < 0.6:
            logger.warning(f"Confidence too low: {signal.get('confidence')}")
            return False
        
        return True
    
    def get_position_size(self, signal: Dict, account_balance: float) -> int:
        """Calculate position size based on risk management"""
        if not signal or account_balance <= 0:
            return 0
        
        risk_amount = account_balance * settings.risk_percent
        entry_price = signal['entry_price']
        stop_loss = signal['stop_loss']
        
        risk_per_contract = abs(entry_price - stop_loss)
        
        if risk_per_contract <= 0:
            return 0
        
        # Calculate number of contracts
        position_size = int(risk_amount / risk_per_contract)
        
        # Cap at maximum position size
        max_position = max(1, int(account_balance / 10000))  # Max 1 contract per $10k
        position_size = min(position_size, max_position)
        
        return max(1, position_size)  # Minimum 1 contract
    
    def update_swing_levels(self, symbol: str):
        """Update swing high/low levels for the symbol"""
        # Get 1H data for swing level identification
        df_1h = data_handler.get_current_data(symbol, '1H', 100)
        if df_1h.empty:
            return
        
        # Calculate swing points
        swing_highs, swing_lows = data_handler.calculate_swing_points(df_1h, settings.swing_lookback)
        
        # Get recent valid swing points
        recent_highs = swing_highs.dropna().tail(3)
        recent_lows = swing_lows.dropna().tail(3)
        
        self.swing_levels[symbol] = {
            'swing_highs': recent_highs.to_dict(),
            'swing_lows': recent_lows.to_dict(),
            'updated': datetime.now()
        }
    
    def check_daily_range(self, symbol: str) -> Dict[str, float]:
        """Check daily high/low range for context"""
        df_1h = data_handler.get_current_data(symbol, '1H', 24)
        if df_1h.empty:
            return {}
        
        # Get today's data (last 24 hours)
        today_high = df_1h['high'].max()
        today_low = df_1h['low'].min()
        current_price = df_1h['close'].iloc[-1]
        
        daily_range = today_high - today_low
        range_position = (current_price - today_low) / daily_range if daily_range > 0 else 0.5
        
        return {
            'daily_high': today_high,
            'daily_low': today_low,
            'daily_range': daily_range,
            'range_position': range_position,  # 0 = at low, 1 = at high
            'current_price': current_price
        }

# Global instance
ict_strategy = ICTStrategy()
