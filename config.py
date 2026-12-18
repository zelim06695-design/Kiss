import os
from dotenv import load_dotenv
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "")
AUTH_MAX_AGE = int(os.getenv("TELEGRAM_AUTH_MAX_AGE_SECONDS", "86400"))
