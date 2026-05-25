from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from backend.api.routes import router
from backend.database.db import init_db
from backend.scheduler.tasks import start_scheduler, scheduler
from backend.utils.config import config
from backend.utils.logger import setup_logger

logger = setup_logger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 MailMind AI starting up...")
    
    # Validate config
    try:
        config.validate()
    except ValueError as e:
        logger.error(f"Configuration Error: {e}")
        # Proceed anyway so UI loads, but warn heavily
        
    # Initialize DB
    await init_db()
    
    # Start background scheduler
    start_scheduler()
    
    # Trigger an immediate poll right when the server starts
    import asyncio
    from backend.scheduler.tasks import poll_and_process
    asyncio.create_task(poll_and_process())
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down MailMind AI...")
    scheduler.shutdown()

app = FastAPI(
    title="MailMind AI",
    description="Intelligent Email Automation Platform",
    version="2.0.0",
    lifespan=lifespan
)

# CORS configuration for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
