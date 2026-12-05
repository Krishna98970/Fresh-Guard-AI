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
from services.gemini_service import LiveProduceAnalysis
from services.model_manager import model_manager


def _jpeg_frame() -> bytes:
    output = BytesIO()
    Image.new('RGB', (32, 24), 'red').save(output, format='JPEG')
    return output.getvalue()


def _analysis(**overrides: object) -> LiveProduceAnalysis:
    values: dict[str, object] = {
        'produce_type': 'Tomato',
        'freshness': 'Fresh',
        'quality_score': 92,
        'inspection_decision': 'Accept',
        'confidence': 92,
        'explanation': 'The tomato has an even red color and intact skin.',
        'visible_defects': [],
        'bounding_box': {'x_min': 100, 'y_min': 150, 'x_max': 800, 'y_max': 900},
    }
    values.update(overrides)
    return LiveProduceAnalysis.model_validate(values)


def _authorized_client(
    monkeypatch,
    database: Mock,
    *,
    role: str = 'ADMIN',
    warehouse_id: str = 'WH-MTH-001',
    employee_id: str = 'EMP-1005',
) -> TestClient:
    monkeypatch.setattr(
        model_manager,
        'load',
        lambda: setattr(model_manager, 'status', {'produce_model': 'loaded'}),
    )
    app.dependency_overrides[get_db] = lambda: database
    app.dependency_overrides[get_current_user] = lambda: {
        'role': role,
        'warehouse_id': warehouse_id,
        'employee_id': employee_id,
    }
    return TestClient(app)


def test_gemini_analysis_normalizes_unidentified_produce_to_uncertain(monkeypatch):
    monkeypatch.setattr(
        gemini_service,
        'settings',
        SimpleNamespace(gemini_api_key='test-key', gemini_model='test-model'),
    )
    monkeypatch.setattr(
        gemini_service,
        '_generate_response',
        lambda _: SimpleNamespace(text=json.dumps({
            'produce_type': 'Unknown',
            'freshness': 'Rotten',
            'quality_score': 7,
            'inspection_decision': 'Reject',
            'confidence': 90,
            'explanation': 'The image is obstructed.',
            'visible_defects': ['dark spot'],
            'bounding_box': {'x_min': 100, 'y_min': 100, 'x_max': 800, 'y_max': 800},
        })),
    )

    result = gemini_service.analyze_live_frame(_jpeg_frame())

    assert result.produce_type == 'Unknown'
    assert result.freshness == 'Uncertain'
    assert result.quality_score == 50
    assert result.inspection_decision == 'Review'
    assert result.confidence == 50
    assert result.explanation == 'No produce type can be identified reliably from the visible frame.'
    assert result.bounding_box is None
    assert result.visible_defects == []


def test_gemini_analysis_returns_all_quality_fields(monkeypatch):
    expected = {
        'produce_type': 'Apple',
        'freshness': 'Partially Rotten',
        'quality_score': 38,
        'inspection_decision': 'Review',
        'confidence': 84,
        'explanation': 'A bruised brown patch is visible on the skin.',
        'visible_defects': ['bruise', 'discoloration'],
        'bounding_box': {'x_min': 100, 'y_min': 150, 'x_max': 800, 'y_max': 900},
    }
    monkeypatch.setattr(
        gemini_service,
        'settings',
        SimpleNamespace(gemini_api_key='test-key', gemini_model='test-model'),
    )
    monkeypatch.setattr(
        gemini_service,
        '_generate_response',
        lambda _: SimpleNamespace(text=json.dumps(expected)),
    )

    result = gemini_service.analyze_live_frame(_jpeg_frame())

    assert result.model_dump() == expected


