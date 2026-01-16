import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .utils.logging_config import setup_logging

from .screener.database import Database
from .screener.exchange import create_exchange
from .screener.filters import create_filter_checker
from .screener.notifications import create_notifier
from .screener.engine import create_engine

from .api import filters, triggers, settings as settings_api, websocket

logger = setup_logging(
    log_level=settings.log_level,
    log_file=settings.log_path
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting Crypto Screener...")

    try:
        # Database
        db = Database(settings.db_path)
        await db.connect()
        app.state.db = db

        # Exchange
        exchange = create_exchange(
            testnet=False,
            timeout=settings.exchange_timeout * 1000,
            retry_max_attempts=settings.retry_max_attempts,
            retry_delay=settings.retry_delay_seconds
        )
        app.state.exchange = exchange

        # Telegram notifier
        notifier = create_notifier(
            settings.telegram_bot_token,
            settings.telegram_chat_id
        )
        app.state.notifier = notifier

        # Filters
        checker = create_filter_checker()
        app.state.checker = checker

        # Engine
        engine = create_engine(
            db=db,
            exchange=exchange,
            notifier=notifier,
            checker=checker,
            check_interval=settings.check_interval_seconds,
            cooldown_minutes=settings.cooldown_minutes
        )
        app.state.engine = engine
        app.state.engine_task = asyncio.create_task(engine.start())

        logger.info("✅ Crypto Screener started")
        yield

    except Exception as e:
        logger.error(f"❌ Startup failed: {e}", exc_info=True)
        raise

    finally:
        logger.info("🛑 Shutting down...")

        if hasattr(app.state, "engine"):
            await app.state.engine.stop()

        if hasattr(app.state, "exchange"):
            await app.state.exchange.close()

        if hasattr(app.state, "db"):
            await app.state.db.close()

        logger.info("✅ Shutdown complete")


app = FastAPI(
    title="Crypto Screener API",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(filters.router)
app.include_router(triggers.router)
app.include_router(settings_api.router)
app.include_router(websocket.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
        reload=True
    )
