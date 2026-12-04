from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app import app
from core.config import _build_cors_origins
from core.database import get_db
from services.model_manager import model_manager


TRUSTED_ORIGINS = (
    'https://fresh-guard-ai-ovzd.vercel.app',
    'http://localhost:3000',
    'http://127.0.0.1:3000',
)


def _stub_model_loading(monkeypatch) -> None:
    monkeypatch.setattr(
        model_manager,
        'load',
        lambda: setattr(model_manager, 'status', {'produce_model': 'loaded'}),
    )


@pytest.mark.parametrize('origin', TRUSTED_ORIGINS)
def test_login_preflight_allows_trusted_origins(monkeypatch, origin: str):
    _stub_model_loading(monkeypatch)
    with TestClient(app) as client:
        response = client.options(
            '/api/auth/login',
            headers={
                'Origin': origin,
                'Access-Control-Request-Method': 'POST',
                'Access-Control-Request-Headers': 'authorization,content-type',
            },
        )

    assert response.status_code == 200
    assert response.headers['access-control-allow-origin'] == origin
    assert response.headers['access-control-allow-credentials'] == 'true'
    assert 'POST' in response.headers['access-control-allow-methods']
    allowed_headers = response.headers['access-control-allow-headers'].lower()
    assert 'authorization' in allowed_headers
    assert 'content-type' in allowed_headers


def test_login_preflight_rejects_untrusted_origin(monkeypatch):
    _stub_model_loading(monkeypatch)
    with TestClient(app) as client:
        response = client.options(
            '/api/auth/login',
            headers={
                'Origin': 'https://untrusted.example',
                'Access-Control-Request-Method': 'POST',
                'Access-Control-Request-Headers': 'content-type',
            },
        )

    assert response.status_code == 400
    assert 'access-control-allow-origin' not in response.headers


def test_login_post_includes_cors_headers(monkeypatch):
    _stub_model_loading(monkeypatch)
    database = Mock()
    database.users.find_one.return_value = None
    database.warehouses.find_one.return_value = None
    app.dependency_overrides[get_db] = lambda: database
    try:
        with TestClient(app) as client:
            response = client.post(
                '/api/auth/login',
                headers={'Origin': TRUSTED_ORIGINS[0]},
                json={
                    'warehouse_id': 'WH-MTH-001',
                    'employee_id': 'EMP-1001',
                    'password': 'test-password',
                },
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 401
    assert response.headers['access-control-allow-origin'] == TRUSTED_ORIGINS[0]
    assert response.headers['access-control-allow-credentials'] == 'true'


def test_cors_origins_normalize_whitespace_and_trailing_slashes():
    origins = _build_cors_origins(
        ' https://legacy.example/ ',
        ' https://preview.example/ , http://localhost:3000/ ',
    )

    assert 'https://legacy.example' in origins
    assert 'https://preview.example' in origins
    assert origins.count('http://localhost:3000') == 1


@pytest.mark.parametrize('configured_origins', ('*', 'https://*.example'))
def test_cors_origins_reject_wildcard(configured_origins: str):
    with pytest.raises(ValueError, match='wildcards are not allowed'):
        _build_cors_origins('http://localhost:3000', configured_origins)
