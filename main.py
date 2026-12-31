from fastapi import FastAPI

from curl_cffi.requests import AsyncSession

import sys
from loguru import logger
from contextlib import asynccontextmanager

from src.routers.tts.router import router as tts_router
from src.routers.files.router import router as files_router
from src.routers.chat.router import router as chat_router
from src.routers.chats.router import router as chats_router
from src.routers.token.router import router as token_router
from src.routers.health.router import router as health_router
from src.routers.features.router import router as features_router
from src.routers.message.router import router as message_router

from src.routers.exception_handlers import register_exception_handlers

from src.services import settings, credentials

logger.remove()
logger.add(sys.stderr, level='INFO')
logger.add('logs/client.log', rotation='1 MB', level='INFO')



@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.DEEPSEEK_TOKEN: raise ValueError('DEEPSEEK_TOKEN not found in .env file or is empty')
    
    credentials.update_headers()
    
    app.state.ds_session = AsyncSession(
        impersonate=settings.IMPERSONATE, 
        timeout=30
    )
    
    app.state.search_enabled = settings.DEEPSEEK_SEARCH_ENABLED
    app.state.thinking_enabled = settings.DEEPSEEK_THINKING_ENABLED
    
    try: yield
    finally: await app.state.ds_session.close()

app = FastAPI(title='Free DeepSeek API', lifespan=lifespan)

app.include_router(health_router)
app.include_router(chats_router)
app.include_router(chat_router)
app.include_router(files_router)
app.include_router(message_router)
app.include_router(tts_router)
app.include_router(features_router)
app.include_router(token_router)

register_exception_handlers(app)