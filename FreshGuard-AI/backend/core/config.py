import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse, urlsplit

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / '.env')
BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CORS_ORIGINS = (
    'https://fresh-guard-ai-ovzd.vercel.app',
    'http://localhost:3000',
    'http://127.0.0.1:3000',
)
CORS_ALLOW_METHODS = ('GET', 'POST', 'PATCH')
CORS_ALLOW_HEADERS = ('Authorization', 'Content-Type')
_CORS_ORIGIN_ERROR = (
    'CORS origins must be explicit HTTP(S) origins without paths or credentials; '
    'wildcards are not allowed'
)


def _normalize_origin(value: str) -> str:
    origin = value.strip().rstrip('/')
    try:
        parsed = urlsplit(origin)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError(_CORS_ORIGIN_ERROR) from exc

    if (
        '*' in origin
        or parsed.scheme.lower() not in {'http', 'https'}
        or not parsed.netloc
        or hostname is None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(_CORS_ORIGIN_ERROR)

    scheme = parsed.scheme.lower()
    hostname = hostname.lower()
    if ':' in hostname and not hostname.startswith('['):
        hostname = f'[{hostname}]'
    default_port = 443 if scheme == 'https' else 80
    authority = hostname if port is None or port == default_port else f'{hostname}:{port}'
    return f'{scheme}://{authority}'


def _build_cors_origins(frontend_url: str, configured_origins: str) -> tuple[str, ...]:
    origins = list(DEFAULT_CORS_ORIGINS)
    for configured in (frontend_url, configured_origins):
        for value in configured.split(','):
            if not value.strip():
                continue
            origin = _normalize_origin(value)
            if origin not in origins:
                origins.append(origin)
    return tuple(origins)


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
    cors_origins: tuple[str, ...] = _build_cors_origins(
        os.getenv('FRONTEND_URL', 'http://localhost:3000'),
        os.getenv('CORS_ORIGINS', ''),
    )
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