@pytest.mark.parametrize(
    'invalid_result',
    [
        {'produce_type': 'Apple'},
        {
            'produce_type': 'Apple',
            'freshness': 'Spoiled',
            'quality_score': 20,
            'inspection_decision': 'Reject',
            'confidence': 90,
            'explanation': 'A defect is visible.',
            'visible_defects': ['mold'],
            'bounding_box': None,
        },
        {
            'produce_type': 'Banana',
            'freshness': 'Fresh',
            'quality_score': 101,
            'inspection_decision': 'Accept',
            'confidence': 90,
            'explanation': 'The peel is intact.',
            'visible_defects': [],
            'bounding_box': None,
        },
        {
            'produce_type': 'Orange',
            'freshness': 'Fresh',
            'quality_score': 80,
            'inspection_decision': 'Ship it',
            'confidence': 90,
            'explanation': 'The skin appears intact.',
            'visible_defects': [],
            'bounding_box': None,
        },
        {
            'produce_type': 'Tomato',
            'freshness': 'Fresh',
            'quality_score': 80,
            'inspection_decision': 'Accept',
            'confidence': 90,
            'explanation': '   ',
            'visible_defects': [],
            'bounding_box': None,
        },
    ],
)
def test_gemini_analysis_rejects_invalid_model_responses(monkeypatch, invalid_result):
    monkeypatch.setattr(
        gemini_service,
        'settings',
        SimpleNamespace(gemini_api_key='test-key', gemini_model='test-model'),
    )
    monkeypatch.setattr(
        gemini_service,
        '_generate_response',
        lambda _: SimpleNamespace(text=json.dumps(invalid_result)),
    )

    with pytest.raises(gemini_service.GeminiAnalysisError, match='invalid analysis'):
        gemini_service.analyze_live_frame(_jpeg_frame())


def test_gemini_analysis_forces_uncertain_freshness_to_review(monkeypatch):
    monkeypatch.setattr(
        gemini_service,
        'settings',
        SimpleNamespace(gemini_api_key='test-key', gemini_model='test-model'),
    )
    monkeypatch.setattr(
        gemini_service,
        '_generate_response',
        lambda _: SimpleNamespace(text=json.dumps({
            'produce_type': 'Banana',
            'freshness': 'Uncertain',
            'quality_score': 88,
            'inspection_decision': 'Accept',
            'confidence': 90,
            'explanation': 'The fruit is obscured by a hand.',
            'visible_defects': [],
            'bounding_box': {'x_min': 100, 'y_min': 100, 'x_max': 800, 'y_max': 800},
        })),
    )

    result = gemini_service.analyze_live_frame(_jpeg_frame())

    assert result.freshness == 'Uncertain'
    assert result.quality_score == 50
    assert result.inspection_decision == 'Review'
    assert result.confidence == 50


