import os

from dotenv import load_dotenv


load_dotenv()


def _require(name):
    value = os.environ.get(name)

    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Copy .env.example to .env and fill it in."
        )

    return value


# ============================================================
# FLASK / JWT
# ============================================================

SECRET_KEY = _require("SECRET_KEY")


# ============================================================
# GOOGLE GEMINI
# ============================================================

GEMINI_API_KEY = _require("GEMINI_API_KEY")

GEMINI_MODEL_NAME = os.environ.get(
    "GEMINI_MODEL_NAME",
    "gemini-2.5-flash-lite"
)


# ============================================================
# GMAIL API
# ============================================================

EMAIL_SENDER = _require("EMAIL_SENDER")

EMAIL_DISPLAY_NAME = os.environ.get(
    "EMAIL_DISPLAY_NAME",
    "Diabetes Prediction Co"
)

GMAIL_CLIENT_ID = _require("GMAIL_CLIENT_ID")
GMAIL_CLIENT_SECRET = _require("GMAIL_CLIENT_SECRET")
GMAIL_REFRESH_TOKEN = _require("GMAIL_REFRESH_TOKEN")


# ============================================================
# DATABASE
# ============================================================

DATABASE_PATH = os.environ.get(
    "DATABASE_PATH",
    "diabetes.db"
)


# ============================================================
# MODEL FILES
# ============================================================

MODEL_PATH_PRIMARY = os.environ.get(
    "MODEL_PATH_PRIMARY",
    "diabetes_model.keras"
)

MODEL_PATH_FALLBACK = os.environ.get(
    "MODEL_PATH_FALLBACK",
    "best_model.keras"
)

PREPROCESSOR_PATH = os.environ.get(
    "PREPROCESSOR_PATH",
    "preprocessor.pkl"
)


# ============================================================
# FLASK LOCAL RUN SETTINGS
# ============================================================

DEBUG = os.environ.get(
    "FLASK_DEBUG",
    "false"
).lower() == "true"

HOST = os.environ.get(
    "FLASK_HOST",
    "0.0.0.0"
)

PORT = int(
    os.environ.get(
        "FLASK_PORT",
        "5000"
    )
)