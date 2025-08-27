
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    ENV = os.getenv("ENV", "DEV")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"

    # MongoDB
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB = os.getenv("MONGO_DB", "aiva")
    MONGO_USER = os.getenv("MONGO_USER", "")
    MONGO_PASS = os.getenv("MONGO_PASS", "")

    # NLP
    FUZZY_SCORE = int(os.getenv("FUZZY_SCORE", "60"))  # Lowered for better spelling error handling
    MAX_SUGGESTIONS = int(os.getenv("MAX_SUGGESTIONS", "5"))  # Increased for more options
    AUTOCORRECT_ENABLED = os.getenv("AUTOCORRECT_ENABLED", "true").lower() == "true"
    CONTEXT_WINDOW = int(os.getenv("CONTEXT_WINDOW", "6"))  # last N turns remembered
    
    # Enhanced matching thresholds
    FUZZY_SCORE_RELAXED = int(os.getenv("FUZZY_SCORE_RELAXED", "50"))  # For general questions
    FUZZY_SCORE_STRICT = int(os.getenv("FUZZY_SCORE_STRICT", "80"))   # For exact matches

settings = Settings()
