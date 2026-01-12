"""
Filters Logic
~~~~~~~~~~~~~

CRITICAL: Filter checking logic for price changes and volume spikes.

KEY REQUIREMENTS:
1. Price Change Filter:
   - Calculate % change over interval
   - Check direction (up/down/any)
   - Validate volume thresholds
   
2. Volume Spike Filter:
   - EXCLUDE current period from average calculation!
   - Calculate spike coefficient
   - Optional price change filter

This module contains the core screening algorithms.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class FilterChecker:
    """
    Filter checking logic.
    
    Evaluates whether a symbol triggers a filter based on:
    - Historical candle data
    - Current ticker data
    - Filter configuration
    """
    
    def __init__(self):
        """Initialize filter checker."""
        logger.debug("Filter checker initialized")
    
    # ============================================
    # Price Change Filter
    # ============================================
    
    def check_price_change(
        self,
        candles: list[dict],
        ticker: dict,
        config: dict
    ) -> tuple[bool, Optional[dict]]:
        """
        Check if price change filter is triggered.
        
        Args:
            candles: List of candle dicts (ordered by timestamp ASC)
            ticker: Ticker dict with volume_24h and last_price
            config: Filter configuration dict
        
        Returns:
            Tuple of (triggered: bool, data: Optional[dict])
            If triggered, data contains details
        
        Filter config:
            - market: 'spot' or 'futures'
            - interval_minutes: Time interval
            - min_price_change_percent: Minimum % change
            - direction: 'up', 'down', 'any'
            - min_volume_period: Minimum volume during period (USD)
            - min_volume_24h: Minimum 24h volume
            - max_volume_24h: Maximum 24h volume (optional)
            - exclude_coins: List of symbols to exclude
        
        Examples:
            >>> triggered, data = checker.check_price_change(candles, ticker, config)
            >>> if triggered:
            ...     print(f"Price changed {data['price_change_percent']}%")
        """
        # Validate inputs
        if not candles or len(candles) < 2:
            logger.debug("Not enough candles for price change check")
            return False, None
        
        if not ticker:
            logger.debug("No ticker data")
            return False, None
        
        # Extract config
        min_change_percent = config['min_price_change_percent']
        direction = config['direction']
        min_volume_period = config['min_volume_period']
        min_volume_24h = config['min_volume_24h']
        max_volume_24h = config.get('max_volume_24h')
        
        # ============================================
        # 1. Calculate price change
        # ============================================
        price_old = candles[0]['close']
        price_new = candles[-1]['close']
        
        if price_old == 0:
            logger.debug("Price old is zero")
            return False, None
        
        price_change_percent = ((price_new - price_old) / price_old) * 100
        
        # ============================================
        # 2. Check if change meets minimum threshold
        # ============================================
        if abs(price_change_percent) < min_change_percent:
            logger.debug(
                f"Price change {price_change_percent:.2f}% < "
                f"minimum {min_change_percent:.2f}%"
            )
            return False, None
        
        # ============================================
        # 3. Check direction
        # ============================================
        if direction == 'up' and price_change_percent < 0:
            logger.debug(f"Direction 'up' but change is negative: {price_change_percent:.2f}%")
            return False, None
        
        if direction == 'down' and price_change_percent > 0:
            logger.debug(f"Direction 'down' but change is positive: {price_change_percent:.2f}%")
            return False, None
        
        # ============================================
        # 4. Calculate volume during period
        # ============================================
        volume_period = sum(c['volume'] for c in candles)
        
        if volume_period < min_volume_period:
            logger.debug(
                f"Volume ${volume_period:,.0f} < "
                f"minimum ${min_volume_period:,.0f}"
            )
            return False, None
        
        # ============================================
        # 5. Check 24h volume
        # ============================================
        volume_24h = ticker.get('volume_24h', 0)
        
        if volume_24h < min_volume_24h:
            logger.debug(
                f"Volume 24h ${volume_24h:,.0f} < "
                f"minimum ${min_volume_24h:,.0f}"
            )
            return False, None
        
        if max_volume_24h and volume_24h > max_volume_24h:
            logger.debug(
                f"Volume 24h ${volume_24h:,.0f} > "
                f"maximum ${max_volume_24h:,.0f}"
            )
            return False, None
        
        # ============================================
        # TRIGGERED! ✅
        # ============================================
        trigger_data = {
            'price_change_percent': round(price_change_percent, 2),
            'price_from': round(price_old, 8),
            'price_to': round(price_new, 8),
            'volume_period': round(volume_period, 2),
            'volume_24h': round(volume_24h, 2),
            # НОВЫЕ ПОЛЯ: временные метки первой и последней свечи
            'first_candle_timestamp': candles[0]['timestamp'],
            'last_candle_timestamp': candles[-1]['timestamp']
        }
        
        logger.info(
            f"🎯 TRIGGERED: Price change {price_change_percent:+.2f}%, "
            f"${price_old:.2f} → ${price_new:.2f}"
        )
        
        return True, trigger_data
    
    # ============================================
    # Volume Spike Filter
    # ============================================
    
    def check_volume_spike(
        self,
        candles: list[dict],
        ticker: dict,
        config: dict
    ) -> tuple[bool, Optional[dict]]:
        """
        Check if volume spike filter is triggered.
        
        CRITICAL: Current period is EXCLUDED from average calculation!
        
        Args:
            candles: List of candle dicts (ordered by timestamp ASC)
            ticker: Ticker dict with volume_24h
            config: Filter configuration dict
        
        Returns:
            Tuple of (triggered: bool, data: Optional[dict])
        
        Filter config:
            - market: 'spot' or 'futures'
            - short_period_minutes: Current period to check
            - base_period_minutes: Historical period for average
            - spike_coefficient: Minimum spike multiplier (e.g. 5.0 = 5x)
            - price_direction: 'up', 'down', 'all' (optional filter)
            - min_price_change_percent: Minimum price change during spike
            - min_volume_24h: Minimum 24h volume
            - max_volume_24h: Maximum 24h volume (optional)
        
        Algorithm:
            1. Split candles into: historical + current period
            2. Calculate average volume from historical periods
            3. Calculate current period volume
            4. Check: current / average >= spike_coefficient
        
        Examples:
            >>> # 10min spike vs 2h average
            >>> config = {
            ...     'short_period_minutes': 10,
            ...     'base_period_minutes': 120,
            ...     'spike_coefficient': 5.0
            ... }
            >>> triggered, data = checker.check_volume_spike(candles, ticker, config)
        """
        # Validate inputs
        if not candles:
            logger.debug("No candles for volume spike check")
            return False, None
        
        if not ticker:
            logger.debug("No ticker data")
            return False, None
        
        # Extract config
        short_period_min = config['short_period_minutes']
        base_period_min = config['base_period_minutes']
        spike_coefficient = config['spike_coefficient']
        price_direction = config.get('price_direction', 'all')
        min_price_change = config.get('min_price_change_percent', 0)
        min_volume_24h = config['min_volume_24h']
        max_volume_24h = config.get('max_volume_24h')
        
        # ============================================
        # 1. Validate we have enough candles
        # ============================================
        required_candles = base_period_min  # We need 1-minute candles
        
        if len(candles) < required_candles:
            logger.debug(
                f"Not enough candles: {len(candles)} < {required_candles}"
            )
            return False, None
        
        # ============================================
        # 2. Split into historical and current period
        # ============================================
        # CRITICAL: Exclude current period from historical average!
        historical_candles = candles[:-short_period_min]
        current_period_candles = candles[-short_period_min:]
        
        if not historical_candles or not current_period_candles:
            logger.debug("Invalid candle split")
            return False, None
        
        # ============================================
        # 3. Calculate average volume from historical
        # ============================================
        num_intervals = len(historical_candles) // short_period_min
        
        if num_intervals == 0:
            logger.debug("Not enough intervals in historical data")
            return False, None
        
        total_historical_volume = sum(c['volume'] for c in historical_candles)
        avg_volume_per_interval = total_historical_volume / num_intervals
        
        if avg_volume_per_interval == 0:
            logger.debug("Average volume is zero")
            return False, None
        
        # ============================================
        # 4. Calculate current period volume
        # ============================================
        current_volume = sum(c['volume'] for c in current_period_candles)
        
        # ============================================
        # 5. Calculate spike coefficient
        # ============================================
        actual_coefficient = current_volume / avg_volume_per_interval
        
        if actual_coefficient < spike_coefficient:
            logger.debug(
                f"Spike {actual_coefficient:.2f}x < "
                f"required {spike_coefficient:.2f}x"
            )
            return False, None
        
        # ============================================
        # 6. Optional: Check price change during spike
        # ============================================
        price_change_percent = 0
        
        if min_price_change > 0 and len(current_period_candles) >= 2:
            price_old = current_period_candles[0]['close']
            price_new = current_period_candles[-1]['close']
            
            if price_old > 0:
                price_change_percent = ((price_new - price_old) / price_old) * 100
                
                # Check if change is sufficient
                if abs(price_change_percent) < min_price_change:
                    logger.debug(
                        f"Price change {price_change_percent:.2f}% < "
                        f"required {min_price_change:.2f}%"
                    )
                    return False, None
                
                # Check direction if specified
                if price_direction == 'up' and price_change_percent < 0:
                    return False, None
                
                if price_direction == 'down' and price_change_percent > 0:
                    return False, None
        
        # ============================================
        # 7. Check 24h volume
        # ============================================
        volume_24h = ticker.get('volume_24h', 0)
        
        if volume_24h < min_volume_24h:
            logger.debug(
                f"Volume 24h ${volume_24h:,.0f} < "
                f"minimum ${min_volume_24h:,.0f}"
            )
            return False, None
        
        if max_volume_24h and volume_24h > max_volume_24h:
            logger.debug(
                f"Volume 24h ${volume_24h:,.0f} > "
                f"maximum ${max_volume_24h:,.0f}"
            )
            return False, None
        
        # ============================================
        # TRIGGERED! ✅
        # ============================================
        trigger_data = {
            'spike_coefficient': round(actual_coefficient, 2),
            'current_volume': round(current_volume, 2),
            'average_volume': round(avg_volume_per_interval, 2),
            'volume_24h': round(volume_24h, 2)
        }
        
        # Add price change if calculated
        if price_change_percent != 0:
            trigger_data['price_change_percent'] = round(price_change_percent, 2)
            trigger_data['price_from'] = round(current_period_candles[0]['close'], 8)
            trigger_data['price_to'] = round(current_period_candles[-1]['close'], 8)
            # НОВЫЕ ПОЛЯ: временные метки первой и последней свечи текущего периода
            trigger_data['first_candle_timestamp'] = current_period_candles[0]['timestamp']
            trigger_data['last_candle_timestamp'] = current_period_candles[-1]['timestamp']
        
        logger.info(
            f"🎯 TRIGGERED: Volume spike {actual_coefficient:.2f}x, "
            f"current=${current_volume:,.0f} vs avg=${avg_volume_per_interval:,.0f}"
        )
        
        return True, trigger_data
    
    # ============================================
    # Main Check Method
    # ============================================
    
    def check_filter(
        self,
        filter_type: str,
        candles: list[dict],
        ticker: dict,
        config: dict,
        symbol: str
    ) -> tuple[bool, Optional[dict]]:
        """
        Check if filter is triggered (dispatcher method).
        
        Args:
            filter_type: 'price_change' or 'volume_spike'
            candles: Candle data
            ticker: Ticker data
            config: Filter configuration
            symbol: Trading pair (for logging)
        
        Returns:
            Tuple of (triggered: bool, data: Optional[dict])
        
        Raises:
            ValueError: If filter_type is invalid
        
        Examples:
            >>> triggered, data = checker.check_filter(
            ...     'price_change', candles, ticker, config, 'BTC/USDT'
            ... )
        """
        # Check if symbol is excluded
        excluded = config.get('exclude_coins', [])
        
        # Convert symbol to format used in exclusion list
        # BTC/USDT → BTCUSDT
        symbol_clean = symbol.replace('/', '').replace(':', '')
        
        if symbol_clean in excluded or symbol in excluded:
            logger.debug(f"Symbol {symbol} is in exclusion list")
            return False, None
        
        # Route to appropriate checker
        if filter_type == 'price_change':
            return self.check_price_change(candles, ticker, config)
        
        elif filter_type == 'volume_spike':
            return self.check_volume_spike(candles, ticker, config)
        
        else:
            raise ValueError(f"Invalid filter type: {filter_type}")


# ============================================
# Convenience Functions
# ============================================

def create_filter_checker() -> FilterChecker:
    """
    Create filter checker instance.
    
    Returns:
        FilterChecker instance
    
    Examples:
        >>> checker = create_filter_checker()
        >>> triggered, data = checker.check_filter(...)
    """
    return FilterChecker()


if __name__ == "__main__":
    # Test filter checker
    print("=" * 50)
    print("Filter Checker Test")
    print("=" * 50)
    
    checker = create_filter_checker()
    
    # Test data
    test_candles = [
        {'timestamp': 1704805440, 'close': 100.0, 'volume': 10000},
        {'timestamp': 1704805500, 'close': 102.0, 'volume': 12000},
        {'timestamp': 1704805560, 'close': 105.0, 'volume': 15000},
    ]
    
    test_ticker = {
        'volume_24h': 1000000,
        'last_price': 105.0
    }
    
    # Test price change
    price_config = {
        'interval_minutes': 3,
        'min_price_change_percent': 3.0,
        'direction': 'up',
        'min_volume_period': 10000,
        'min_volume_24h': 100000,
        'exclude_coins': []
    }
    
    triggered, data = checker.check_price_change(
        test_candles, test_ticker, price_config
    )
    
    print(f"\n✅ Price change test:")
    print(f"   Triggered: {triggered}")
    if data:
        print(f"   Data: {data}")
    
    # Test volume spike
    volume_config = {
        'short_period_minutes': 1,
        'base_period_minutes': 2,
        'spike_coefficient': 1.2,
        'min_volume_24h': 100000,
        'exclude_coins': []
    }
    
    triggered, data = checker.check_volume_spike(
        test_candles, test_ticker, volume_config
    )
    
    print(f"\n✅ Volume spike test:")
    print(f"   Triggered: {triggered}")
    if data:
        print(f"   Data: {data}")
    
    print("\n" + "=" * 50)
    print("Tests completed! ✅")