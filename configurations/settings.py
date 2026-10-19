import os
from dotenv import load_dotenv
from functools import lru_cache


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

class DataBaseConfigurations:
    URL = os.getenv("")
    
    
@lru_cache
def load_settings() -> APIConfigurations:
    return APIConfigurations()