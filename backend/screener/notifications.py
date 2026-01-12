"""
Notifications Module
~~~~~~~~~~~~~~~~~~~~

Telegram bot notifications for filter triggers.

Sends formatted messages to Telegram when filters are triggered.
"""

import logging
from typing import Optional
from telegram import Bot
from telegram.error import TelegramError
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """
    Telegram notification sender.
    
    Sends formatted messages about filter triggers to Telegram chat.
    """
    
    def __init__(self, bot_token: str, chat_id: str):
        """
        Initialize Telegram notifier.
        
        Args:
            bot_token: Telegram bot token from @BotFather
            chat_id: Telegram chat ID to send messages to
        
        Raises:
            ValueError: If bot_token or chat_id is invalid
        """
        if not bot_token or bot_token == "your_bot_token_here":
            raise ValueError("Invalid Telegram bot token")
        
        if not chat_id or chat_id == "your_chat_id_here":
            raise ValueError("Invalid Telegram chat ID")
        
        self.bot_token = bot_token
        self.chat_id = chat_id
        
        # Create bot with increased timeout for Docker/Windows
        from telegram.request import HTTPXRequest
        request = HTTPXRequest(
            connection_pool_size=8,
            connect_timeout=30.0,
            read_timeout=30.0,
            write_timeout=30.0,
            pool_timeout=30.0
        )
        self.bot = Bot(token=bot_token, request=request)
        
        logger.info(f"✅ Telegram notifier initialized (chat_id: {chat_id})")
    
    # ============================================
    # Message Formatting
    # ============================================
    
    def _format_price_change_message(
        self,
        filter_name: str,
        symbol: str,
        market: str,
        data: dict,
        url: str
    ) -> str:
        """
        Format price change trigger message.
        
        Args:
            filter_name: Name of triggered filter
            symbol: Trading pair
            market: 'spot' or 'futures'
            data: Trigger data dict
            url: Bybit trading URL
        
        Returns:
            Formatted message string
        """
        price_change = data['price_change_percent']
        price_from = data['price_from']
        price_to = data['price_to']
        volume_period = data['volume_period']
        volume_24h = data['volume_24h']
        
        # Candle range data
        first_candle_time = data.get('first_candle_timestamp')
        last_candle_time = data.get('last_candle_timestamp')
        
        # Emoji based on direction
        emoji = "🚀" if price_change > 0 else "📉"
        
        # Format market name
        market_name = "Spot" if market == "spot" else "Futures"
        
        # Current time
        now = datetime.now(timezone.utc)
        event_time = now.strftime('%d.%m.%Y %H:%M:%S UTC')
        
        message = f"""{emoji} Сработал фильтр: "{filter_name}"
⏰ Время: {event_time}

💰 Пара: {symbol}
📊 Рынок: {market_name}

📈 Изменение: {price_change:+.2f}%
💵 Цена: ${price_from:.4f} → ${price_to:.4f}
📦 Объём: ${volume_period:,.0f}
📊 Объём 24ч: ${volume_24h:,.0f}"""

        # Add candle range information if timestamps are available
        if first_candle_time and last_candle_time:
            first_dt = datetime.fromtimestamp(first_candle_time, tz=timezone.utc)
            last_dt = datetime.fromtimestamp(last_candle_time, tz=timezone.utc)
            
            message += f"\n\n📊 Диапазон расчёта:"
            message += f"\n   🕐 Начало: {first_dt.strftime('%H:%M')} | Цена: ${price_from:.4f}"
            message += f"\n   🕐 Конец: {last_dt.strftime('%H:%M')} | Цена: ${price_to:.4f}"
        
        message += f"\n\n🔗 Bybit: {url}"
        
        return message
    
    def _format_volume_spike_message(
        self,
        filter_name: str,
        symbol: str,
        market: str,
        data: dict,
        url: str
    ) -> str:
        """
        Format volume spike trigger message.
        
        Args:
            filter_name: Name of triggered filter
            symbol: Trading pair
            market: 'spot' or 'futures'
            data: Trigger data dict
            url: Bybit trading URL
        
        Returns:
            Formatted message string
        """
        spike_coef = data['spike_coefficient']
        current_vol = data['current_volume']
        avg_vol = data['average_volume']
        volume_24h = data['volume_24h']
        
        # Optional price change data
        price_change = data.get('price_change_percent')
        price_from = data.get('price_from')
        price_to = data.get('price_to')
        
        # Candle range data (timestamps of first and last candles)
        first_candle_time = data.get('first_candle_timestamp')
        last_candle_time = data.get('last_candle_timestamp')
        
        # Format market name
        market_name = "Spot" if market == "spot" else "Futures"
        
        # Current time
        now = datetime.now(timezone.utc)
        event_time = now.strftime('%d.%m.%Y %H:%M:%S UTC')
        
        message = f"""🔥 Сработал фильтр: "{filter_name}"
⏰ Время: {event_time}

💰 Пара: {symbol}
📊 Рынок: {market_name}

📈 Всплеск объёма: {spike_coef:.1f}x
📦 Текущий объём: ${current_vol:,.0f}
📊 Средний объём: ${avg_vol:,.0f}
📊 Объём 24ч: ${volume_24h:,.0f}"""
        
        # Add price change if present
        if price_change is not None and price_from is not None and price_to is not None:
            message += f"\n\n💵 Цена: ${price_from:.4f} → ${price_to:.4f} ({price_change:+.2f}%)"
            
            # Add candle range information if timestamps are available
            if first_candle_time and last_candle_time:
                first_dt = datetime.fromtimestamp(first_candle_time, tz=timezone.utc)
                last_dt = datetime.fromtimestamp(last_candle_time, tz=timezone.utc)
                
                message += f"\n📊 Диапазон расчёта:"
                message += f"\n   🕐 Начало: {first_dt.strftime('%H:%M')} | Цена: ${price_from:.4f}"
                message += f"\n   🕐 Конец: {last_dt.strftime('%H:%M')} | Цена: ${price_to:.4f}"
        
        message += f"\n\n🔗 Bybit: {url}"
        
        return message
    
    # ============================================
    # Send Methods
    # ============================================
    
    async def send_trigger_notification(
        self,
        filter_name: str,
        filter_type: str,
        symbol: str,
        market: str,
        data: dict,
        url: str
    ) -> bool:
        """
        Send trigger notification to Telegram.
        
        Args:
            filter_name: Name of triggered filter
            filter_type: 'price_change' or 'volume_spike'
            symbol: Trading pair
            market: 'spot' or 'futures'
            data: Trigger data dict
            url: Bybit trading URL
        
        Returns:
            True if sent successfully, False otherwise
        
        Examples:
            >>> success = await notifier.send_trigger_notification(
            ...     "5% Pump", "price_change", "BTC/USDT", "spot",
            ...     {"price_change_percent": 7.3, ...}, "https://..."
            ... )
        """
        try:
            # Format message based on filter type
            if filter_type == 'price_change':
                message = self._format_price_change_message(
                    filter_name, symbol, market, data, url
                )
            elif filter_type == 'volume_spike':
                message = self._format_volume_spike_message(
                    filter_name, symbol, market, data, url
                )
            else:
                logger.error(f"Unknown filter type: {filter_type}")
                return False
            
            # Send message
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=None,
                disable_web_page_preview=True
            )
            
            logger.info(
                f"✅ Telegram notification sent: {filter_name} → {symbol}"
            )
            
            return True
            
        except TelegramError as e:
            logger.error(
                f"❌ Telegram error sending notification: {e}",
                exc_info=True
            )
            return False
        
        except Exception as e:
            logger.error(
                f"❌ Unexpected error sending notification: {e}",
                exc_info=True
            )
            return False
    
    async def send_test_message(self) -> bool:
        """
        Send test message to verify Telegram configuration.
        
        Returns:
            True if sent successfully
        
        Examples:
            >>> success = await notifier.send_test_message()
        """
        try:
            message = """✅ Тестовое уведомление

Crypto Screener успешно подключен к Telegram!

Фильтры работают корректно."""
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=None
            )
            
            logger.info("✅ Test message sent successfully")
            return True
            
        except TelegramError as e:
            logger.error(f"❌ Telegram error: {e}", exc_info=True)
            return False
        
        except Exception as e:
            logger.error(f"❌ Error: {e}", exc_info=True)
            return False
    
    async def close(self):
        """Close bot session."""
        try:
            await self.bot.close()
            logger.info("✅ Telegram bot closed")
        except Exception as e:
            logger.error(f"Error closing bot: {e}")


def create_notifier(bot_token: str, chat_id: str) -> TelegramNotifier:
    """
    Factory function to create TelegramNotifier instance.
    
    Args:
        bot_token: Telegram bot token
        chat_id: Telegram chat ID
    
    Returns:
        TelegramNotifier instance
    
    Examples:
        >>> notifier = create_notifier("123:ABC", "456789")
        >>> await notifier.send_test_message()
    """
    return TelegramNotifier(bot_token, chat_id)