from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseSettings):
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./waakye.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret")
    OWNER_PHONE: str = os.getenv("OWNER_PHONE", "+233500000000")
    ALERT_THRESHOLD_VOID_RATIO: float = float(os.getenv("ALERT_THRESHOLD_VOID_RATIO", 0.05))
    ALERT_THRESHOLD_SHRINKAGE: float = float(os.getenv("ALERT_THRESHOLD_SHRINKAGE", 0.10))

settings = Settings()