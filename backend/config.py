
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "talentmatch_db")

    DB_SSL_CA = os.getenv(
        "DB_SSL_CA",
        os.path.join(os.path.dirname(__file__), "isrgrootx1.pem")
    )

    SECRET_KEY = os.getenv("SECRET_KEY")

    FRONTEND_ORIGIN = os.getenv(
        "FRONTEND_ORIGIN",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,https://talent-match-ai-9m58.vercel.app,https://talent-match-ai-9m58-bfk8otmlp-janu-1757.vercel.app"
    )

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        os.path.join(os.path.dirname(__file__), "uploads")
    )
