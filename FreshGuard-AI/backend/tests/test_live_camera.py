import json
import logging
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError

from app import app
from core.database import get_db
from dependencies.auth import get_current_user
from routes import inspections as inspection_routes
from services import gemini_service
from services.gemini_service import TomatoAnalysis
from services.model_manager import model_manager


def _jpeg_frame() -> bytes:
    output = BytesIO()
    Image.new('RGB', (32, 24), 'red').save(output, format='JPEG')
    return output.getvalue()


def _analysis(**overrides: object) -> TomatoAnalysis:
    values: dict[str, object] = {
        'label': 'FRESH',
        'confidence': 92,
        'explanation': 'The tomato has an even red color and intact skin.',
        'visible_defects': [],
        'tomato_detected': True,
        'bounding_box': {'x_min': 100, 'y_min': 150, 'x_max': 800, 'y_max': 900},
    }
    values.update(overrides)
    return TomatoAnalysis.model_validate(values)


def _authorized_client(monkeypatch, database: Mock) -> TestClient:
    monkeypatch.setattr(
        model_manager,
        'load',
        lambda: setattr(model_manager, 'status', {'produce_model': 'loaded'}),
    )
    app.dependency_overrides[get_db] = lambda: database
    app.dependency_overrides[get_current_user] = lambda: {
        'role': 'ADMIN',
        'warehouse_id': 'WH-MTH-001',
        'employee_id': 'EMP-1005',
    }
    return TestClient(app)


def test_gemini_analysis_enforces_uncertain_without_visible_tomato(monkeypatch):
    monkeypatch.setattr(
        gemini_service,
        'settings',
        SimpleNamespace(gemini_api_key='test-key', gemini_model='test-model'),
    )
    monkeypatch.setattr(
        gemini_service,
        '_generate_response',
        lambda _: SimpleNamespace(text=json.dumps({
            'label': 'ROTTEN',
            'confidence': 90,
            'explanation': 'No tomato is visible.',
            'visible_defects': ['dark spot'],
            'tomato_detected': False,
            'bounding_box': {'x_min': 100, 'y_min': 100, 'x_max': 800, 'y_max': 800},
        })),
    )

    result = gemini_service.analyze_tomato_frame(_jpeg_frame())

    assert result.label == 'UNCERTAIN'
    assert result.bounding_box is None
    assert result.visible_defects == []


def test_gemini_analysis_rejects_invalid_box_coordinates():
    with pytest.raises(ValidationError):
        TomatoAnalysis.model_validate({
            'label': 'FRESH',
            'confidence': 90,
            'explanation': 'A tomato is visible.',
            'visible_defects': [],
            'tomato_detected': True,
            'bounding_box': {'x_min': 500, 'y_min': 100, 'x_max': 200, 'y_max': 700},
        })


@pytest.mark.parametrize(
    ('status_code', 'expected_message'),
    [
        (401, "Gemini rejected this server's credentials or permissions. Check GEMINI_API_KEY and API access."),
        (429, 'Gemini quota or rate limit reached. Check the Google AI project quota.'),
    ],
)
def test_gemini_api_failure_is_actionable_and_redacts_api_key(
    monkeypatch,
    caplog,
    status_code: int,
    expected_message: str,
):
    class FakeGeminiApiError(Exception):
        def __init__(self, message: str):
            self.code = status_code
            self.status = 'TEST_FAILURE'
            super().__init__(message)

    secret = 'AIzaSyDUMMY123456789012345678901234567890'
    monkeypatch.setattr(
        gemini_service,
        'settings',
        SimpleNamespace(gemini_api_key='test-key', gemini_model='test-model'),
    )
    monkeypatch.setattr(
        gemini_service,
        '_generate_response',
        Mock(side_effect=FakeGeminiApiError(f'api_key={secret} request failed')),
    )

    with caplog.at_level(logging.WARNING), pytest.raises(gemini_service.GeminiAnalysisError) as error:
        gemini_service.analyze_tomato_frame(_jpeg_frame())

    assert str(error.value) == expected_message
    assert 'FakeGeminiApiError' in caplog.text
    assert f'code={status_code}' in caplog.text
    assert '<redacted>' in caplog.text
    assert secret not in caplog.text


def test_live_frame_analysis_does_not_save_each_scan(monkeypatch):
    database = Mock()
    monkeypatch.setattr(inspection_routes, 'analyze_tomato_frame', lambda _: _analysis())
    with _authorized_client(monkeypatch, database) as client:
        response = client.post(
            '/api/inspections/live-predict',
            files={'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
        )

    assert response.status_code == 200
    assert response.json()['label'] == 'FRESH'
    assert response.json()['bounding_box'] == {
        'x_min': 100,
        'y_min': 150,
        'x_max': 800,
        'y_max': 900,
    }
    assert response.json()['inspection'] is None
    database.inspections.insert_one.assert_not_called()
    app.dependency_overrides.clear()


def test_live_inspection_save_is_idempotent_and_uses_existing_history(monkeypatch, tmp_path):
    database = Mock()
    records: dict[str, dict[str, object]] = {}
    database.inspections.find_one.side_effect = lambda query: records.get(query['_id'])
    database.inspections.insert_one.side_effect = lambda record: records.update({record['_id']: record})
    monkeypatch.setattr(inspection_routes, 'UPLOAD_DIR', tmp_path)
    monkeypatch.setattr(inspection_routes, 'analyze_tomato_frame', lambda _: _analysis())
    idempotency_key = str(uuid4())
    payload = {
        'data': {'save_result': 'true', 'idempotency_key': idempotency_key},
        'files': {'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
    }

    with _authorized_client(monkeypatch, database) as client:
        first = client.post('/api/inspections/live-predict', **payload)
        retry = client.post('/api/inspections/live-predict', **payload)

    assert first.status_code == retry.status_code == 200
    assert first.json()['inspection']['inspection_type'] == 'live'
    assert retry.json()['inspection']['inspection_id'] == first.json()['inspection']['inspection_id']
    assert len(records) == 1
    assert database.inspections.insert_one.call_count == 1
    saved = next(iter(records.values()))
    assert saved['detections'][0]['x'] == 10
    assert saved['detections'][0]['width'] == 70
    assert list(tmp_path.iterdir()) == [tmp_path / saved['image_path'].split('/')[-1]]
    app.dependency_overrides.clear()


def test_live_frame_requires_jpeg(monkeypatch):
    database = Mock()
    with _authorized_client(monkeypatch, database) as client:
        response = client.post(
            '/api/inspections/live-predict',
            files={'frame': ('frame.png', b'not-jpeg', 'image/png')},
        )

    assert response.status_code == 415
    database.inspections.insert_one.assert_not_called()
    app.dependency_overrides.clear()


def test_gemini_failure_returns_service_unavailable_without_leaking_error(monkeypatch):
    database = Mock()
    monkeypatch.setattr(
        inspection_routes,
        'analyze_tomato_frame',
        Mock(side_effect=gemini_service.GeminiAnalysisError('Try again shortly.')),
    )
    with _authorized_client(monkeypatch, database) as client:
        response = client.post(
            '/api/inspections/live-predict',
            files={'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
        )

    assert response.status_code == 503
    assert response.json()['detail'] == 'Try again shortly.'
    database.inspections.insert_one.assert_not_called()
    app.dependency_overrides.clear()
