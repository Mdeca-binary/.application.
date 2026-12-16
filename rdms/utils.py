from sqlalchemy import create_engine
from contextlib import asynccontextmanager

from configurations.settings import DataBaseConfigurations
from .pool import DataBasePoolConnection
from rdms.models import Base

from fastapi import Request

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (create_async_engine, 
                                    async_sessionmaker, 
                                    AsyncSession)

DB_CONFIG = DataBaseConfigurations()

DBPC = DataBasePoolConnection()

DB_CONFIG.POOL_SIZE, DB_CONFIG.MAX_OVERFLOW = DBPC.choose_pool_size(
    headrooms=DB_CONFIG.PROCESS
)

@asynccontextmanager
async def lifespan(api):
    print("-- Database opening --")
    api.state.engine = create_async_engine(
        DB_CONFIG.URL,
        pool_size = DB_CONFIG.POOL_SIZE,
        max_overflow = DB_CONFIG.MAX_OVERFLOW, 
        pool_timeout=DB_CONFIG.POOL_TIMEOUT, 
        pool_pre_ping=DB_CONFIG.POOL_PRE_PING, 
    )
    api.state.session_factory = async_sessionmaker(
        api.state.engine, 
        expire_on_commit=False
    )
    async with api.state.engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
        await conn.run_sync(Base.metadata.create_all)
    # close all the opened pool connection
    yield 
    print("--Database pool connection closing--")
    await api.state.engine.dispose()
    
async def get_session(request: Request):
    async with AsyncSession(request.app.state.engine) as session:
        yield session
        