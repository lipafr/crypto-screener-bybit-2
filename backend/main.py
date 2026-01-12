"""
Crypto Screener - Main Application
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

FastAPI application entry point.

This file:
1. Initializes FastAPI app
2. Configures all components (database, exchange, screener)
3. Registers API routers
4. Starts screener engine in background
5. Provides health check endpoint
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import configuration
from .config import settings

# Import utilities
from .utils.logging_config import setup_logging

# Import components
from .screener.database import Database
from .screener.exchange import create_exchange
from .screener.filters import create_filter_checker
from .screener.notifications import create_notifier
from .screener.engine import create_engine

# Import API routers
from .api import filters, triggers, settings as settings_api, websocket

# Setup logging
logger = setup_logging(
    log_level=settings.log_level,
    log_file=settings.log_path
)


# ============================================
# Lifespan Context Manager
# ============================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown of all components:
    - Database connection
    - Exchange connection
    - Screener engine
    """
    logger.info("=" * 60)
    logger.info("🚀 Starting Crypto Screener...")
    logger.info("=" * 60)
    
    # ============================================
    # STARTUP
    # ============================================
    
    try:
        # 1. Initialize database
        logger.info("📦 Initializing database...")
        db = Database(settings.db_path)
        await db.connect()
        app.state.db = db
        
        # 2. Initialize exchange
        logger.info("🌐 Initializing exchange...")
        exchange = create_exchange(
            testnet=False,
            timeout=settings.exchange_timeout * 1000,  # Convert to ms
            retry_max_attempts=settings.retry_max_attempts,
            retry_delay=settings.retry_delay_seconds
        )
        app.state.exchange = exchange
        
        # 3. Initialize Telegram notifier
        logger.info("📱 Initializing Telegram notifier...")
        try:
            notifier = create_notifier(
                settings.telegram_bot_token,
                settings.telegram_chat_id
            )
            app.state.notifier = notifier
            logger.info("✅ Telegram notifier ready")
        except ValueError as e:
            logger.warning(f"⚠️  Telegram not configured: {e}")
            app.state.notifier = None
        
        # 4. Initialize filter checker
        logger.info("🔍 Initializing filter checker...")
        checker = create_filter_checker()
        app.state.checker = checker
        
        # 5. Initialize and start screener engine
        if app.state.notifier:  # Only start if Telegram configured
            logger.info("⚙️  Initializing screener engine...")
            engine = create_engine(
                db=db,
                exchange=exchange,
                notifier=app.state.notifier,
                checker=checker,
                check_interval=settings.check_interval_seconds,
                cooldown_minutes=settings.cooldown_minutes
            )
            app.state.engine = engine
            
            # Start engine in background
            logger.info("🎯 Starting screener engine...")
            engine_task = asyncio.create_task(engine.start())
            app.state.engine_task = engine_task
            
            logger.info("✅ Screener engine started")
        else:
            logger.warning(
                "⚠️  Screener engine NOT started (Telegram not configured). "
                "Configure Telegram in .env to enable screening."
            )
            app.state.engine = None
            app.state.engine_task = None
        
        logger.info("=" * 60)
        logger.info("✅ Crypto Screener started successfully!")
        logger.info(f"📊 API docs: http://{settings.api_host}:{settings.api_port}/docs")
        logger.info("=" * 60)
        
        yield
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}", exc_info=True)
        raise
    
    # ============================================
    # SHUTDOWN
    # ============================================
    
    logger.info("=" * 60)
    logger.info("🛑 Shutting down Crypto Screener...")
    logger.info("=" * 60)
    
    # Stop screener engine
    if hasattr(app.state, 'engine') and app.state.engine:
        logger.info("Stopping screener engine...")
        await app.state.engine.stop()
        
        if hasattr(app.state, 'engine_task'):
            try:
                await asyncio.wait_for(app.state.engine_task, timeout=10)
            except asyncio.TimeoutError:
                logger.warning("Engine task did not stop gracefully")
    
    # Close exchange
    if hasattr(app.state, 'exchange'):
        logger.info("Closing exchange connection...")
        await app.state.exchange.close()
    
    # Close database
    if hasattr(app.state, 'db'):
        logger.info("Closing database connection...")
        await app.state.db.close()
    
    logger.info("✅ Shutdown complete")


# ============================================
# FastAPI Application
# ============================================

app = FastAPI(
    title="Crypto Screener API",
    description="Automated cryptocurrency monitoring system for Bybit",
    version="2.0.0",
    lifespan=lifespan
)


# ============================================
# CORS Middleware
# ============================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================
# Health Check Endpoint
# ============================================

@app.get("/health")
async def health_check():
    """
    Health check endpoint for Docker and monitoring.
    
    Returns:
        Health status of all components
    """
    try:
        # Check database
        db_status = "connected" if hasattr(app.state, 'db') else "disconnected"
        
        # Check screener
        screener_status = "stopped"
        if hasattr(app.state, 'engine') and app.state.engine:
            screener_status = "running" if app.state.engine.is_running else "stopped"
        
        # Check Telegram
        telegram_status = "configured" if hasattr(app.state, 'notifier') and app.state.notifier else "not_configured"
        
        return {
            "status": "healthy",
            "database": db_status,
            "screener": screener_status,
            "telegram": telegram_status
        }
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@app.get("/api/status")
async def get_status():
    """
    Get detailed system status.
    
    Returns:
        Detailed status including:
        - Engine running state
        - Last check time
        - Active filters count
        - Uptime
    """
    try:
        status = {
            "running": False,
            "last_check": None,
            "active_filters": 0,
            "uptime_seconds": None,
            "telegram_configured": hasattr(app.state, 'notifier') and app.state.notifier is not None
        }
        
        # Get engine status
        if hasattr(app.state, 'engine') and app.state.engine:
            engine_status = app.state.engine.get_status()
            status.update(engine_status)
        
        # Get active filters count
        if hasattr(app.state, 'db'):
            filters = await app.state.db.get_all_filters(enabled_only=True)
            status['active_filters'] = len(filters)
        
        return status
        
    except Exception as e:
        logger.error(f"Status check failed: {e}", exc_info=True)
        return {
            "error": str(e)
        }


# ============================================
# Register API Routers
# ============================================

app.include_router(filters.router)
app.include_router(triggers.router)
app.include_router(settings_api.router)
app.include_router(websocket.router)


# ============================================
# Root Endpoint
# ============================================

@app.get("/")
async def root():
    """
    Root endpoint with API information.
    
    Returns:
        Welcome message and links
    """
    return {
        "name": "Crypto Screener API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "status": "/api/status"
    }


# ============================================
# Main Entry Point (for development)
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,  # Development only!
        log_level=settings.log_level.lower()
    )
