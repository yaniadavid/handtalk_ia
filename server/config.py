import os
from dotenv import load_dotenv

load_dotenv()

# --- Modelo ML ---
MODEL_DIR = os.getenv("MODEL_DIR", "../ml/model")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

# --- Telegram Bot ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_MOCK_MODE = os.getenv("TELEGRAM_MOCK_MODE", "false").strip().lower() in {
	"1",
	"true",
	"yes",
	"on",
}

# --- Servidor ---
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
