import logging
from unittest.mock import Mock

from fastapi.testclient import TestClient
from pymongo.errors import OperationFailure, PyMongoError, ServerSelectionTimeoutError

from app import app
from core.database import get_db
from dependencies.auth import get_current_user
from services.model_manager import model_manager


def stub_model_loading(monkeypatch):
    def load_models():
        model_manager.status = {
            'produce_model': 'loaded',
        }

    monkeypatch.setattr(model_manager, 'load', load_models)


def test_health_endpoint(monkeypatch):
    stub_model_loading(monkeypatch)
    database = Mock()
    app.dependency_overrides[get_db] = lambda: database
    try:
        with TestClient(app) as client:
            response = client.get('/api/health')
        assert response.status_code == 200
        assert response.json()['status'] == 'healthy'
        assert response.json()['database'] == 'connected'
        assert response.json()['produce_model'] == 'loaded'
        database.command.assert_called_once_with('ping')
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_inspection_api_rejects_removed_cardboard_prediction(monkeypatch):
    stub_model_loading(monkeypatch)
    database = Mock()
    app.dependency_overrides[get_db] = lambda: database
    app.dependency_overrides[get_current_user] = lambda: {
        'role': 'ADMIN',
        'warehouse_id': 'WH-MTH-001',
        'employee_id': 'EMP-1005',
    }
    try:
        with TestClient(app) as client:
            response = client.post(
                '/api/inspections',
                data={'inspection_type': 'box'},
                files={'image': ('cardboard.jpg', b'not read', 'image/jpeg')},
            )
        assert response.status_code == 422
        assert response.json()['detail'] == 'Only single produce inspections are supported'
        database.inspections.insert_one.assert_not_called()
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)


def test_database_connection_failure_returns_cors_readable_error(monkeypatch):
    stub_model_loading(monkeypatch)
    def fail_to_connect():
        raise PyMongoError('database unavailable')

    app.dependency_overrides[get_db] = fail_to_connect
    try:
        with TestClient(app) as client:
            response = client.post(
                '/api/auth/login',
                headers={'Origin': 'http://localhost:3000'},
                json={'warehouse_id': 'WH-MTH-001', 'employee_id': 'EMP-1001', 'password': 'demo123'},
            )
        assert response.status_code == 503
        assert response.json()['detail'].startswith('Database unavailable')
        assert response.headers['access-control-allow-origin'] == 'http://localhost:3000'
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_mongodb_errors_log_diagnostics_without_credentials(monkeypatch, caplog):
    stub_model_loading(monkeypatch)
    database = Mock()
    server_uri = 'mongodb+srv://diagnostic-user:server-secret@cluster.example.mongodb.net/freshguard'
    operation_uri = 'mongodb+srv://diagnostic-user:operation-secret@cluster.example.mongodb.net/freshguard'
    database.command.side_effect = [
        ServerSelectionTimeoutError(f'Server selection timed out for {server_uri}'),
        OperationFailure(
            f'Authentication failed for {operation_uri}',
            code=18,
            details={
                'errmsg': f'Authentication failed for {operation_uri}',
                'code': 18,
                'codeName': 'AuthenticationFailed',
                'apiKey': 'test-api-key',
            },
        ),
    ]
    app.dependency_overrides[get_db] = lambda: database
    try:
        with caplog.at_level(logging.ERROR, logger='app'), TestClient(app) as client:
            server_selection = client.get('/api/health')
            operation_failure = client.get('/api/health')

        assert server_selection.status_code == 503
        assert operation_failure.status_code == 503
        assert 'exception_class=ServerSelectionTimeoutError' in caplog.text
        assert 'exception_class=OperationFailure' in caplog.text
        assert 'code=18' in caplog.text
        assert 'codeName' in caplog.text
        assert 'AuthenticationFailed' in caplog.text
        assert '<redacted MongoDB URI>' in caplog.text
        assert 'server-secret' not in caplog.text
        assert 'operation-secret' not in caplog.text
        assert 'test-api-key' not in caplog.text
    finally:
        app.dependency_overrides.pop(get_db, None)
