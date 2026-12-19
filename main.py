import uvicorn

from fastapi import FastAPI, requests, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# IN-APP PACKAGES 
from views.main import view
from views.authentication.security_page import authentication
from configurations.settings import (APIConfigurations)
from rdms.utils import lifespan, DB_CONFIG


# INITIALIZING APICONFIGURATIONS 
CONFIG = APIConfigurations()

# INITIALIZE FASTAPI FRAMEWORK.
API = FastAPI(version="0.1", 
              title="APP",
              lifespan=lifespan,  
              debug=CONFIG.DEBUG) # Application Programming Interface

API.mount("/posts", StaticFiles(directory="uploads"), name="upload")

# REGISTERING ROUTES FROM VIEWS FOLDER 
API.include_router(router=view)
API.include_router(router=authentication)

# ALLOWING API TO INTEGRATE THIRD-PARTY APPS/APIS 
# INTO THE THIS API
# origins = []
# API.add_middleware(
#     CORSMiddleware, 
#     allow_origins=origins, 
#     allow_credentials=True, 
#     allow_methods=["*"], 
#     allow_headers=["*"]
# )

async def get_session():
    async with API.state.session_factory() as session:
        yield session
        

@API.get("/ping")
async def ping(session: AsyncSession = Depends(get_session)):
    res = await session.execute(text("SELECT 1"))
    return {
        "db": res.scalar()
    }
    
@API.get("/pool")
async def pool_status():
    return {
        "pool_size": DB_CONFIG.POOL_SIZE, 
        "max_overflow": DB_CONFIG.MAX_OVERFLOW,
        "status": API.state.engine.pool.status(), 
        "max_connection_total": (DB_CONFIG.POOL_SIZE + DB_CONFIG.MAX_OVERFLOW) * DB_CONFIG.PROCESS,
    }

if __name__ == "__main__":
    uvicorn.run(
        app="main:API", 
        host=CONFIG.HOST, 
        port=CONFIG.PORT, 
        # reload=CONFIG.DEBUG
    )