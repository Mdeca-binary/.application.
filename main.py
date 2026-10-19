import uvicorn

from fastapi import FastAPI, requests, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# IN-APP PACKAGES 
from views.main import view
from views.authentication.security_page import authentication
from configurations.settings import (APIConfigurations)


# INITIALIZING APICONFIGURATIONS 
CONFIG = APIConfigurations()

# INITIALIZE FASTAPI FRAMEWORK.
API = FastAPI(version=0.1, title="APP", 
              debug=CONFIG.DEBUG) # Application Programming Interface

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

if __name__ == "__main__":
    uvicorn.run(
        app="main:API", 
        host=CONFIG.HOST, 
        port=CONFIG.PORT, 
        # reload=CONFIG.DEBUG
    )