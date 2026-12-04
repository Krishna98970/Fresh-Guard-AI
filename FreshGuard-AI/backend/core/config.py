import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / '.env')
BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _model_path(env_name: str, filename: str) -> str:
    configured_path = os.getenv(env_name)
    path = (
        Path(configured_path).expanduser()
        if configured_path
        else PROJECT_ROOT / 'krishna' / filename
    )
    if not path.is_absolute():
        path = BACKEND_ROOT / path
    return str(path.resolve())


def _mongo_database_name() -> str:
    configured_name = os.getenv('MONGODB_DATABASE')
    if configured_name:
        return configured_name
    mongo_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/freshguard')
    return urlparse(mongo_uri).path.lstrip('/') or 'freshguard'


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/freshguard')
    mongodb_database: str = _mongo_database_name()
    jwt_secret: str = os.getenv('JWT_SECRET', 'change-this-development-secret')
    max_upload_size_mb: int = int(os.getenv('MAX_UPLOAD_SIZE_MB', '10'))
    frontend_url: str = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    produce_model_path: str = _model_path('PRODUCE_MODEL_PATH', 'cnn_model.pt')
    gemini_api_key: str = os.getenv('GEMINI_API_KEY', '')
    gemini_model: str = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
    accept_threshold: float = float(os.getenv('ACCEPT_THRESHOLD', '0.85'))
    review_threshold: float = float(os.getenv('REVIEW_THRESHOLD', '0.60'))
    temperature_min_c: float = float(os.getenv('TEMPERATURE_MIN_C', '2'))
    temperature_max_c: float = float(os.getenv('TEMPERATURE_MAX_C', '8'))
    temperature_critical_margin_c: float = float(os.getenv('TEMPERATURE_CRITICAL_MARGIN_C', '5'))
    shock_warning_g: float = float(os.getenv('SHOCK_WARNING_G', '0.8'))
    shock_critical_g: float = float(os.getenv('SHOCK_CRITICAL_G', '1.5'))
    telemetry_device_token: str = os.getenv('TELEMETRY_DEVICE_TOKEN', '')


settings = Settings()



