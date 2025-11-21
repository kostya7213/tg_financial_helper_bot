from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseModel):
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    CSV_PATH: str = os.getenv("CSV_PATH", "./data/expenses.csv")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")  # заготовка под AI

settings = Settings()
