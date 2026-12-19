import os

from dotenv import load_dotenv
from functools import lru_cache
from pathlib import Path

from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer


# LOAD ENVIRONMENT VARIABLES THE FROM ENV FILE
load_dotenv()


class APIConfigurations:
    """
    CONSTANT VARIABLES FOR API, STRICTLY
    FOR main.py file
    """
    SECRET_KEY = os.getenv("SECRET_KEY")
    DEBUG = os.getenv("DEBUG", "false").strip().lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT"))

class EncryptionConfiguration:
    pwd_context = CryptContext(
        schemes=["pbkdf2_sha256"], 
        deprecated="auto"
    )

class DataBaseConfigurations:
    URL = os.getenv("URL")
    POOL_SIZE = None
    MAX_OVERFLOW = None
    POOL_TIMEOUT = 5
    POOL_RECYCLE = 1800
    POOL_PRE_PING = True
    RPS = 200
    QUERY_SECONDS = 0.02
    WORKERS_PER_SERVER = 2
    SERVERS = 2
    PROCESS = SERVERS * WORKERS_PER_SERVER
    CPU_CORES = os.cpu_count()
    ECHO = True
    
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login", 
    scopes={"user:me": "Read information about the current user.", 
            "user:write": "Create or modify user (Signup admin actions)", 
            "items:read": "Read items.", 
            "items:write": "Create items."
            }
)

class UploadConfiguration:
    # Current Directory configuration
    BASEDIR = Path(__file__).resolve().parent
    # Root Directory Summer
    ROOTDIR = Path(__file__).resolve().parent.parent
    # UPLOAD FOLDER
    UPLOAD_DIR = os.path.join(ROOTDIR, "uploads")
    
    
@lru_cache
def load_settings() -> APIConfigurations:
    return APIConfigurations()