def test_gemini_analysis_rejects_invalid_box_coordinates():
    with pytest.raises(ValidationError):
        LiveProduceAnalysis.model_validate({
            'produce_type': 'Tomato',
            'freshness': 'Fresh',
            'quality_score': 90,
            'inspection_decision': 'Accept',
            'confidence': 90,
            'explanation': 'A tomato is visible.',
            'visible_defects': [],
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
        gemini_service.analyze_live_frame(_jpeg_frame())

    assert str(error.value) == expected_message
    assert 'FakeGeminiApiError' in caplog.text
    assert f'code={status_code}' in caplog.text
    assert '<redacted>' in caplog.text
    assert secret not in caplog.text


def test_live_frame_analysis_does_not_save_each_scan(monkeypatch):
    database = Mock()
    monkeypatch.setattr(inspection_routes, 'analyze_live_frame', lambda _: _analysis())
    with _authorized_client(monkeypatch, database) as client:
        response = client.post(
            '/api/inspections/live-predict',
            files={'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
        )

    assert response.status_code == 200
    assert response.json()['produce_type'] == 'Tomato'
    assert response.json()['freshness'] == 'Fresh'
    assert response.json()['quality_score'] == 92
    assert response.json()['inspection_decision'] == 'Accept'
    assert response.json()['explanation'] == 'The tomato has an even red color and intact skin.'
    assert response.json()['visible_defects'] == []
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
    monkeypatch.setattr(inspection_routes, 'analyze_live_frame', lambda _: _analysis())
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
    assert saved['product'] == 'Tomato'
    assert saved['condition'] == 'Fresh'
    assert saved['quality_score'] == 92
    assert saved['decision'] == 'ACCEPT'
    assert saved['defects'] == []
    assert list(tmp_path.iterdir()) == [tmp_path / saved['image_path'].split('/')[-1]]
    app.dependency_overrides.clear()


def test_linked_live_inspection_retry_replays_after_order_completes(monkeypatch, tmp_path):
    database = Mock()
    records: dict[str, dict[str, object]] = {}
    database.inspections.find_one.side_effect = lambda query: records.get(query['_id'])
    database.inspections.insert_one.side_effect = lambda record: records.update({record['_id']: record})
    database.packing_records.find_one.return_value = None
    order = {
        'order_id': 'order-1',
        'order_number': 'FG-ORDER-1',
        'warehouse_id': 'WH-MTH-001',
        'inspection_status': 'PENDING',
        'items': [{'category': 'FRUITS', 'quantity': 1}],
    }
    database.orders.find_one.return_value = order

    def complete_order(*args, **kwargs):
        order['inspection_status'] = 'COMPLETED'
        return SimpleNamespace(matched_count=1)

    database.orders.update_one.side_effect = complete_order
    monkeypatch.setattr(inspection_routes, 'UPLOAD_DIR', tmp_path)
    monkeypatch.setattr(inspection_routes, 'analyze_live_frame', Mock(return_value=_analysis()))
    idempotency_key = str(uuid4())
    payload = {
        'data': {
            'save_result': 'true',
            'idempotency_key': idempotency_key,
            'order_id': 'order-1',
        },
        'files': {'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
    }

    with _authorized_client(monkeypatch, database) as client:
        first = client.post('/api/inspections/live-predict', **payload)
        retry = client.post('/api/inspections/live-predict', **payload)

    assert first.status_code == retry.status_code == 200
    assert retry.json()['inspection']['inspection_id'] == first.json()['inspection']['inspection_id']
    assert database.orders.find_one.call_count == 1
    assert inspection_routes.analyze_live_frame.call_count == 1
    assert database.inspections.insert_one.call_count == 1
    assert database.packing_records.insert_one.call_count == 1
    app.dependency_overrides.clear()


def test_live_idempotency_key_cannot_be_reused_for_another_order(monkeypatch, tmp_path):
    database = Mock()
    records: dict[str, dict[str, object]] = {}
    database.inspections.find_one.side_effect = lambda query: records.get(query['_id'])
    database.inspections.insert_one.side_effect = lambda record: records.update({record['_id']: record})
    database.orders.find_one.return_value = {
        'order_id': 'order-1',
        'order_number': 'FG-ORDER-1',
        'warehouse_id': 'WH-MTH-001',
        'inspection_status': 'PENDING',
        'items': [],
    }
    database.orders.update_one.return_value = SimpleNamespace(matched_count=1)
    monkeypatch.setattr(inspection_routes, 'UPLOAD_DIR', tmp_path)
    analyze = Mock(return_value=_analysis())
    monkeypatch.setattr(inspection_routes, 'analyze_live_frame', analyze)
    idempotency_key = str(uuid4())
    request = {
        'data': {
            'save_result': 'true',
            'idempotency_key': idempotency_key,
            'order_id': 'order-1',
        },
        'files': {'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
    }

    with _authorized_client(monkeypatch, database) as client:
        saved = client.post('/api/inspections/live-predict', **request)
        request['data']['order_id'] = 'order-2'
        reused = client.post('/api/inspections/live-predict', **request)

    assert saved.status_code == 200
    assert reused.status_code == 409
    assert analyze.call_count == 1
    assert database.orders.find_one.call_count == 1
    app.dependency_overrides.clear()


def test_live_idempotency_key_cannot_retrieve_another_warehouse_result(monkeypatch):
    database = Mock()
    idempotency_key = str(uuid4())
    existing = {
        '_id': f'live:{idempotency_key}',
        'warehouse_id': 'WH-OTHER',
        'employee_id': 'EMP-OTHER',
        'order_id': 'order-1',
        'inspection_type': 'live',
        'live_analysis': _analysis().model_dump(),
    }
    database.inspections.find_one.return_value = existing
    analyze = Mock(return_value=_analysis())
    monkeypatch.setattr(inspection_routes, 'analyze_live_frame', analyze)

    with _authorized_client(monkeypatch, database) as client:
        response = client.post(
            '/api/inspections/live-predict',
            data={
                'save_result': 'true',
                'idempotency_key': idempotency_key,
                'order_id': 'order-1',
            },
            files={'frame': ('frame.jpg', _jpeg_frame(), 'image/jpeg')},
        )

    assert response.status_code == 409
    assert analyze.call_count == 0
    database.orders.find_one.assert_not_called()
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
        'analyze_live_frame',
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
